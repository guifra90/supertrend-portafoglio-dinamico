let allData = [];

async function loadData() {
  try {
    const response = await fetch('/current_signals.json');
    const data = await response.json();
    
    // Support sia al vecchio formato (array) che al nuovo formato (oggetto con metrics e signals)
    if (data.signals) {
      allData = data.signals;
      if (data.last_updated) {
        const lastUpdatedEl = document.getElementById('global-last-updated');
        if (lastUpdatedEl) {
          lastUpdatedEl.innerHTML = `<svg viewBox="0 0 24 24" width="14" height="14" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: text-bottom; margin-right: 4px;"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg> Ultimo aggiornamento strategia: ${data.last_updated}`;
        }
      }
    } else {
      allData = data;
    }
    
    updateDashboard('all');
  } catch (error) {
    console.error('Error loading signals:', error);
    document.getElementById('signals-grid').innerHTML = `<p style="color:var(--sell-color); text-align:center; grid-column: 1/-1">Error loading data. Ensure the Python script has run and copied current_signals.json to frontend/public/.</p>`;
  }
}

function updateDashboard(filter) {
  const grid = document.getElementById('signals-grid');
  grid.innerHTML = '';

  let filtered = allData;
  if (filter !== 'all') {
    filtered = allData.filter(s => s.signal === filter);
  }

  // Sort by NEW BUY, LONG, WAIT, NEW SELL, SHORT
  const order = { 'NEW BUY': 1, 'LONG': 2, 'WAIT': 3, 'NEW SELL': 4, 'SHORT': 5 };
  filtered.sort((a, b) => {
    if (a.signal !== b.signal) return (order[a.signal] || 9) - (order[b.signal] || 9);
    
    // Sort by Profit Factor descending
    const pfA = a.profit_factor || 0;
    const pfB = b.profit_factor || 0;
    if (pfB !== pfA) return pfB - pfA;
    
    // Sort by Average Profit descending
    const apA = a.avg_profit || 0;
    const apB = b.avg_profit || 0;
    if (apB !== apA) return apB - apA;
    
    // Fallback to alphabetical ticker
    return a.ticker.localeCompare(b.ticker);
  });

  filtered.forEach((item, index) => {
    const card = document.createElement('div');
    // Sanitize class name (e.g. 'NEW BUY' -> 'new_buy')
    const className = item.signal.toLowerCase().replace(' ', '_');
    card.className = `signal-card ${className}`;
    card.style.animationDelay = `${index * 0.02}s`;
    
    let statsHtml = '';
    const winRate = item.win_rate !== undefined ? item.win_rate.toFixed(0) : '--';
    const avgProfit = item.avg_profit !== undefined ? item.avg_profit.toFixed(1) : '--';
    const avgGiveback = item.avg_giveback !== undefined ? item.avg_giveback.toFixed(1) : '--';
    const profitFactor = item.profit_factor !== undefined ? 
      (item.profit_factor >= 999 ? '∞' : item.profit_factor.toFixed(2)) : '--';
    
    statsHtml = `
    <div class="stats-row" style="margin-top: 0.75rem; padding-top: 0.75rem; border-top: 1px solid rgba(255,255,255,0.1); font-size: 0.75rem; color: #a1a1aa; display: flex; flex-direction: column; gap: 0.35rem;">
      <div style="display: flex; justify-content: space-between; align-items: center;">
        <span title="Percentuale di trade andati in profitto">Win Rate Storico</span>
        <b style="color: #f8fafc; font-size: 0.8rem;">${winRate}%</b>
      </div>
      <div style="display: flex; justify-content: space-between; align-items: center;">
        <span title="Profitto percentuale medio per singolo trade">Profitto Medio</span>
        <b style="color: #34d399; font-size: 0.8rem;">${avgProfit > 0 ? '+' : ''}${avgProfit}%</b>
      </div>
      <div style="display: flex; justify-content: space-between; align-items: center;">
        <span title="Rapporto tra vincite e perdite lorde">Profit Factor</span>
        <b style="color: #60a5fa; font-size: 0.8rem;">${profitFactor}</b>
      </div>
      <div style="display: flex; justify-content: space-between; align-items: center;">
        <span title="Ritracciamento medio sopportato dai massimi prima di chiudere">Giveback Medio</span>
        <b style="color: #f87171; font-size: 0.8rem;">${avgGiveback}%</b>
      </div>
    </div>`;
    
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
      ${statsHtml}
    `;
    grid.appendChild(card);
  });

  // Update Stats
  if (filter === 'all') {
    document.getElementById('total-count').textContent = allData.length;
    document.getElementById('new-buy-count').textContent = allData.filter(s => s.signal === 'NEW BUY').length;
    document.getElementById('new-sell-count').textContent = allData.filter(s => s.signal === 'NEW SELL').length;
    document.getElementById('long-count').textContent = allData.filter(s => s.signal === 'LONG').length;
    document.getElementById('short-count').textContent = allData.filter(s => s.signal === 'SHORT').length;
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
  document.getElementById('loading-spinner').style.display = 'block';
  document.getElementById('progress-wrapper').classList.add('hidden');
  document.getElementById('loading-title').textContent = "Sincronizzazione in corso";
  
  signalsGrid.style.opacity = '0.3';
  regenerateBtn.disabled = true;
  
  const isLocal = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
  const endpoint = isLocal ? 'http://localhost:8000/api/regenerate' : '/api/regenerate';
  
  loadingText.textContent = isLocal 
    ? "Scaricando e calcolando nuovi dati storici sul tuo Mac..." 
    : "Invio richiesta a GitHub per calcolare i dati...";
  
  try {
    const res = await fetch(endpoint, { method: 'POST' });
    const result = await res.json();
    
    if (result.status === 'success') {
      if (isLocal) {
        loadingText.textContent = "Dati caricati! Aggiornamento dashboard...";
        await loadData();
        closeOverlay();
      } else {
        startCloudProgress();
      }
    } else {
      alert("Errore durante la rigenerazione:\n" + (result.message || result.error));
      closeOverlay();
    }
  } catch (err) {
    console.error(err);
    alert(isLocal ? "Impossibile contattare il backend (./start.sh)." : "Errore di rete. Riprova più tardi.");
    closeOverlay();
  }
});

function closeOverlay() {
  loadingOverlay.classList.add('hidden');
  signalsGrid.style.opacity = '1';
  regenerateBtn.disabled = false;
}

function startCloudProgress() {
  document.getElementById('loading-spinner').style.display = 'none';
  document.getElementById('loading-title').textContent = "Calcolo Cloud Avviato";
  loadingText.textContent = "I server stanno elaborando 500 titoli...";
  
  const progressWrapper = document.getElementById('progress-wrapper');
  const progressBar = document.getElementById('progress-bar');
  progressWrapper.classList.remove('hidden');
  progressBar.style.width = '0%';
  
  let progress = 0;
  const totalSeconds = 120; // 2 minutes estimation for GitHub Actions + Vercel deploy
  
  const interval = setInterval(() => {
    progress += 1;
    const percentage = Math.min((progress / totalSeconds) * 100, 99);
    progressBar.style.width = `${percentage}%`;
    
    if (progress === 30) loadingText.textContent = "Analisi Supertrend in corso...";
    if (progress === 60) loadingText.textContent = "Generazione segnali e backtest...";
    if (progress === 90) loadingText.textContent = "Salvando i dati e pubblicando...";
    
    if (progress >= totalSeconds) {
      clearInterval(interval);
      loadingText.textContent = "Completato! Ricaricando la dashboard...";
      progressBar.style.width = `100%`;
      setTimeout(() => {
         window.location.reload(true);
      }, 2000);
    }
  }, 1000);
}

loadData();
