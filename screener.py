import pandas as pd
import numpy as np

def backtest_single_stock(df):
    """
    Simula la strategia su un singolo titolo.
    Regole:
    - BUY: apertura della candela successiva al primo segnale verde (Direction passa a 1)
    - SELL: apertura della candela successiva al primo segnale rosso (Direction passa a -1)
    
    Ritorna le metriche del backtest: number_of_trades, gross_profit, gross_loss, profit_factor
    """
    if 'Direction' not in df.columns or len(df) < 2:
        return 0, 0.0, 0.0, 0.0
        
    trades = []
    in_position = False
    buy_price = 0.0
    
    # Identifica i cambi di direzione (segnali)
    # df['Direction'].shift(1) prende il valore della riga precedente
    signals = df['Direction'].diff()
    # signals > 0 significa che si è passati da -1 a 1 (BUY)
    # signals < 0 significa che si è passati da 1 a -1 (SELL)
    
    # Per gestire l'ingresso alla "candela successiva", shiftiamo i segnali in avanti di 1
    # Così il segnale generato al giorno T sarà applicato all'apertura del giorno T+1
    trade_signals = signals.shift(1)
    
    for date, row in df.iterrows():
        signal = trade_signals.loc[date]
        
        if pd.isna(signal):
            continue
            
        # Segnale di BUY (passaggio da -1 a 1 significa differenza = 2, ma controlliamo solo > 0)
        if signal > 0 and not in_position:
            buy_price = row['Open']
            in_position = True
            
        # Segnale di SELL (passaggio da 1 a -1 significa differenza = -2, ma controlliamo < 0)
        elif signal < 0 and in_position:
            sell_price = row['Open']
            # Calcoliamo il rendimento percentuale del trade
            trade_return = (sell_price - buy_price) / buy_price
            trades.append(trade_return)
            in_position = False
            
    # Se a fine periodo abbiamo ancora una posizione aperta, la chiudiamo fittiziamente 
    # all'ultimo prezzo di chiusura per valutarne la performance (opzionale, ma consigliato per i test storici)
    if in_position:
        sell_price = df.iloc[-1]['Close']
        trade_return = (sell_price - buy_price) / buy_price
        trades.append(trade_return)
        
    num_trades = len(trades)
    if num_trades == 0:
        return 0, 0.0, 0.0, 0.0
        
    trades_arr = np.array(trades)
    winning_trades = trades_arr[trades_arr > 0]
    losing_trades = trades_arr[trades_arr <= 0]
    
    gross_profit = winning_trades.sum() if len(winning_trades) > 0 else 0.0
    gross_loss = abs(losing_trades.sum()) if len(losing_trades) > 0 else 0.0
    
    if gross_loss == 0:
        profit_factor = 999.0 if gross_profit > 0 else 0.0
    else:
        profit_factor = gross_profit / gross_loss
        
    return num_trades, gross_profit, gross_loss, profit_factor

def filter_wishlist(results_df, min_pf=3.0, min_trades=3):
    """
    Filtra i risultati dei singoli titoli per ottenere la wishlist.
    """
    filtered = results_df[(results_df['Profit_Factor'] >= min_pf) & (results_df['Num_Trades'] >= min_trades)]
    return filtered.sort_values(by='Profit_Factor', ascending=False)
