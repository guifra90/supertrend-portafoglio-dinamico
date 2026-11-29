"""Parametri della strategia. Sono le regole documentate in STRATEGIA.md."""

SUPERTREND_PERIOD = 10
SUPERTREND_MULTIPLIER = 3.0

MIN_PROFIT_FACTOR = 3.0
MIN_TRADES = 3

INITIAL_CAPITAL = 100_000.0
MAX_POSITIONS = 20
ALLOCATION = 0.05          # quota del patrimonio per ogni nuovo titolo
COST = 0.001               # costo stimato per operazione (0,1% per lato)

HISTORY_YEARS = 10
SIMULATION_START = "2020-01-01"   # prima serve storia per selezionare i titoli
BENCHMARK = "^SP500TR"            # S&P 500 con dividendi reinvestiti

# Controlli di qualità: sotto queste soglie l'esecuzione si ferma
MIN_CONSTITUENTS = 480
MIN_COVERAGE = 0.95
MAX_MISSING_WEEKS = 3             # poi la posizione viene chiusa all'ultimo prezzo
