"""Portafoglio modello dal vivo (registro permanente) e simulazione storica.

Il registro viene solo esteso: le operazioni e i valori già scritti non vengono
mai ricalcolati.
"""
import copy

import numpy as np
import pandas as pd

import config
from screener import is_new_buy, is_red, qualifies, rank_key, trade_returns, trade_stats

WEEK = pd.Timedelta(days=7)


def _iso(date):
    return pd.Timestamp(date).strftime("%Y-%m-%d")


def generate_orders(ledger, weekly, week):
    """Ordini da eseguire all'apertura della settimana successiva a `week`."""
    held = ledger["positions"]
    sells = [
        {"ticker": t, "side": "SELL", "signal_week": _iso(week)}
        for t in sorted(held)
        if t in weekly and is_red(weekly[t], week)
    ]
    candidates = []
    for ticker, df in weekly.items():
        if ticker in held or "Direction" not in df.columns or not is_new_buy(df, week):
            continue
        # I titoli usciti dall'indice restano scaricati solo per gestire la vendita
        if not df.attrs.get("member", True):
            continue
        stats = trade_stats([r for _, r in trade_returns(df.loc[:week])])
        if qualifies(stats):
            candidates.append((rank_key(ticker, stats), ticker, stats))
    free = max(config.MAX_POSITIONS - len(held) + len(sells), 0)
    buys = [
        {"ticker": t, "side": "BUY", "signal_week": _iso(week), **stats}
        for _, t, stats in sorted(candidates)[:free]
    ]
    return sells + buys


def new_ledger(weekly, benchmark_close, week):
    """Crea il portafoglio: solo liquidità, con gli ordini per la settimana successiva."""
    ledger = {
        "start_date": _iso(week + WEEK),
        "initial_capital": config.INITIAL_CAPITAL,
        "cash": config.INITIAL_CAPITAL,
        "benchmark_start": float(benchmark_close),
        "last_week": _iso(week),
        "positions": {},
        "orders": [],
        "trades": [],
        "history": [{
            "date": _iso(week + pd.Timedelta(days=4)),
            "equity": config.INITIAL_CAPITAL,
            "benchmark": config.INITIAL_CAPITAL,
        }],
    }
    ledger["orders"] = generate_orders(ledger, weekly, week)
    return ledger


def _corporate_actions(ledger, daily, day):
    for ticker, pos in ledger["positions"].items():
        df = daily.get(ticker)
        if df is None or day not in df.index:
            continue
        row = df.loc[day]
        if row["Split"] != 1:
            pos["shares"] *= float(row["Split"])
            pos["entry_price"] /= float(row["Split"])
            pos["last_price"] /= float(row["Split"])
        if row["Dividends"] > 0:
            amount = pos["shares"] * float(row["Dividends"])
            pos["dividends"] += amount
            ledger["cash"] += amount


def _sell(ledger, ticker, price, day, reason):
    pos = ledger["positions"].pop(ticker)
    proceeds = pos["shares"] * price * (1 - config.COST)
    ledger["cash"] += proceeds
    pnl = proceeds + pos["dividends"] - pos["cost_basis"]
    ledger["trades"].append({
        "date": _iso(day), "ticker": ticker, "side": "SELL", "price": price,
        "shares": pos["shares"], "reason": reason,
        "pnl": pnl, "return_pct": pnl / pos["cost_basis"] * 100,
    })


def _buy(ledger, ticker, day, daily, opens):
    if ticker in ledger["positions"] or len(ledger["positions"]) >= config.MAX_POSITIONS:
        return
    equity = ledger["cash"] + sum(
        p["shares"] * opens.get(t, p["last_price"]) for t, p in ledger["positions"].items()
    )
    amount = equity * config.ALLOCATION
    if ledger["cash"] < amount - 0.01:
        return  # liquidità insufficiente: il segnale viene saltato
    price = opens[ticker]
    shares = amount / (price * (1 + config.COST))
    ledger["cash"] -= amount
    ledger["positions"][ticker] = {
        "shares": shares, "entry_date": _iso(day), "entry_price": price,
        "cost_basis": amount, "dividends": 0.0, "last_price": price, "missing_weeks": 0,
    }
    ledger["trades"].append({
        "date": _iso(day), "ticker": ticker, "side": "BUY", "price": price, "shares": shares,
    })


