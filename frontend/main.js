let allSignals = [];

async function loadData() {
  try {
    const res = await fetch('/current_signals.json');
    if (!res.ok) throw new Error("File not found");
    allSignals = await res.json();
    updateDashboard('all');
  } catch (err) {
    console.error("Error loading signals:", err);
    document.getElementById('signals-grid').innerHTML = `<p style="color:var(--sell-color); text-align:center; grid-column: 1/-1">Error loading data. Ensure the Python script has run and copied current_signals.json to frontend/public/.</p>`;
  }
}

function updateDashboard(filter) {
  const grid = document.getElementById('signals-grid');
  grid.innerHTML = '';

  let filtered = allSignals;
  if (filter !== 'all') {
    filtered = allSignals.filter(s => s.signal === filter);
  }

  // Sort by NEW BUY, LONG, NEW SELL, SHORT
  const order = { 'NEW BUY': 1, 'LONG': 2, 'WAIT': 3, 'NEW SELL': 4, 'SHORT': 5 };
  filtered.sort((a, b) => {
    if (a.signal !== b.signal) return (order[a.signal] || 9) - (order[b.signal] || 9);
    return a.ticker.localeCompare(b.ticker);
  });

  filtered.forEach((item, index) => {
    const card = document.createElement('div');
    // Sanitize class name (e.g. 'NEW BUY' -> 'new_buy')
    const className = item.signal.toLowerCase().replace(' ', '_');
    card.className = `signal-card ${className}`;
    card.style.animationDelay = `${index * 0.02}s`;
    
    // Format date to Italian format (DD/MM/YYYY)
    let displayDate = item.date;
    if (item.date && item.date.includes('-')) {
      const [year, month, day] = item.date.split('-');
      displayDate = `${day}/${month}/${year}`;
    }
    
    card.innerHTML = `
      <div class="card-header">
        <div class="ticker">${item.ticker}</div>
        <div class="badge">${item.signal}</div>
      </div>
      <div class="price-row">
        <span class="label">Price</span>
        <span class="value">$${item.price.toFixed(2)}</span>
      </div>
      <div class="price-row">
        <span class="label">Supertrend</span>
        <span class="value">$${item.supertrend.toFixed(2)}</span>
      </div>
      <div class="price-row" style="margin-top: 1rem; font-size: 0.75rem; color: var(--text-secondary)">
        <span>Ultimo aggiornamento: ${displayDate}</span>
      </div>
    `;
    grid.appendChild(card);
  });

  // Update Stats
  if (filter === 'all') {
    document.getElementById('total-count').textContent = allSignals.length;
    document.getElementById('new-buy-count').textContent = allSignals.filter(s => s.signal === 'NEW BUY').length;
    document.getElementById('new-sell-count').textContent = allSignals.filter(s => s.signal === 'NEW SELL').length;
    document.getElementById('long-count').textContent = allSignals.filter(s => s.signal === 'LONG').length;
    document.getElementById('short-count').textContent = allSignals.filter(s => s.signal === 'SHORT').length;
  }
}

document.querySelectorAll('.filter-btn').forEach(btn => {
  btn.addEventListener('click', (e) => {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    e.target.classList.add('active');
    updateDashboard(e.target.dataset.filter);
  });
});

// Regenerate API logic
const regenerateBtn = document.getElementById('regenerate-btn');
const loadingOverlay = document.getElementById('loading-overlay');
const signalsGrid = document.getElementById('signals-grid');
const loadingText = document.getElementById('loading-text');

regenerateBtn.addEventListener('click', async () => {
  loadingOverlay.classList.remove('hidden');
  signalsGrid.style.opacity = '0.3';
  regenerateBtn.disabled = true;
  
  // Determina se siamo in locale (usa FastAPI) o online (usa Vercel Serverless Function)
  const isLocal = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
  const endpoint = isLocal ? 'http://localhost:8000/api/regenerate' : '/api/regenerate';
  
  if (isLocal) {
    loadingText.textContent = "Scaricando e calcolando nuovi dati storici sul tuo Mac...";
  } else {
    loadingText.textContent = "Invio richiesta a GitHub per calcolare i dati...";
  }
  
  try {
    const res = await fetch(endpoint, {
      method: 'POST'
    });
    const result = await res.json();
    
    if (result.status === 'success') {
      if (isLocal) {
        loadingText.textContent = "Dati caricati! Aggiornamento dashboard...";
        await loadData();
      } else {
        // Se online, l'azione GitHub richiede 1-2 minuti. Diciamo all'utente di aspettare e chiudiamo il popup.
        alert(result.message);
      }
    } else {
      alert("Errore durante la rigenerazione:\n" + result.message);
    }
  } catch (err) {
    console.error(err);
    if (isLocal) {
      alert("Impossibile contattare il backend. Assicurati che il server Python sia in esecuzione (./start.sh).");
    } else {
      alert("Errore di rete. Riprova più tardi.");
    }
  } finally {
    loadingOverlay.classList.add('hidden');
    signalsGrid.style.opacity = '1';
    regenerateBtn.disabled = false;
  }
});

loadData();
