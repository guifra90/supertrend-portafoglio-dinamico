"""Riepilogo settimanale via email, solo se ci sono operazioni programmate.

Con --test invia comunque un messaggio di prova. Se l'invio non riesce lo script
termina con errore, così l'esecuzione su GitHub risulta fallita.
"""
import json
import os
import smtplib
import sys
from email.mime.text import MIMEText
from html import escape

DASHBOARD_URL = "https://supertrend-portafoglio-dinamico.vercel.app"


def build_html(data):
    rows = "".join(
        f"<li><b>{'Acquisto' if o['side'] == 'BUY' else 'Vendita'}</b> "
        f"{escape(o['ticker'])} · {escape(o['name'])}</li>"
        for o in data["orders"]
    ) or "<li>Nessuna operazione in programma.</li>"
    return f"""
    <html><body style="font-family: Arial, sans-serif; color: #222;">
      <h2>Portafoglio modello · dati al {data['data_through']}</h2>
      <p>Valore: <b>${data['equity']:,.2f}</b> ({data['metrics']['total_return']:+.2f}% dall'avvio,
         S&amp;P 500 {data['benchmark_metrics']['total_return']:+.2f}%)</p>
      <p>Operazioni programmate alla prossima apertura:</p>
      <ul>{rows}</ul>
      <p><a href="{DASHBOARD_URL}">Apri la dashboard</a></p>
    </body></html>
    """


def send_email(test=False):
    sender = os.environ.get("EMAIL_SENDER")
    password = os.environ.get("EMAIL_PASSWORD")
    if not sender or not password:
        raise SystemExit("Errore: secret EMAIL_SENDER o EMAIL_PASSWORD mancanti.")

    with open("frontend/public/portfolio.json") as f:
        data = json.load(f)
    if not data["orders"] and not test:
        print("Nessuna operazione programmata. Nessuna email inviata.")
        return

    message = MIMEText(build_html(data), "html")
    subject = f"Portafoglio Supertrend: {len(data['orders'])} operazioni programmate"
    message["Subject"] = f"[PROVA] {subject}" if test else subject
    message["From"] = message["To"] = sender
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
            server.login(sender, password)
            server.sendmail(sender, sender, message.as_string())
    except Exception as error:
        raise SystemExit(f"Errore durante l'invio dell'email: {error}")
    print("Email inviata con successo!")


if __name__ == "__main__":
    send_email(test="--test" in sys.argv[1:])
