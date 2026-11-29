#!/bin/bash
# Avvia la dashboard in locale. Per aggiornare i dati: venv/bin/python main.py
cd "$(dirname "$0")/frontend" && exec npm run dev
