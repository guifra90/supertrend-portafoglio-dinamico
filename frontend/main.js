const $ = (id) => document.getElementById(id);

const usd = (v, digits = 0) =>
  new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'USD', currencyDisplay: 'narrowSymbol', useGrouping: 'always', minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v);
const num = (v, digits = 1) =>
  new Intl.NumberFormat('it-IT', { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v);
const pct = (v) => (v == null ? '—' : `${num(v)}%`);
const signed = (v) => `${v > 0.0049 ? '+' : ''}${num(v, 2)}%`;
const tone = (v) => (v > 0.0049 ? 'up' : v < -0.0049 ? 'down' : '');
const parseDate = (iso) => new Date(`${iso}T12:00:00`);
const date = (iso) => parseDate(iso).toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' });

// I testi passano sempre da textContent: nessun dato viene interpretato come HTML
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function row(title, subtitle, value, detail, valueClass) {
  const item = el('li');
  const left = el('div');
  left.append(el('strong', title), el('span', subtitle, 'muted'));
  const right = el('div', null, 'right');
  right.append(el('strong', value, valueClass), el('span', detail, 'muted'));
  item.append(left, right);
  return item;
}

function fill(list, items, emptyText) {
  $(list).replaceChildren(...(items.length ? items : [el('li', emptyText, 'empty')]));
}

function summaryText(d) {
  const buys = d.orders.filter((o) => o.side === 'BUY').length;
  const sells = d.orders.length - buys;
  const parts = [];
  if (sells) parts.push(sells === 1 ? '1 vendita' : `${sells} vendite`);
  if (buys) parts.push(buys === 1 ? '1 acquisto' : `${buys} acquisti`);
  const plan = parts.length
    ? `Alla prossima apertura: ${parts.join(' e ')}.`
    : 'Nessuna operazione in programma: il portafoglio resta invariato.';
  const state = d.positions.length
    ? `${d.positions.length} titoli in portafoglio, ${pct(d.invested_pct)} del capitale investito.`
    : 'Il capitale è per ora tutto in liquidità.';
  return `${state} ${plan}`;
}

function drawChart(history) {
  if (history.length < 2) return;
  $('chart-section').hidden = false;
  const values = history.flatMap((h) => [h.equity, h.benchmark]);
  const min = Math.min(...values);
  const range = Math.max(...values) - min || 1;
  const line = (key, className) => {
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
    path.setAttribute('points', history
      .map((h, i) => `${(i / (history.length - 1)) * 720},${210 - ((h[key] - min) / range) * 200}`)
      .join(' '));
    path.setAttribute('class', className);
    return path;
  };
  $('chart').replaceChildren(line('benchmark', 'bench'), line('equity', 'portfolio'));
}

function render(d) {
  const late = (Date.now() - parseDate(d.next_update)) / 86400000 > 2;
  $('status').textContent = late
    ? `Aggiornamento in ritardo · ultimi dati al ${date(d.data_through)}`
    : `Aggiornato in automatico ogni sabato · dati al ${date(d.data_through)} · prossimo controllo ${date(d.next_update)}`;
  $('status').classList.toggle('warning', late);

  $('equity').textContent = usd(d.equity);
  const started = d.history.length > 1;
  const perf = $('performance');
  if (started) {
    perf.replaceChildren(
      el('span', signed(d.metrics.total_return), tone(d.metrics.total_return)),
      el('span', ` dal ${date(d.start_date)} · S&P 500 ${signed(d.benchmark_metrics.total_return)}`, 'muted'),
    );
  } else {
    perf.replaceChildren(el('span', `Capitale iniziale ${usd(d.initial_capital)} · avvio il ${date(d.start_date)}`, 'muted'));
  }
  $('summary').textContent = summaryText(d);
  drawChart(d.history);

  const closed = d.closed_trades;
  const stats = [
    ['Liquidità', usd(d.cash)],
    ['Posizioni', `${d.positions.length} / ${d.max_positions}`],
    ['Perdita massima', started ? pct(d.metrics.max_drawdown) : '—'],
    ['Operazioni chiuse', String(closed.num_trades)],
    ['Chiuse in utile', closed.num_trades ? pct(closed.win_rate) : '—'],
    ['Profit Factor', closed.num_trades ? (closed.profit_factor == null ? '∞' : num(closed.profit_factor, 2)) : '—'],
    ['Rendimento annuo', pct(d.metrics.cagr)],
    ['Volatilità', pct(d.metrics.volatility)],
    ['Sharpe', d.metrics.sharpe == null ? '—' : num(d.metrics.sharpe, 2)],
  ];
  $('stats').replaceChildren(...stats.map(([k, v]) => {
    const box = el('div');
    box.append(el('dt', k), el('dd', v));
    return box;
  }));
  $('stats-note').textContent = d.metrics.cagr == null
    ? 'Rendimento annuo, volatilità e Sharpe compariranno dopo il primo anno di attività.'
    : '';

  fill('orders', d.orders.map((o) => row(
    o.ticker, o.name,
    o.side === 'BUY' ? 'Acquisto' : 'Vendita',
    o.side === 'BUY' ? `${num(d.rules.allocation_pct, 0)}% del capitale` : 'tutta la posizione',
    o.side === 'BUY' ? 'up' : 'down',
  )), 'Nessuna operazione in programma.');

  fill('positions', d.positions.map((p) => row(
    p.ticker,
    `${p.name} · peso ${pct(p.weight)}${p.exit_level ? ` · soglia di uscita ${usd(p.exit_level, 2)}` : ''}`,
    signed(p.return_pct),
    `${usd(p.value)} · ${usd(p.price, 2)}`,
    tone(p.return_pct),
  )), 'Nessun titolo in portafoglio.');

  $('trades-section').hidden = !d.trades.length;
  fill('trades', d.trades.map((t) => row(
    `${t.side === 'BUY' ? 'Acquisto' : 'Vendita'} ${t.ticker}`,
    `${date(t.date)} · ${usd(t.price, 2)}`,
    t.side === 'SELL' ? signed(t.return_pct) : usd(t.shares * t.price),
    t.side === 'SELL' ? usd(t.pnl) : '',
    t.side === 'SELL' ? tone(t.return_pct) : '',
  )), '');

  const r = d.rules;
  $('rules').replaceChildren(...[
    `Universo: i titoli dell'S&P 500.`,
    `Selezione: Profit Factor di almeno ${num(r.min_profit_factor, 0)} e almeno ${r.min_trades} operazioni concluse negli ultimi 10 anni.`,
    `Segnale: Supertrend settimanale (${r.period}, ${num(r.multiplier, 0)}). Si compra quando diventa verde e si vende quando diventa rosso, all'apertura della settimana successiva.`,
    `Gestione: al massimo ${d.max_positions} titoli, ${num(r.allocation_pct, 0)}% del capitale per ogni acquisto. Se i segnali sono troppi, ha la precedenza il Profit Factor più alto.`,
    `Costi stimati: ${num(r.cost_pct)}% per operazione. Dividendi incassati in liquidità. Tasse e cambio non considerati.`,
  ].map((t) => el('li', t)));

  const s = d.simulation;
  $('simulation-period').textContent = `Dal ${date(s.start)} al ${date(s.end)}.`;
  $('simulation').replaceChildren(...[
    ['Rendimento annuo', 'cagr', pct],
    ['Rendimento totale', 'total_return', pct],
    ['Volatilità', 'volatility', pct],
    ['Perdita massima', 'max_drawdown', pct],
    ['Sharpe', 'sharpe', (v) => num(v, 2)],
  ].map(([label, key, format]) => {
    const tr = el('tr');
    tr.append(el('th', label), el('td', format(s.strategy[key])), el('td', format(s.benchmark[key])));
    return tr;
  }));

  $('content').hidden = false;
}

async function load() {
  try {
    const response = await fetch(`${import.meta.env.BASE_URL}portfolio.json`, { cache: 'no-store' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    render(await response.json());
  } catch (error) {
    console.error(error);
    $('status').textContent = 'Dati momentaneamente non disponibili. Riprova più tardi.';
    $('status').classList.add('warning');
  }
}

load();
