"""Trasforma il registro nei dati mostrati dalla dashboard."""
import datetime as dt

import pandas as pd

import config
from portfolio_manager import performance
from screener import trade_stats


def next_update(today=None):
    """Prossimo sabato, giorno dell'esecuzione automatica."""
    today = today or dt.date.today()
    return today + dt.timedelta(days=(5 - today.weekday()) % 7 or 7)


def build_site_data(ledger, weekly, names, simulation):
    equity = ledger["history"][-1]["equity"]
    week = pd.Timestamp(ledger["last_week"])
    positions = []
    for ticker, pos in ledger["positions"].items():
        value = pos["shares"] * pos["last_price"]
        exit_level = None
        df = weekly.get(ticker)
        if df is not None and "Supertrend" in df and week in df.index:
            row = df.loc[week]
            # Supertrend è calcolato su prezzi rettificati: lo riporto al prezzo quotato
            if row["Direction"] > 0:
                exit_level = float(row["Supertrend"] * row["Quoted_Close"] / row["Close"])
        positions.append({
            "ticker": ticker, "name": names.get(ticker, ticker),
            "entry_date": pos["entry_date"], "entry_price": pos["entry_price"],
            "price": pos["last_price"], "value": value, "weight": value / equity * 100,
            "return_pct": (value + pos["dividends"] - pos["cost_basis"]) / pos["cost_basis"] * 100,
            "exit_level": exit_level,
        })
    positions.sort(key=lambda p: -p["value"])

    sells = [t for t in ledger["trades"] if t["side"] == "SELL"]
    closed = trade_stats([t["return_pct"] / 100 for t in sells])
    history = ledger["history"]
    return {
        "generated_at": dt.date.today().isoformat(),
        "next_update": next_update().isoformat(),
        "data_through": history[-1]["date"],
        "start_date": ledger["start_date"],
        "initial_capital": ledger["initial_capital"],
        "equity": equity,
        "cash": ledger["cash"],
        "invested_pct": (equity - ledger["cash"]) / equity * 100,
        "max_positions": config.MAX_POSITIONS,
        "metrics": performance([h["equity"] for h in history]),
        "benchmark_metrics": performance([h["benchmark"] for h in history]),
        "closed_trades": closed,
        "positions": positions,
        "orders": [{**o, "name": names.get(o["ticker"], o["ticker"])} for o in ledger["orders"]],
        "trades": [{**t, "name": names.get(t["ticker"], t["ticker"])} for t in reversed(ledger["trades"][-30:])],
        "history": history,
        "simulation": simulation,
        "rules": {
            "period": config.SUPERTREND_PERIOD, "multiplier": config.SUPERTREND_MULTIPLIER,
            "min_profit_factor": config.MIN_PROFIT_FACTOR, "min_trades": config.MIN_TRADES,
            "allocation_pct": config.ALLOCATION * 100, "cost_pct": config.COST * 100,
        },
    }
