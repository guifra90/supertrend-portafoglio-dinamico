export default async function handler(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }
  
  const token = process.env.GITHUB_TOKEN;
  if (!token) {
    return res.status(500).json({ status: 'error', message: 'GITHUB_TOKEN non configurato nelle variabili d\'ambiente di Vercel.' });
  }

  try {
    // Chiamata sicura alle API di GitHub per avviare il Workflow
    const response = await fetch('https://api.github.com/repos/guifra90/supertrend-portafoglio-dinamico/actions/workflows/strategy.yml/dispatches', {
      method: 'POST',
      headers: {
        'Accept': 'application/vnd.github.v3+json',
        'Authorization': `token ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        ref: 'main'
      })
    });

    if (!response.ok) {
      const errorText = await response.text();
      return res.status(response.status).json({ status: 'error', message: `Errore GitHub: ${errorText}` });
    }

    return res.status(200).json({ status: 'success', message: 'GitHub Action avviata con successo! I dati si aggiorneranno tra 1-2 minuti. Ricarica la pagina più tardi.' });
  } catch (error) {
    return res.status(500).json({ status: 'error', message: error.message });
  }
}
