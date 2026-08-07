import pandas as pd
import yfinance as yf
from indicator import calculate_supertrend
from screener import backtest_single_stock

data = yf.download('NVDA', period='10y', interval='1wk', progress=False)
if isinstance(data.columns, pd.MultiIndex):
    data.columns = data.columns.droplevel(1)
data = calculate_supertrend(data)

in_position = False
buy_price = 0.0
signals = data['Direction'].diff()
trade_signals = signals.shift(1)

for date, row in data.iterrows():
    signal = trade_signals.loc[date]
    if pd.isna(signal):
        continue
    if signal > 0 and not in_position:
        buy_price = row['Open']
        print(f"BUY at {date.date()} for {buy_price:.2f}")
        in_position = True
    elif signal < 0 and in_position:
        sell_price = row['Open']
        print(f"SELL at {date.date()} for {sell_price:.2f} | Profit: {((sell_price - buy_price)/buy_price)*100:.2f}%")
        in_position = False
if in_position:
    sell_price = data.iloc[-1]['Close']
    print(f"OPEN TRADE currently at {data.index[-1].date()} for {sell_price:.2f} | Profit: {((sell_price - buy_price)/buy_price)*100:.2f}%")
