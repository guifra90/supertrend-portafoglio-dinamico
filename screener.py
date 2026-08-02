import pandas as pd
import numpy as np

def backtest_single_stock(df):
    """
    Simula la strategia su un singolo titolo.
    Regole:
    - BUY: apertura della candela successiva al primo segnale verde (Direction passa a 1)
    - SELL: apertura della candela successiva al primo segnale rosso (Direction passa a -1)
    
    Ritorna le metriche del backtest: 
    num_trades, gross_profit, gross_loss, profit_factor, win_rate, avg_profit, avg_giveback
    """
    if 'Direction' not in df.columns or len(df) < 2:
        return 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
        
    trades = []
    givebacks = []
    in_position = False
    buy_price = 0.0
    max_price = 0.0
    
    # Identifica i cambi di direzione (segnali)
    signals = df['Direction'].diff()
    trade_signals = signals.shift(1)
    
    for date, row in df.iterrows():
        signal = trade_signals.loc[date]
        
        if pd.isna(signal):
            continue
            
        # Segnale di BUY
        if signal > 0 and not in_position:
            buy_price = row['Open']
            max_price = row['High']
            in_position = True
            
        # Segnale di SELL
        elif signal < 0 and in_position:
            sell_price = row['Open']
            trade_return = (sell_price - buy_price) / buy_price
            trades.append(trade_return)
            
            # Calcolo giveback solo per trade che sono andati in profitto
            if max_price > buy_price:
                giveback = (max_price - sell_price) / max_price
                givebacks.append(giveback)
                
            in_position = False
            
        # Aggiornamento picco massimo durante il trade
        if in_position:
            if row['High'] > max_price:
                max_price = row['High']
            
    # Trade aperto a fine simulazione
    if in_position:
        sell_price = df.iloc[-1]['Close']
        trade_return = (sell_price - buy_price) / buy_price
        trades.append(trade_return)
        # Anche qui diamo un'idea del giveback latente se in profitto
        if max_price > buy_price:
            giveback = (max_price - sell_price) / max_price
            givebacks.append(giveback)
        
    num_trades = len(trades)
    if num_trades == 0:
        return 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
        
    trades_arr = np.array(trades)
    winning_trades = trades_arr[trades_arr > 0]
    losing_trades = trades_arr[trades_arr <= 0]
    
    gross_profit = winning_trades.sum() if len(winning_trades) > 0 else 0.0
    gross_loss = abs(losing_trades.sum()) if len(losing_trades) > 0 else 0.0
    
    if gross_loss == 0:
        profit_factor = 999.0 if gross_profit > 0 else 0.0
    else:
        profit_factor = gross_profit / gross_loss
        
    # Nuove Metriche Statistiche
    win_rate = (len(winning_trades) / num_trades * 100) if num_trades > 0 else 0.0
    avg_profit = (trades_arr.mean() * 100) if num_trades > 0 else 0.0
    avg_giveback = -(np.mean(givebacks) * 100) if len(givebacks) > 0 else 0.0 # Valore negativo
        
    return num_trades, gross_profit, gross_loss, profit_factor, win_rate, avg_profit, avg_giveback

def filter_wishlist(results_df, min_pf=3.0, min_trades=3):
    """
    Filtra i risultati dei singoli titoli per ottenere la wishlist.
    """
    filtered = results_df[(results_df['Profit_Factor'] >= min_pf) & (results_df['Num_Trades'] >= min_trades)]
    return filtered.sort_values(by='Profit_Factor', ascending=False)
