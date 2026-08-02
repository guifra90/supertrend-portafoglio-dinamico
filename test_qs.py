import pandas as pd
import quantstats as qs
import numpy as np

dates = pd.date_range("2010-01-01", "2020-01-01", freq="W")
returns = pd.Series(np.random.normal(0.002, 0.02, len(dates)), index=dates)
try:
    qs.reports.html(returns, output="test_report.html", periods=52)
    print("SUCCESS: qs.reports.html accetta periods=52")
except Exception as e:
    print("ERRORE:", e)
