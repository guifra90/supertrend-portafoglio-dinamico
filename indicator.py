import pandas as pd
import pandas_ta as ta

def calculate_supertrend(df, period=10, multiplier=3.0):
    """
    Calcola il Supertrend utilizzando pandas_ta.
    Si aspetta un DataFrame con colonne 'High', 'Low', 'Close'.
    
    Ritorna il DataFrame originale con l'aggiunta delle colonne:
    - 'Supertrend': il valore della linea
    - 'Direction': 1 (verde/bullish) o -1 (rosso/bearish)
    """
    # Verifica che ci siano dati a sufficienza
    if len(df) < period:
        return df
        
    # Calcola il supertrend
    st = ta.supertrend(high=df['High'], low=df['Low'], close=df['Close'], length=period, multiplier=multiplier)
    
    if st is None or st.empty:
        return df
        
    # I nomi delle colonne generate da pandas_ta dipendono dai parametri, es. SUPERT_10_3.0, SUPERTd_10_3.0
    col_name = f"SUPERT_{period}_{multiplier}"
    dir_name = f"SUPERTd_{period}_{multiplier}"
    
    if col_name in st.columns and dir_name in st.columns:
        df['Supertrend'] = st[col_name]
        df['Direction'] = st[dir_name]
        
    return df