def process_week(ledger, weekly, daily, benchmark, week):
    """Restituisce un nuovo registro aggiornato con la settimana `week` (un lunedì)."""
    ledger = copy.deepcopy(ledger)
    days = benchmark.loc[week:week + pd.Timedelta(days=4)].index
    if len(days) == 0:
        raise RuntimeError(f"Dati del benchmark mancanti per la settimana {_iso(week)}")

    for number, day in enumerate(days):
        _corporate_actions(ledger, daily, day)
        if number > 0:
            continue
        # Prima seduta della settimana: esecuzione degli ordini all'apertura
        opens = {t: float(df.loc[day, "Open"]) for t, df in daily.items() if day in df.index}
        pending = []
        for order in ledger["orders"]:
            ticker = order["ticker"]
            if order["side"] == "SELL" and ticker in ledger["positions"]:
                if ticker in opens:
                    _sell(ledger, ticker, opens[ticker], day, "segnale")
                else:
                    pending.append(order)
        for order in ledger["orders"]:
            if order["side"] == "BUY" and order["ticker"] in opens:
                _buy(ledger, order["ticker"], day, daily, opens)
        ledger["orders"] = pending

    for ticker in list(ledger["positions"]):
        pos = ledger["positions"][ticker]
        df = daily.get(ticker)
        closes = df.loc[week:days[-1], "Close"] if df is not None else []
        if len(closes):
            pos["last_price"] = float(closes.iloc[-1])
            pos["missing_weeks"] = 0
        else:
            pos["missing_weeks"] += 1
            if pos["missing_weeks"] >= config.MAX_MISSING_WEEKS:
                _sell(ledger, ticker, pos["last_price"], days[-1], "dati non disponibili")

    equity = ledger["cash"] + sum(p["shares"] * p["last_price"] for p in ledger["positions"].values())
    ledger["history"].append({
        "date": _iso(days[-1]),
        "equity": equity,
        "benchmark": ledger["initial_capital"] * float(benchmark.loc[days[-1]]) / ledger["benchmark_start"],
    })
    ledger["last_week"] = _iso(week)
    ledger["orders"] = generate_orders(ledger, weekly, week)
    return ledger


def simulate_history(weekly, added, max_positions=config.MAX_POSITIONS):
    """Simulazione storica senza dati futuri.

    A ogni data un titolo è acquistabile solo se i trade GIÀ CHIUSI rispettano i
    criteri della wishlist e se era già entrato nell'indice. Restano esclusi i
    titoli usciti dall'S&P 500 (distorsione di sopravvivenza).
    """
    index = pd.DatetimeIndex(sorted(set().union(*[df.index for df in weekly.values()])))
    buys, sells = {}, {}
    for ticker, df in weekly.items():
        if "Direction" not in df.columns:
            continue
        signals = df["Direction"].diff().shift(1)
        closed, entry = [], None
        joined = added.get(ticker)
        for date, signal, price in zip(df.index, signals, df["Open"]):
            if signal > 0 and entry is None:
                entry = price
                stats = trade_stats(closed)
                if qualifies(stats) and not (pd.notna(joined) and date < joined):
                    buys.setdefault(date, []).append((rank_key(ticker, stats), ticker))
            elif signal < 0 and entry is not None:
                closed.append(price * (1 - config.COST) / (entry * (1 + config.COST)) - 1)
                entry = None
                sells.setdefault(date, []).append(ticker)

    opens = {t: df["Open"].reindex(index) for t, df in weekly.items()}
    closes = {t: df["Close"].reindex(index).ffill() for t, df in weekly.items()}
    cash, positions, equity = config.INITIAL_CAPITAL, {}, []
    start = pd.Timestamp(config.SIMULATION_START)
    for date in index[index >= start]:
        for ticker in sells.get(date, []):
            if ticker in positions:
                cash += positions.pop(ticker) * opens[ticker][date] * (1 - config.COST)
        for _, ticker in sorted(buys.get(date, [])):
            if ticker in positions or len(positions) >= max_positions:
                continue
            value = cash
            for held, shares in positions.items():
                price = opens[held][date]
                value += shares * (closes[held][date] if np.isnan(price) else price)
            amount = value * config.ALLOCATION
            if cash >= amount - 0.01:
                positions[ticker] = amount / (opens[ticker][date] * (1 + config.COST))
                cash -= amount
        equity.append(cash + sum(s * closes[t][date] for t, s in positions.items()))
    return pd.Series(equity, index=index[index >= start], dtype=float)


def performance(equity, periods_per_year=52):
    """Metriche di una serie settimanale di valori (tasso privo di rischio = 0)."""
    equity = pd.Series(equity, dtype=float)
    returns = equity.pct_change().dropna()
    result = {
        "total_return": float((equity.iloc[-1] / equity.iloc[0] - 1) * 100),
        "max_drawdown": float((equity / equity.cummax() - 1).min() * 100),
        "weeks": int(len(returns)),
        "cagr": None, "volatility": None, "sharpe": None,
    }
    # Sotto un anno di storia le metriche annualizzate non sono significative
    if len(returns) >= periods_per_year:
        years = len(returns) / periods_per_year
        std = returns.std()
        result["cagr"] = float(((equity.iloc[-1] / equity.iloc[0]) ** (1 / years) - 1) * 100)
        result["volatility"] = float(std * np.sqrt(periods_per_year) * 100)
        result["sharpe"] = float(returns.mean() / std * np.sqrt(periods_per_year)) if std > 0 else None
    return result
