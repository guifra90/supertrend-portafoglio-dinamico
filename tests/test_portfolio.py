import datetime as dt
import unittest
from zoneinfo import ZoneInfo

import pandas as pd

import config
from data_loader import as_traded, last_completed_week
from portfolio_manager import new_ledger, performance, process_week
from screener import qualifies, trade_returns, trade_stats

W0, W1 = pd.Timestamp("2026-01-05"), pd.Timestamp("2026-01-12")


def days(week):
    return pd.date_range(week, periods=5, freq="D")


def daily(open_=100.0, close=110.0, week=W1, dividends=None, splits=None):
    df = pd.DataFrame({"Open": open_, "Close": close, "Dividends": 0.0, "Split": 1.0}, index=days(week))
    for day, value in (dividends or {}).items():
        df.iloc[day, df.columns.get_loc("Dividends")] = value
    for day, value in (splits or {}).items():
        df.iloc[day, df.columns.get_loc("Split")] = value
    return df


def ledger_with(orders, cash=config.INITIAL_CAPITAL):
    ledger = new_ledger({}, 100.0, W0)
    ledger.update(orders=orders, cash=cash)
    return ledger


def order(ticker, side="BUY"):
    return {"ticker": ticker, "side": side, "signal_week": "2026-01-05"}


BENCH = pd.Series(100.0, index=days(W1))


class LedgerTest(unittest.TestCase):
    def test_buy_uses_five_percent_at_open_including_cost(self):
        result = process_week(ledger_with([order("A")]), {}, {"A": daily()}, BENCH, W1)
        pos = result["positions"]["A"]
        self.assertAlmostEqual(result["cash"], 95_000)
        self.assertAlmostEqual(pos["shares"], 5_000 / (100 * 1.001))
        self.assertAlmostEqual(result["history"][-1]["equity"], 95_000 + pos["shares"] * 110)

    def test_never_more_than_max_positions(self):
        tickers = [f"T{i}" for i in range(25)]
        result = process_week(ledger_with([order(t) for t in tickers]), {},
                              {t: daily() for t in tickers}, BENCH, W1)
        self.assertEqual(len(result["positions"]), config.MAX_POSITIONS)
        self.assertGreaterEqual(result["cash"], -0.01)

    def test_input_ledger_is_not_modified(self):
        before = ledger_with([order("A")])
        process_week(before, {}, {"A": daily()}, BENCH, W1)
        self.assertEqual(before["positions"], {})
        self.assertEqual(len(before["history"]), 1)

    def test_split_and_dividend(self):
        data = {"A": daily(close=50.0, splits={2: 2.0}, dividends={3: 1.0})}
        result = process_week(ledger_with([order("A")]), {}, data, BENCH, W1)
        pos = result["positions"]["A"]
        shares = 2 * 5_000 / (100 * 1.001)
        self.assertAlmostEqual(pos["shares"], shares)
        self.assertAlmostEqual(pos["dividends"], shares)
        self.assertAlmostEqual(result["cash"], 95_000 + shares)

    def test_sell_records_net_result(self):
        first = process_week(ledger_with([order("A")]), {}, {"A": daily()}, BENCH, W1)
        first["orders"] = [order("A", "SELL")]
        w2 = W1 + pd.Timedelta(days=7)
        second = process_week(first, {}, {"A": daily(120, 120, w2)}, pd.Series(100.0, days(w2)), w2)
        trade = second["trades"][-1]
        self.assertEqual(second["positions"], {})
        self.assertAlmostEqual(trade["return_pct"], (120 * 0.999 / (100 * 1.001) - 1) * 100)
        self.assertAlmostEqual(second["cash"], config.INITIAL_CAPITAL + trade["pnl"])

    def test_missing_benchmark_stops_the_run(self):
        with self.assertRaises(RuntimeError):
            process_week(ledger_with([]), {}, {}, pd.Series(dtype=float, index=pd.DatetimeIndex([])), W1)


class DataAndMetricsTest(unittest.TestCase):
    def test_incomplete_week_is_excluded(self):
        ny = ZoneInfo("America/New_York")
        self.assertEqual(last_completed_week(dt.datetime(2026, 1, 14, 12, tzinfo=ny)), W0)
        self.assertEqual(last_completed_week(dt.datetime(2026, 1, 16, 18, tzinfo=ny)), W1)

    def test_prices_restored_before_split(self):
        df = pd.DataFrame({"Open": [50.0, 50.0], "Close": [50.0, 50.0], "Dividends": [0.5, 0.0],
                           "Stock Splits": [0.0, 2.0]}, index=days(W1)[:2])
        result = as_traded(df)
        self.assertEqual(list(result["Open"]), [100.0, 50.0])
        self.assertEqual(result["Dividends"].iloc[0], 1.0)

    def test_signal_executes_on_following_open(self):
        df = pd.DataFrame({"Direction": [-1, 1, 1, -1, -1], "Open": [10, 11, 20, 25, 30]},
                          index=pd.date_range(W0, periods=5, freq="7D"))
        [(date, value)] = trade_returns(df, cost=0)
        self.assertEqual(date, df.index[4])
        self.assertAlmostEqual(value, 30 / 20 - 1)

    def test_wishlist_rules(self):
        self.assertTrue(qualifies(trade_stats([0.3, 0.1, -0.1])))
        self.assertFalse(qualifies(trade_stats([0.2, 0.05, -0.1])))
        self.assertFalse(qualifies(trade_stats([0.3, 0.1])))
        self.assertIsNone(trade_stats([0.1, 0.1, 0.1])["profit_factor"])

    def test_annualised_metrics_need_a_year(self):
        self.assertIsNone(performance([100, 101])["cagr"])
        result = performance([100 * 1.001 ** i for i in range(53)])
        self.assertAlmostEqual(result["cagr"], (1.001 ** 52 - 1) * 100)


if __name__ == "__main__":
    unittest.main()
