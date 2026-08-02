#!/bin/bash

# Abilita la terminazione di entrambi i processi quando si chiude lo script (Ctrl+C)
trap 'kill %1; kill %2' SIGINT

echo "🚀 Avvio dell'infrastruttura Supertrend..."

# 1. Avvio del backend (FastAPI) in background
echo "-> Avvio API (Backend Python) sulla porta 8000..."
source venv/bin/activate
uvicorn api:app --host 0.0.0.0 --port 8000 &

# 2. Avvio del frontend (Vite) in background
echo "-> Avvio Dashboard (Frontend Vite)..."
cd frontend
npm run dev &

echo ""
echo "✅ Infrastruttura pronta!"
echo "👉 Frontend disponibile su: http://localhost:5173"
echo "👉 Premi Ctrl+C per fermare tutto."

# Attende che i processi in background finiscano (o che l'utente prema Ctrl+C)
wait
