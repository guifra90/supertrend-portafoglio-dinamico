"""Riepilogo settimanale via email, solo se ci sono operazioni programmate."""
import json
import os
import smtplib
from email.mime.text import MIMEText
from html import escape

DASHBOARD_URL = "https://guifra90.github.io/supertrend-portafoglio-dinamico"


def build_html(data):
    rows = "".join(
        f"<li><b>{'Acquisto' if o['side'] == 'BUY' else 'Vendita'}</b> "
        f"{escape(o['ticker'])} · {escape(o['name'])}</li>"
        for o in data["orders"]
    )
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


def send_email():
    sender = os.environ.get("EMAIL_SENDER")
    password = os.environ.get("EMAIL_PASSWORD")
    if not sender or not password:
        print("Credenziali email mancanti. Lo script termina qui.")
        return

    with open("frontend/public/portfolio.json") as f:
        data = json.load(f)
    if not data["orders"]:
        print("Nessuna operazione programmata. Nessuna email inviata.")
        return

    message = MIMEText(build_html(data), "html")
    message["Subject"] = f"Portafoglio Supertrend: {len(data['orders'])} operazioni programmate"
    message["From"] = message["To"] = sender
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.sendmail(sender, sender, message.as_string())
        print("Email inviata con successo!")
    except Exception as e:
        print(f"Errore durante l'invio dell'email: {e}")


if __name__ == "__main__":
    send_email()
