from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import subprocess
import os

app = FastAPI()

# Permettiamo al frontend Vite (in esecuzione su una porta diversa) di comunicare con questa API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/regenerate")
async def regenerate_strategy():
    """
    Questo endpoint elimina la cache dei dati vecchi (forzando il download dei nuovi prezzi),
    esegue l'intero algoritmo main.py, e copia i risultati nel frontend.
    """
    # 1. Elimina la cache per forzare l'uso di dati aggiornati
    cache_path = "data/stocks_weekly.csv"
    if os.path.exists(cache_path):
        try:
            os.remove(cache_path)
            print(f"Cache eliminata: {cache_path}")
        except Exception as e:
            return {"status": "error", "message": f"Errore nell'eliminazione della cache: {e}"}
            
    # 2. Avvia main.py come sottoprocesso
    try:
        print("Avvio di main.py in corso...")
        # Esegue python3 main.py (deve essere avviato nell'ambiente virtuale)
        process = subprocess.run(["python3", "main.py"], capture_output=True, text=True)
        
        if process.returncode != 0:
            print("Errore durante l'esecuzione di main.py:\n", process.stderr)
            return {"status": "error", "message": "Lo script Python ha generato un errore.", "logs": process.stderr}
            
        print("Esecuzione completata con successo. Copia dei risultati al frontend...")
        
        # 3. Copia il file JSON aggiornato nella cartella public del frontend
        subprocess.run(["cp", "output/current_signals.json", "frontend/public/"])
        subprocess.run(["cp", "output/performance_report.html", "frontend/public/"])
        
        return {"status": "success", "message": "Strategia rigenerata con successo e dati aggiornati!"}
        
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    import uvicorn
    # Avvia il server sulla porta 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
