import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

def send_email():
    sender_email = os.environ.get("EMAIL_SENDER")
    sender_password = os.environ.get("EMAIL_PASSWORD")
    
    # Se le credenziali non sono fornite, interrompi lo script
    if not sender_email or not sender_password:
        print("Credenziali email mancanti. Lo script termina qui.")
        return

    receiver_email = sender_email # Invia a se stesso

    # Carica i segnali
    try:
        with open('output/current_signals.json', 'r') as f:
            data = json.load(f)
            # Gestisce sia il nuovo formato (oggetto) che il vecchio formato (array)
            signals = data.get('signals', []) if isinstance(data, dict) else data
    except Exception as e:
        print(f"Errore nella lettura del JSON dei segnali: {e}")
        return

    # Filtra solo i nuovi segnali e ordinali per Profit Factor decrescente (e in caso di parità, per Profitto Medio)
    new_buys = sorted([s for s in signals if s.get('signal') == 'NEW BUY'], key=lambda x: (x.get('profit_factor', 0), x.get('avg_profit', 0)), reverse=True)
    new_sells = sorted([s for s in signals if s.get('signal') == 'NEW SELL'], key=lambda x: (x.get('profit_factor', 0), x.get('avg_profit', 0)), reverse=True)

    # Se non ci sono nuovi segnali, non c'è bisogno di mandare l'email per evitare spam
    if not new_buys and not new_sells:
        print("Nessun nuovo segnale BUY o SELL. Nessuna email inviata.")
        return

    # Costruisci il corpo HTML dell'email
    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333;">
        <h2>📈 Aggiornamento Supertrend - {datetime.now().strftime('%d/%m/%Y')}</h2>
        <p>Ciao, ecco i nuovi segnali generati dalla tua strategia algoritmica:</p>
    """

    if new_buys:
        html += """
        <h3 style="color: #10B981;">🟢 Nuovi Segnali BUY</h3>
        <table style="border-collapse: collapse; width: 100%; margin-bottom: 20px;">
          <tr style="background-color: #f2f2f2;">
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Ticker</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Prezzo Close</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Supertrend</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Win Rate</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Profitto Medio</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Profit Factor</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Giveback</th>
          </tr>
        """
        for s in new_buys:
            html += f"""
            <tr>
              <td style="border: 1px solid #ddd; padding: 8px;"><b>{s.get('ticker')}</b></td>
              <td style="border: 1px solid #ddd; padding: 8px;">${s.get('price', 0):.2f}</td>
              <td style="border: 1px solid #ddd; padding: 8px;">${s.get('supertrend', 0):.2f}</td>
              <td style="border: 1px solid #ddd; padding: 8px;">{s.get('win_rate', 0):.0f}%</td>
              <td style="border: 1px solid #ddd; padding: 8px; color: #10B981;">{'+' if s.get('avg_profit', 0) > 0 else ''}{s.get('avg_profit', 0):.1f}%</td>
              <td style="border: 1px solid #ddd; padding: 8px; color: #3B82F6;">{'&infin;' if s.get('profit_factor', 0) >= 999 else f"{s.get('profit_factor', 0):.2f}"}</td>
              <td style="border: 1px solid #ddd; padding: 8px; color: #EF4444;">{s.get('avg_giveback', 0):.1f}%</td>
            </tr>
            """
        html += "</table>"

    if new_sells:
        html += """
        <h3 style="color: #EF4444;">🔴 Nuovi Segnali SELL</h3>
        <table style="border-collapse: collapse; width: 100%; margin-bottom: 20px;">
          <tr style="background-color: #f2f2f2;">
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Ticker</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Prezzo Close</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Supertrend</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Win Rate</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Profitto Medio</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Profit Factor</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Giveback</th>
          </tr>
        """
        for s in new_sells:
            html += f"""
            <tr>
              <td style="border: 1px solid #ddd; padding: 8px;"><b>{s.get('ticker')}</b></td>
              <td style="border: 1px solid #ddd; padding: 8px;">${s.get('price', 0):.2f}</td>
              <td style="border: 1px solid #ddd; padding: 8px;">${s.get('supertrend', 0):.2f}</td>
              <td style="border: 1px solid #ddd; padding: 8px;">{s.get('win_rate', 0):.0f}%</td>
              <td style="border: 1px solid #ddd; padding: 8px; color: #10B981;">{'+' if s.get('avg_profit', 0) > 0 else ''}{s.get('avg_profit', 0):.1f}%</td>
              <td style="border: 1px solid #ddd; padding: 8px; color: #3B82F6;">{'&infin;' if s.get('profit_factor', 0) >= 999 else f"{s.get('profit_factor', 0):.2f}"}</td>
              <td style="border: 1px solid #ddd; padding: 8px; color: #EF4444;">{s.get('avg_giveback', 0):.1f}%</td>
            </tr>
            """
        html += "</table>"

    html += """
        <p>Puoi consultare tutti gli altri titoli e i grafici aggiornati sulla tua <a href="https://guifra90.github.io/supertrend-portafoglio-dinamico" style="color: #3B82F6;">Dashboard Online</a> (o il link di Vercel).</p>
        <br>
        <p style="font-size: 0.8em; color: #888;">Questa email è stata generata in automatico da GitHub Actions.</p>
      </body>
    </html>
    """

    message = MIMEMultipart("alternative")
    message["Subject"] = "📈 Nuovi Segnali Supertrend Generati!"
    message["From"] = sender_email
    message["To"] = receiver_email

    # Aggiungi l'HTML al corpo dell'email
    part = MIMEText(html, "html")
    message.attach(part)

    # Connettiti al server SMTP di Google e invia l'email
    try:
        # Usa porta 465 per SSL sicuro
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, receiver_email, message.as_string())
        print("Email inviata con successo!")
    except Exception as e:
        print(f"Errore durante l'invio dell'email: {e}")

if __name__ == "__main__":
    send_email()
