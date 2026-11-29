# Portafoglio Dinamico Supertrend

Portafoglio di azioni S&P 500 gestito con l'indicatore Supertrend.
I parametri sono in `config.py`.

## 1. Wishlist
- **Universo:** i titoli dell'S&P 500.
- **Screening:** backtest settimanale degli ultimi 10 anni per ogni titolo.
- **Criterio:** Profit Factor di almeno 3,0.
- **Frequenza:** esclusi i titoli con meno di 3 trade.

## 2. Indicatore
Supertrend settimanale, periodo 10 (ATR) e moltiplicatore 3,0.

## 3. Regole operative
- **BUY:** ingresso alla candela successiva al segnale verde.
- **SELL:** uscita alla candela successiva al segnale rosso.
- **Money management:** al massimo 20 titoli, 5% del capitale ciascuno.

## Scelte di implementazione
| Tema | Scelta |
|---|---|
| Avvio | 100.000 $ in liquidità; si comprano solo i nuovi segnali successivi all'avvio |
| Trade usati per la selezione | Solo conclusi, al netto dei costi |
| Troppi segnali | Precedenza al Profit Factor più alto, poi al rendimento medio |
| Liquidità sotto il 5% | Il segnale viene saltato |
| Esecuzione | Apertura della prima seduta della settimana successiva |
| Costi | 0,1% per operazione (stima) |
| Dividendi | Accreditati in liquidità alla data di stacco |
| Benchmark | S&P 500 Total Return |
| Titolo uscito dall'indice | Resta fino al segnale rosso |
| Dati assenti per 3 settimane | Posizione chiusa all'ultimo prezzo noto |
| Non considerati | Tasse, cambio EUR/USD, interessi sulla liquidità, scissioni societarie |

## Registro
`portfolio/ledger.json` è la storia del portafoglio dal vivo. Viene solo esteso:
non va cancellato né modificato a mano.

## Comandi
    venv/bin/python main.py                          # aggiorna dati e portafoglio
    venv/bin/python -m unittest discover -s tests -t .   # test
    ./start.sh                                       # dashboard locale
