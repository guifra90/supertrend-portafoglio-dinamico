import pandas as pd
import yfinance as yf
import requests
import datetime
import os

import io

def get_sp500_tickers():
    print("Scaricando la lista dei ticker S&P 500 da Wikipedia...")
    url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
    
    # Wikipedia blocca i bot senza un User-Agent valido
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(url, headers=headers)
    
    # Passa l'HTML text a pandas usando StringIO per Pandas 2.0+
    tables = pd.read_html(io.StringIO(response.text))
    df = tables[0]
    tickers = df['Symbol'].tolist()
    # yfinance uses '-' instead of '.' for classes (e.g. BRK.B -> BRK-B)
    tickers = [ticker.replace('.', '-') for ticker in tickers]
    return tickers

def get_ftsemib_tickers():
    print("Scaricando la lista dei ticker FTSE MIB da Wikipedia...")
    url = 'https://en.wikipedia.org/wiki/FTSE_MIB'
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
    }
    response = requests.get(url, headers=headers)
    tables = pd.read_html(io.StringIO(response.text))
    # Il FTSE MIB è nella seconda tabella
    df = tables[1]
    
    if 'Ticker' in df.columns:
        tickers = df['Ticker'].tolist()
    elif 'Alphanumeric code' in df.columns:
        tickers = df['Alphanumeric code'].tolist()
    else:
        tickers = df.iloc[:, 0].tolist()
        
    # Assicurati che i ticker italiani abbiano il suffisso .MI per yfinance
    tickers = [t if str(t).endswith('.MI') else f"{t}.MI" for t in tickers]
    return tickers

def download_weekly_data(tickers, years=10, save_path='data/sp500_weekly.csv'):
    if os.path.exists(save_path):
        print(f"File {save_path} trovato. Caricamento dati da cache...")
        # L'indice potrebbe aver bisogno di parsing delle date
        df = pd.read_csv(save_path, header=[0, 1], index_col=0, parse_dates=True)
        return df

    print(f"Scaricando i dati storici (ultimi {years} anni) per {len(tickers)} ticker...")
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=int(365.25 * years))
    
    # Usa threads=True per velocizzare
    # interval='1wk' restituisce dati settimanali
    data = yf.download(
        tickers, 
        start=start_date, 
        end=end_date, 
        interval='1wk', 
        group_by='ticker',
        auto_adjust=True,
        threads=True
    )
    
    # Crea la directory se non esiste
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    
    # Salva il dataset scaricato per evitare di ripetere il download
    print(f"Salvataggio dati in {save_path}...")
    data.to_csv(save_path)
    return data

if __name__ == "__main__":
    sp500 = get_sp500_tickers()
    mib = get_ftsemib_tickers()
    print(f"Trovati {len(sp500)} ticker S&P 500 e {len(mib)} ticker FTSE MIB.")
    # Esempio test veloce con 5 ticker
    df = download_weekly_data(sp500[:3] + mib[:2], years=1, save_path='data/test_weekly.csv')
    print(df.head())
