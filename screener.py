"""Backtest del singolo titolo e criteri della wishlist."""
import numpy as np

import config


def trade_returns(df, cost=config.COST):
    """Elenco (data di uscita, rendimento netto) dei trade chiusi.

    Acquisto all'apertura della settimana successiva al segnale verde, vendita
    all'apertura della settimana successiva al segnale rosso.
    """
    if "Direction" not in df.columns:
        return []
    signals = df["Direction"].diff().shift(1)
    trades, entry = [], None
    for date, signal, open_price in zip(df.index, signals, df["Open"]):
        if signal > 0 and entry is None:
            entry = open_price
        elif signal < 0 and entry is not None:
            trades.append((date, open_price * (1 - cost) / (entry * (1 + cost)) - 1))
            entry = None
    return trades


def trade_stats(returns):
    """Statistiche su una lista di rendimenti. Profit Factor None = nessuna perdita."""
    r = np.asarray(returns, dtype=float)
    if len(r) == 0:
        return {"num_trades": 0, "profit_factor": 0.0, "win_rate": 0.0, "avg_return": 0.0}
    gains, losses = r[r > 0].sum(), -r[r <= 0].sum()
    if losses > 0:
        profit_factor = float(gains / losses)
    else:
        profit_factor = None if gains > 0 else 0.0
    return {
        "num_trades": int(len(r)),
        "profit_factor": profit_factor,
        "win_rate": float((r > 0).mean() * 100),
        "avg_return": float(r.mean() * 100),
    }


def qualifies(stats):
    pf = stats["profit_factor"]
    return stats["num_trades"] >= config.MIN_TRADES and (pf is None or pf >= config.MIN_PROFIT_FACTOR)


def rank_key(ticker, stats):
    """Priorità quando i segnali superano i posti: Profit Factor, poi rendimento medio."""
    pf = stats["profit_factor"]
    return (-(float("inf") if pf is None else pf), -stats["avg_return"], ticker)


def is_new_buy(df, week):
    d = df["Direction"].loc[:week].dropna()
    return len(d) >= 2 and d.index[-1] == week and d.iloc[-1] > 0 and d.iloc[-2] < 0


def is_red(df, week):
    d = df["Direction"].loc[:week].dropna()
    return len(d) >= 1 and d.index[-1] == week and d.iloc[-1] < 0
