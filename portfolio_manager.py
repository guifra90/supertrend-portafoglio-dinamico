import pandas as pd

def simulate_portfolio(data_dict, wishlist_tickers, initial_capital=100000.0, max_positions=20, allocation_pct=0.05):
    """
    Simula il portafoglio storicamente sulle azioni della wishlist.
    
    data_dict: dict con chiave ticker e valore DataFrame (con OHLC, Supertrend, Direction)
    wishlist_tickers: lista dei ticker filtrati (la nostra wishlist)
    
    Regole:
    - Capitale iniziale e dinamico
    - Alloca il 5% (allocation_pct) del capitale *corrente* per ogni operazione
    - Max 20 posizioni aperte contemporaneamente
    """
    
    # Raccogliamo tutti i segnali in una struttura unificata basata sulle date
    events = []
    
    for ticker in wishlist_tickers:
        if ticker not in data_dict:
            continue
            
        df = data_dict[ticker]
        if df.empty or 'Direction' not in df.columns:
            continue
            
        signals = df['Direction'].diff()
        trade_signals = signals.shift(1) # Segnale applicato alla candela successiva
        
        for date, row in df.iterrows():
            sig = trade_signals.loc[date]
            if pd.isna(sig):
                continue
                
            if sig > 0:
                events.append({'Date': date, 'Ticker': ticker, 'Type': 'BUY', 'Price': row['Open']})
            elif sig < 0:
                events.append({'Date': date, 'Ticker': ticker, 'Type': 'SELL', 'Price': row['Open']})
                
    # Creazione della timeline continua (tutte le date disponibili nei dati)
    all_dates = pd.DatetimeIndex([])
    for df in data_dict.values():
        all_dates = all_dates.union(df.index)
    all_dates = all_dates.sort_values().unique()

    # Ordiniamo gli eventi cronologicamente e raggruppiamo per data
    events_df = pd.DataFrame(events)
    has_events = not events_df.empty
    
    # Stato del portafoglio
    capital = initial_capital
    positions = {} # {ticker: {'shares': float, 'buy_price': float, 'last_known_price': float}}
    portfolio_history = []
    
    for date in all_dates:
        # Se ci sono eventi in questa data, processiamoli
        if has_events:
            daily_events = events_df[events_df['Date'] == date]
            
            if not daily_events.empty:
                # 1. Gestiamo le vendite (per liberare capitale)
                sells = daily_events[daily_events['Type'] == 'SELL']
                for _, sell_event in sells.iterrows():
                    ticker = sell_event['Ticker']
                    sell_price = sell_event['Price']
                    
                    if ticker in positions:
                        shares = positions[ticker]['shares']
                        revenue = shares * sell_price
                        capital += revenue
                        del positions[ticker]
                        
                # 2. Gestiamo gli acquisti
                buys = daily_events[daily_events['Type'] == 'BUY']
                for _, buy_event in buys.iterrows():
                    ticker = buy_event['Ticker']
                    buy_price = buy_event['Price']
                    
                    if ticker not in positions and len(positions) < max_positions:
                        # Stima del capitale totale corrente (mark-to-market)
                        current_equity = capital
                        for pos_ticker, pos_data in positions.items():
                            try:
                                current_price = data_dict[pos_ticker].loc[date]['Open']
                            except KeyError:
                                current_price = pos_data['last_known_price']
                            current_equity += pos_data['shares'] * current_price
                            
                        allocation = current_equity * allocation_pct
                        
                        if capital >= allocation and buy_price > 0:
                            shares = allocation / buy_price
                            positions[ticker] = {
                                'shares': shares,
                                'buy_price': buy_price,
                                'last_known_price': buy_price
                            }
                            capital -= allocation
                            
        # Fine della giornata/settimana: MTM (Mark-to-Market)
        end_of_day_equity = capital
        for pos_ticker, pos_data in positions.items():
            try:
                close_price = data_dict[pos_ticker].loc[date]['Close']
                pos_data['last_known_price'] = close_price # Aggiorna il prezzo noto
                end_of_day_equity += pos_data['shares'] * close_price
            except KeyError:
                end_of_day_equity += pos_data['shares'] * pos_data['last_known_price']
                
        portfolio_history.append({
            'Date': date,
            'Cash': capital,
            'Equity': end_of_day_equity,
            'Num_Positions': len(positions)
        })
        
    history_df = pd.DataFrame(portfolio_history)
    if not history_df.empty:
        history_df.set_index('Date', inplace=True)
    
    return history_df, positions
