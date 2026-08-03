import os
import pandas as pd
from data_loader import get_sp500_tickers, get_ftsemib_tickers, download_weekly_data
from indicator import calculate_supertrend
from screener import backtest_single_stock, filter_wishlist
from portfolio_manager import simulate_portfolio

def main():
    print("--- Avvio Strategia Supertrend S&P 500 & FTSE MIB ---")
    
    # 1. Caricamento Dati
    sp500_tickers = get_sp500_tickers()
    ftsemib_tickers = get_ftsemib_tickers()
    
    tickers = sp500_tickers + ftsemib_tickers
    # Rimuovi eventuali duplicati
    tickers = list(set(tickers))
    
    print(f"L'universo iniziale è composto da {len(tickers)} titoli ({len(sp500_tickers)} S&P 500, {len(ftsemib_tickers)} FTSE MIB).")
    
    # Per test rapido, possiamo limitare i ticker.
    # Scommentare questa riga per testare con solo 50 titoli e velocizzare
    # tickers = tickers[:50]
    
    raw_data = download_weekly_data(tickers, years=10, save_path='data/stocks_weekly.csv')
    
    # Siccome download_weekly_data restituisce un multi-index columns, lo dividiamo in un dict
    data_dict = {}
    print("Elaborazione dati e calcolo Supertrend...")
    for ticker in tickers:
        try:
            # Estrai i dati del singolo ticker
            if ticker in raw_data.columns.get_level_values(0):
                df_ticker = raw_data.xs(ticker, level=0, axis=1).dropna(how='all')
                
                # Assicuriamoci che abbia i dati OHLC
                if {'Open', 'High', 'Low', 'Close'}.issubset(df_ticker.columns):
                    # Calcola il supertrend
                    df_ticker = calculate_supertrend(df_ticker, period=10, multiplier=3.0)
                    data_dict[ticker] = df_ticker
        except Exception as e:
            print(f"Errore nell'elaborazione del ticker {ticker}: {e}")
            
    # 2. Screener: Creazione Wishlist
    print("\nAvvio backtest sui singoli titoli per creazione Wishlist...")
    results = []
    for ticker, df in data_dict.items():
        num_trades, gross_profit, gross_loss, profit_factor, win_rate, avg_profit, avg_giveback = backtest_single_stock(df)
        results.append({
            'Ticker': ticker,
            'Num_Trades': num_trades,
            'Gross_Profit': gross_profit,
            'Gross_Loss': gross_loss,
            'Profit_Factor': profit_factor,
            'Win_Rate': win_rate,
            'Avg_Profit': avg_profit,
            'Avg_Giveback': avg_giveback
        })
        
    results_df = pd.DataFrame(results)
    
    # Salviamo le statistiche complete di tutti i titoli
    os.makedirs('output', exist_ok=True)
    results_df.to_csv('output/all_stocks_stats.csv', index=False)
    
    # Filtriamo secondo le regole (Profit Factor >= 3.0, Almeno 3 trades)
    wishlist_df = filter_wishlist(results_df, min_pf=3.0, min_trades=3)
    wishlist_tickers = wishlist_df['Ticker'].tolist()
    
    print(f"\nWishlist generata! {len(wishlist_tickers)} titoli superano i filtri (PF >= 3.0, Trades >= 3).")
    wishlist_df.to_csv('output/wishlist_attuale.csv', index=False)
    print("Wishlist salvata in 'output/wishlist_attuale.csv'")
    
    # Mostriamo quali titoli sono attualmente in segnale BUY nella wishlist per l'operatività reale
    print("\n--- Stato Attuale Titoli in Wishlist ---")
    current_buys = []
    for ticker in wishlist_tickers:
        df = data_dict[ticker]
        if not df.empty and 'Direction' in df.columns:
            last_direction = df['Direction'].iloc[-1]
            if last_direction > 0:
                current_buys.append(ticker)
                
    print(f"I seguenti {len(current_buys)} titoli della Wishlist sono in trend positivo (BUY):")
    print(", ".join(current_buys))
    
    # 3. Simulazione Portafoglio
    print("\nAvvio simulazione di portafoglio storico (sui 10 anni passati) con la Wishlist...")
    history, current_positions = simulate_portfolio(
        data_dict, 
        wishlist_tickers, 
        initial_capital=100000.0, 
        max_positions=20, 
        allocation_pct=0.05
    )
    
    if history is not None and not history.empty:
        history.to_csv('output/portfolio_history.csv')
        initial_equity = 100000.0
        final_equity = history['Equity'].iloc[-1]
        
        # Calcolo CAGR
        days = (pd.to_datetime(history.index[-1]) - pd.to_datetime(history.index[0])).days
        years = days / 365.25
        cagr = ((final_equity / initial_equity) ** (1 / years) - 1) * 100 if years > 0 else 0
        
        print(f"\nRisultati Portafoglio:")
        print(f"Capitale Iniziale: ${initial_equity:,.2f}")
        print(f"Capitale Finale: ${final_equity:,.2f}")
        print(f"Rendimento Totale: {((final_equity/initial_equity) - 1) * 100:.2f}%")
        print(f"CAGR (Rendimento Annualizzato): {cagr:.2f}%")
        print("\nPosizioni aperte a fine simulazione:")
        for t, d in current_positions.items():
            print(f"- {t}: {d['shares']:.2f} quote a prezzo {d['buy_price']:.2f}")
            
        print("\nGenerazione del report analitico con quantstats...")
        import quantstats as qs
        import yfinance as yf
        
        # Calcoliamo i rendimenti del portafoglio convertendo la history settimanale in giornaliera lavorativa
        # Questo è un trucco FONDAMENTALE per far calcolare a QuantStats i CAGR e le Volatilità corrette
        # Usa freq='B' (Business days - 252 all'anno) che è il default implicito di QuantStats.
        history.index = pd.to_datetime(history.index)
        daily_idx = pd.date_range(start=history.index[0], end=history.index[-1], freq='B')
        daily_equity = history['Equity'].reindex(daily_idx).ffill()
        returns = daily_equity.pct_change().dropna()
        
        # Scarichiamo il benchmark in formato GIORNALIERO ('1d')
        print("Scaricando il benchmark S&P 500 (^GSPC) per il calcolo delle statistiche...")
        benchmark_data = yf.download('^GSPC', start=returns.index[0], end=returns.index[-1], interval='1d', progress=False)
        if isinstance(benchmark_data.columns, pd.MultiIndex):
            benchmark_close = benchmark_data.xs('^GSPC', level='Ticker', axis=1, drop_level=True)['Close'] if '^GSPC' in benchmark_data.columns.get_level_values(0) else benchmark_data['Close']
            if isinstance(benchmark_close, pd.DataFrame):
                benchmark_close = benchmark_close.iloc[:, 0]
        else:
            benchmark_close = benchmark_data['Close']
            
        benchmark_returns = benchmark_close.pct_change().dropna()
        
        # Allineamento perfetto degli indici (potrebbero mancare giorni festivi nel benchmark)
        returns.index = returns.index.tz_localize(None)
        benchmark_returns.index = benchmark_returns.index.tz_localize(None)
        # Re-index the benchmark to match our 365-day calendar exactly (ffill per i festivi)
        benchmark_returns = benchmark_returns.reindex(returns.index).fillna(0)
        
        try:
            qs.reports.html(returns, benchmark=benchmark_returns, title="Supertrend S&P500+MIB vs S&P500", output='output/performance_report.html')
            print("Report HTML di performance generato in 'output/performance_report.html'!")
        except Exception as e:
            print(f"Errore nella generazione del report quantstats: {e}")
            
    # --- 4. Esportazione JSON per Frontend ---
    print("\nEsportazione segnali in JSON per la Dashboard Frontend...")
    import json
    import math
    frontend_data = []
    
    for ticker in wishlist_tickers:
        df = data_dict[ticker]
        if not df.empty and 'Direction' in df.columns:
            last_row = df.iloc[-1]
            prev_row = df.iloc[-2] if len(df) > 1 else last_row
            
            last_direction = last_row['Direction']
            prev_direction = prev_row['Direction']
            
            if last_direction > 0 and prev_direction > 0:
                signal = 'LONG'
            elif last_direction < 0 and prev_direction < 0:
                signal = 'SHORT'
            elif last_direction > 0 and prev_direction < 0:
                signal = 'NEW BUY'
            elif last_direction < 0 and prev_direction > 0:
                signal = 'NEW SELL'
            else:
                signal = 'WAIT'
            
            price = last_row['Close']
            supertrend_val = last_row.get('Supertrend', 0)
            
            if pd.isna(price): price = 0
            if pd.isna(supertrend_val): supertrend_val = 0
            
            # Estrazione delle metriche storiche per questo titolo dal dataframe della wishlist
            ticker_stats = wishlist_df[wishlist_df['Ticker'] == ticker]
            if not ticker_stats.empty:
                w_rate = float(ticker_stats['Win_Rate'].iloc[0])
                a_profit = float(ticker_stats['Avg_Profit'].iloc[0])
                a_giveback = float(ticker_stats['Avg_Giveback'].iloc[0])
            else:
                w_rate, a_profit, a_giveback = 0.0, 0.0, 0.0
            
            frontend_data.append({
                'ticker': ticker,
                'signal': signal,
                'price': float(price),
                'supertrend': float(supertrend_val),
                'date': str(df.index[-1].date()),
                'win_rate': w_rate,
                'avg_profit': a_profit,
                'avg_giveback': a_giveback
            })
            
    # Prepara il payload esportato con anche le metriche
    export_payload = {
        "metrics": {
            "cagr": round(cagr, 2) if 'cagr' in locals() else 0,
            "total_return": round(((final_equity/initial_equity) - 1) * 100, 2) if 'final_equity' in locals() else 0
        },
        "signals": frontend_data
    }
            
    with open('output/current_signals.json', 'w') as f:
        json.dump(export_payload, f, indent=4)
    print("Dati frontend salvati in 'output/current_signals.json'!")
        
    print("\nStrategia completata con successo!")

if __name__ == "__main__":
    main()
