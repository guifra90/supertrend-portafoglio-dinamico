"""Aggiornamento settimanale: dati, portafoglio modello e file per la dashboard."""
import json
import os
from pathlib import Path

import pandas as pd

import config
from data_loader import (download_daily_data, download_weekly_data, get_sp500_constituents,
                         last_completed_week)
from indicator import calculate_supertrend
from portfolio_manager import new_ledger, performance, process_week, simulate_history
from report import build_site_data
from screener import qualifies, rank_key, trade_returns, trade_stats

ROOT = Path(__file__).resolve().parent
LEDGER_PATH = ROOT / "portfolio" / "ledger.json"
SITE_PATH = ROOT / "frontend" / "public" / "portfolio.json"
WISHLIST_PATH = ROOT / "output" / "wishlist_attuale.csv"
STATS_PATH = ROOT / "output" / "all_stocks_stats.csv"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, allow_nan=False))
    os.replace(temp, path)


def main():
    week = last_completed_week()
    print(f"--- Supertrend S&P 500: settimana del {week.date()} ---")

    constituents = get_sp500_constituents()
    ledger = json.loads(LEDGER_PATH.read_text()) if LEDGER_PATH.exists() else None
    tracked = set()
    if ledger:
        tracked = set(ledger["positions"]) | {o["ticker"] for o in ledger["orders"]}

    universe = sorted(set(constituents.index) | tracked)
    print(f"Scarico i prezzi settimanali di {len(universe)} titoli...")
    weekly = download_weekly_data(universe, week)
    current = sum(week in weekly[t].index for t in constituents.index if t in weekly)
    if current < config.MIN_COVERAGE * len(constituents):
        raise RuntimeError(f"Dati incompleti: {current}/{len(constituents)} titoli aggiornati")

    for ticker, df in weekly.items():
        df = calculate_supertrend(df, config.SUPERTREND_PERIOD, config.SUPERTREND_MULTIPLIER)
        df.attrs["member"] = ticker in constituents.index
        weekly[ticker] = df

    # Statistiche di tutti i titoli e wishlist
    rows = []
    for ticker in constituents.index:
        if ticker in weekly:
            rows.append((ticker, trade_stats([r for _, r in trade_returns(weekly[ticker])])))
    rows.sort(key=lambda r: rank_key(*r))
    stats = pd.DataFrame([{"ticker": t, **s} for t, s in rows])
    wishlist = pd.DataFrame([{"ticker": t, **s} for t, s in rows if qualifies(s)])
    STATS_PATH.parent.mkdir(exist_ok=True)
    stats.to_csv(STATS_PATH, index=False)
    wishlist.to_csv(WISHLIST_PATH, index=False)
    print(f"Wishlist: {len(wishlist)} titoli")

    # Portafoglio dal vivo
    start = week if ledger is None else pd.Timestamp(ledger["last_week"])
    benchmark = download_daily_data([config.BENCHMARK], start)[config.BENCHMARK]["Close"]
    if ledger is None:
        close = benchmark.loc[:week + pd.Timedelta(days=4)].iloc[-1]
        ledger = new_ledger(weekly, close, week)
        print("Portafoglio creato.")
    else:
        # Recupera in ordine tutte le settimane non ancora elaborate
        pending = pd.date_range(pd.Timestamp(ledger["last_week"]) + pd.Timedelta(days=7), week, freq="7D")
        for number, missing in enumerate(pending):
            tickers = set(ledger["positions"]) | {o["ticker"] for o in ledger["orders"]}
            lost = tickers - set(weekly)
            if lost:
                extra = download_weekly_data(sorted(lost), week)
                for ticker, df in extra.items():
                    weekly[ticker] = calculate_supertrend(df)
                    weekly[ticker].attrs["member"] = False
            daily = download_daily_data(sorted(tickers), pending[number]) if tickers else {}
            ledger = process_week(ledger, weekly, daily, benchmark, missing)
            print(f"Elaborata la settimana del {missing.date()}")
        if len(pending) == 0:
            print("Nessuna nuova settimana da elaborare.")

    # Simulazione storica, confrontata con l'indice sulle stesse settimane
    print("Simulazione storica...")
    members = {t: weekly[t] for t in constituents.index if t in weekly}
    simulated = simulate_history(members, constituents["added"].to_dict())
    bench_start = simulated.index[0]
    bench = download_daily_data([config.BENCHMARK], bench_start)[config.BENCHMARK]["Close"]
    bench = bench.resample("W-MON", label="left", closed="left").last().reindex(simulated.index)
    if bench.isna().any():
        raise RuntimeError("Benchmark incompleto per la simulazione storica")
    simulation = {
        "start": simulated.index[0].strftime("%Y-%m-%d"),
        "end": (week + pd.Timedelta(days=4)).strftime("%Y-%m-%d"),
        "strategy": performance(simulated),
        "benchmark": performance(bench),
    }

    names = constituents["name"].to_dict()
    site = build_site_data(ledger, weekly, names, simulation)
    write_json(LEDGER_PATH, ledger)
    write_json(SITE_PATH, site)

    print(f"Valore del portafoglio: ${site['equity']:,.2f} | posizioni: {len(site['positions'])}")
    for order in site["orders"]:
        print(f"  Ordine {order['side']}: {order['ticker']}")
    print("Completato.")


if __name__ == "__main__":
    main()
