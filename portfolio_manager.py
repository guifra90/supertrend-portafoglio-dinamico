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
                
    # Ordiniamo gli eventi cronologicamente
    events_df = pd.DataFrame(events)
    if events_df.empty:
        print("Nessun evento generato sulla wishlist.")
        return None, None
        
    events_df.sort_values(by='Date', inplace=True)
    
    # Stato del portafoglio
    capital = initial_capital
    positions = {} # {ticker: {'shares': float, 'buy_price': float, 'allocated_capital': float}}
    portfolio_history = []
    
    for date, group in events_df.groupby('Date'):
        # Prima gestiamo tutte le vendite di questo giorno (per liberare capitale e slot)
        sells = group[group['Type'] == 'SELL']
        for _, sell_event in sells.iterrows():
            ticker = sell_event['Ticker']
            sell_price = sell_event['Price']
            
            if ticker in positions:
                shares = positions[ticker]['shares']
                revenue = shares * sell_price
                capital += revenue
                del positions[ticker]
                
        # Poi gestiamo gli acquisti
        buys = group[group['Type'] == 'BUY']
        for _, buy_event in buys.iterrows():
            ticker = buy_event['Ticker']
            buy_price = buy_event['Price']
            
            # Se non abbiamo già il titolo e abbiamo slot liberi
            if ticker not in positions and len(positions) < max_positions:
                # Calcoliamo quanto allocare (5% del capitale disponibile/corrente)
                # NOTA: qui si può intendere 5% del "capitale totale (inclusivo del controvalore dei titoli a mercato)"
                # oppure 5% dell'equity corrente calcolata mark-to-market. 
                # Per semplicità algoritmica computazionale, usiamo una stima rapida:
                # Equity corrente = Capitale Liquido + Somma(allocated_capital) -> approccio base
                # Per calcolare il VERO mark-to-market servirebbe il prezzo close di ieri per tutti i titoli aperti.
                # Simuliamo un 5% sul balance al netto, o sull'equity iniziale per un calcolo rapido.
                # Per fare le cose per bene, stimiamo l'equity sui prezzi passati:
                current_equity = capital
                for pos_ticker, pos_data in positions.items():
                    # stima del valore usando l'ultimo open price (approssimazione)
                    # Ideally we look up data_dict[pos_ticker].loc[date]['Open'] ma qui è costoso, 
                    # usiamo buy_price come placeholder di valore per ora.
                    # Approccio standard: l'allocation_pct è sull'equity totale (cash + controvalore)
                    try:
                        current_price_of_pos = data_dict[pos_ticker].loc[date]['Open']
                    except:
                        current_price_of_pos = pos_data['buy_price']
                    current_equity += pos_data['shares'] * current_price_of_pos
                    
                allocation = current_equity * allocation_pct
                
                # Se abbiamo abbastanza capitale liquido per questa allocazione
                if capital >= allocation and buy_price > 0:
                    shares = allocation / buy_price
                    positions[ticker] = {
                        'shares': shares,
                        'buy_price': buy_price,
                        'allocated_capital': allocation
                    }
                    capital -= allocation
                    
        # Registriamo lo storico dell'equity a fine giornata (usando le Close)
        end_of_day_equity = capital
        for pos_ticker, pos_data in positions.items():
            try:
                # Close price del giorno per il mark to market
                close_price = data_dict[pos_ticker].loc[date]['Close']
                end_of_day_equity += pos_data['shares'] * close_price
            except KeyError:
                end_of_day_equity += pos_data['allocated_capital']
                
        portfolio_history.append({
            'Date': date,
            'Cash': capital,
            'Equity': end_of_day_equity,
            'Num_Positions': len(positions)
        })
        
    history_df = pd.DataFrame(portfolio_history)
    history_df.set_index('Date', inplace=True)
    
    return history_df, positions
