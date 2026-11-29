"""Scarico e controllo dei dati (composizione S&P 500 e prezzi Yahoo Finance)."""
import datetime as dt
import io
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import yfinance as yf

import config

WIKI_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"


def get_sp500_constituents():
    """DataFrame indicizzato per ticker con colonne 'name' e 'added'."""
    response = requests.get(WIKI_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    response.raise_for_status()
    # La tabella viene scelta in base alle colonne, non alla posizione nella pagina
    for table in pd.read_html(io.StringIO(response.text)):
        if {"Symbol", "Security", "Date added"} <= set(table.columns):
            break
    else:
        raise RuntimeError("Tabella dei titoli S&P 500 non trovata su Wikipedia")

    result = pd.DataFrame(
        {
            "name": table["Security"].values,
            "added": pd.to_datetime(table["Date added"].astype(str).str[:10], errors="coerce").values,
        },
        # yfinance usa '-' al posto di '.' per le classi di azioni (BRK.B -> BRK-B)
        index=table["Symbol"].str.replace(".", "-", regex=False),
    )
    if len(result) < config.MIN_CONSTITUENTS:
        raise RuntimeError(f"Solo {len(result)} titoli letti da Wikipedia")
    return result


def last_completed_week(now=None):
    """Lunedì dell'ultima settimana di borsa chiusa (venerdì dopo le 17 di New York)."""
    now = now or dt.datetime.now(ZoneInfo("America/New_York"))
    monday = now.date() - dt.timedelta(days=now.weekday())
    friday_close = dt.datetime.combine(monday + dt.timedelta(days=4), dt.time(17), now.tzinfo)
    if now < friday_close:
        monday -= dt.timedelta(days=7)
    return pd.Timestamp(monday)


def _download(tickers, **kwargs):
    data = yf.download(
        tickers, end=dt.date.today() + dt.timedelta(days=1), auto_adjust=False,
        group_by="ticker", progress=False, **kwargs,
    )
    if data is None or data.empty:
        raise RuntimeError("Yahoo Finance non ha restituito dati")
    data.index = pd.DatetimeIndex(data.index).tz_localize(None)
    return data


def adjust(df):
    """Prezzi rettificati per frazionamenti e dividendi, più la chiusura quotata."""
    df = df.dropna(subset=["Open", "High", "Low", "Close", "Adj Close"])
    factor = df["Adj Close"] / df["Close"]
    out = pd.DataFrame({c: df[c] * factor for c in ["Open", "High", "Low", "Close"]})
    out["Quoted_Close"] = df["Close"]
    return out


def download_weekly_data(tickers, until, years=config.HISTORY_YEARS):
    """Dizionario ticker -> barre settimanali rettificate, fino alla settimana `until`."""
    start = until - pd.Timedelta(days=int(365.25 * years))
    start -= pd.Timedelta(days=start.weekday())
    raw = _download(list(tickers), start=start.date(), interval="1wk")
    # Solo barre del lunedì e solo settimane concluse
    raw = raw[(raw.index.weekday == 0) & (raw.index <= until)]

    available = raw.columns.get_level_values(0)
    result = {}
    for ticker in tickers:
        if ticker in available:
            df = adjust(raw[ticker])
            if not df.empty:
                result[ticker] = df
    return result


def download_daily_data(tickers, start):
    """Barre giornaliere non rettificate, con dividendi e frazionamenti."""
    raw = _download(list(tickers), start=start.date(), interval="1d", actions=True)
    result = {}
    for ticker in tickers:
        if ticker in raw.columns.get_level_values(0):
            df = raw[ticker].dropna(subset=["Open", "Close"])
            if not df.empty:
                result[ticker] = as_traded(df)
    return result


def as_traded(df):
    """Riporta prezzi e dividendi ai valori del giorno.

    Yahoo li ricalcola dopo ogni frazionamento; il registro ha bisogno dei valori
    originali, perché applica il frazionamento al numero di azioni.
    """
    df = df.copy()
    splits = df["Stock Splits"].fillna(0).replace(0, 1.0) if "Stock Splits" in df else pd.Series(1.0, df.index)
    # prodotto dei frazionamenti successivi a ciascun giorno
    later = splits[::-1].cumprod()[::-1] / splits
    for column in ["Open", "Close", "Dividends"]:
        if column in df:
            df[column] = df[column] * later
    df["Split"] = splits
    df["Dividends"] = df["Dividends"].fillna(0) if "Dividends" in df else 0.0
    return df[["Open", "Close", "Dividends", "Split"]]
