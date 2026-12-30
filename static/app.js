const money = (value) => value == null ? "--" : new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", minimumFractionDigits: 2 }).format(value);
const number = (value, digits = 2) => value == null ? "--" : Number(value).toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const percent = (value) => value == null ? "--" : `${Number(value).toFixed(2)}%`;

let allocationChart;
let researchChart;
let currentHoldings = [];

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

function setMessage(message, isError = false) {
  const element = document.querySelector("#position-message");
  if (!element) return;
  element.textContent = message;
  element.style.color = isError ? "#e66a73" : "#56b870";
}

function gainClass(value) {
  if (value == null) return "";
  return Number(value) >= 0 ? "positive" : "negative";
}

function navigate(page) {
  document.querySelectorAll(".nav-item").forEach((item) => item.classList.toggle("active", item.dataset.page === page));
  document.querySelectorAll(".page").forEach((section) => section.classList.toggle("active", section.id === `page-${page}`));

  const titles = {
    overview: ["ACCOUNT", "Portfolio overview"],
    positions: ["POSITIONS", "Holdings and transactions"],
    transactions: ["LEDGER", "Transaction activity"],
    research: ["MARKET", "Stock research"],
    watchlist: ["MONITOR", "Watchlist"],
    settings: ["CONFIGURATION", "Methodology and settings"],
  };
  document.querySelector("#page-kicker").textContent = titles[page][0];
  document.querySelector("#page-title").textContent = titles[page][1];

  if (page === "overview") loadOverview();
  if (page === "positions") loadPositionsPage();
  if (page === "transactions") loadTransactions();
  if (page === "watchlist") loadWatchlist();
}

async function loadOverview() {
  try {
    const data = await api("/api/overview");
    document.querySelector("#summary-total").textContent = money(data.total_value);
    document.querySelector("#summary-cash").textContent = money(data.cash);
    document.querySelector("#summary-market").textContent = money(data.market_value);
    document.querySelector("#summary-day").textContent = money(data.day_change);
    document.querySelector("#summary-day").className = gainClass(data.day_change);
    document.querySelector("#summary-cost").textContent = money(data.cost_basis);
    document.querySelector("#summary-gain").textContent = money(data.gain_loss);
    document.querySelector("#summary-gain").className = gainClass(data.gain_loss);
    document.querySelector("#summary-realized").textContent = money(data.realized_gain);
    document.querySelector("#summary-realized").className = gainClass(data.realized_gain);
    document.querySelector("#summary-positions").textContent = data.positions_count;
    document.querySelector("#summary-unpriced").textContent = data.unpriced_count;
    document.querySelector("#summary-return").textContent = percent(data.return_pct);
    document.querySelector("#summary-return").className = gainClass(data.return_pct);

    const benchmark = data.benchmark || {};
    document.querySelector("#benchmark-return").textContent = benchmark.return_pct == null ? "Not available" : percent(benchmark.return_pct);
    document.querySelector("#benchmark-volatility").textContent = benchmark.volatility == null ? "Not enough data" : percent(benchmark.volatility);
    document.querySelector("#benchmark-drawdown").textContent = benchmark.drawdown == null ? "Not enough data" : percent(benchmark.drawdown);
    document.querySelector("#benchmark-risk").textContent = `${benchmark.sharpe == null ? "--" : Number(benchmark.sharpe).toFixed(2)} / ${benchmark.beta == null ? "--" : Number(benchmark.beta).toFixed(2)} / ${benchmark.correlation == null ? "--" : Number(benchmark.correlation).toFixed(2)}`;
    document.querySelector("#overview-data-source").textContent = `Data source: ${data.data_source}`;
    document.querySelector("#overview-data-asof").textContent = `As of ${data.data_as_of}`;

    const body = document.querySelector("#overview-positions");
    body.innerHTML = data.positions.map((row) => `
      <tr>
        <td><strong>${escapeHtml(row.ticker)}</strong><br><span class="muted">${escapeHtml(row.asset_type)}</span></td>
        <td>${number(row.shares, 4)}</td>
        <td>${money(row.last_price)}</td>
        <td class="${gainClass(row.day_change)}">${row.day_change == null ? "--" : `${row.day_change >= 0 ? "+" : ""}${number(row.day_change)}<br>${percent(row.day_change_pct)}`}</td>
        <td>${money(row.market_value)}</td>
        <td>${money(row.average_cost)}</td>
        <td>${money(row.cost_basis)}</td>
        <td class="${gainClass(row.gain_loss)}">${money(row.gain_loss)}</td>
        <td class="${gainClass(row.return_pct)}">${percent(row.return_pct)}</td>
        <td>${percent(row.weight)}</td>
      </tr>
    `).join("");

    const largest = document.querySelector("#largest-list");
    largest.innerHTML = data.largest.map((row) => `
      <div class="largest-row"><div><strong>${escapeHtml(row.ticker)}</strong><br><span>${escapeHtml(row.asset_type)}</span></div><div><strong>${percent(row.weight)}</strong><br><span>${money(row.market_value)}</span></div></div>
    `).join("") || '<div class="largest-row"><span>No valued positions</span></div>';

    renderAllocation(data.allocation);
  } catch (error) {
    setMessage(error.message, true);
  }
}

function renderAllocation(allocation) {
  const canvas = document.querySelector("#allocation-chart");
  if (!canvas) return;
  if (allocationChart) allocationChart.destroy();
  allocationChart = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels: allocation.map((item) => item.name),
      datasets: [{ data: allocation.map((item) => item.value), backgroundColor: ["#48a9f8", "#56b870", "#d4a72c", "#e66a73", "#9b7ede", "#7f8c98"], borderColor: "#111922", borderWidth: 2 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: { legend: { position: "right", labels: { color: "#b8c4cf", usePointStyle: true, boxWidth: 7 } } },
    },
  });
}

async function loadPositionsPage() {
  try {
    const holdings = await api("/api/holdings");
    currentHoldings = holdings.holdings;
    renderHoldingsEditor();
    const overview = await api("/api/overview");
    document.querySelector("#cash-balance-label").textContent = money(overview.cash);
    document.querySelector("#cash-input").value = overview.cash;
  } catch (error) {
    setMessage(error.message, true);
  }
}

function renderHoldingsEditor() {
  const body = document.querySelector("#holdings-editor");
  body.innerHTML = currentHoldings.length ? currentHoldings.map((row, index) => `
    <tr data-row="${index}">
      <td><input data-field="Ticker" value="${escapeAttribute(row.Ticker || "")}"></td>
      <td><input data-field="Shares" type="number" min="0.0001" step="1" value="${row.Shares ?? 0}"></td>
      <td><input data-field="Average cost per share ($)" type="number" min="0" step="0.01" value="${row["Average cost per share ($)"] ?? 0}"></td>
      <td><input data-field="Current price ($)" type="number" min="0" step="0.01" value="${row["Current price ($)"] ?? ""}"></td>
      <td><select data-field="Asset type">${["Stock","ETF","Fund","Cash","Crypto","Other"].map((type) => `<option${row["Asset type"] === type ? " selected" : ""}>${type}</option>`).join("")}</select></td>
      <td><input data-field="Sector" value="${escapeAttribute(row.Sector || "")}"></td>
      <td><input data-field="Notes" value="${escapeAttribute(row.Notes || "")}"></td>
      <td><input data-field="Price source" value="${escapeAttribute(row["Price source"] || "")}" readonly></td>
      <td><input data-field="Price as of" value="${escapeAttribute(row["Price as of"] || "")}" readonly></td>
    </tr>
  `).join("") : `<tr><td colspan="9">No holdings. Use the quick form above or add a blank row.</td></tr>`;
}

function readEditorRows() {
  return [...document.querySelectorAll("#holdings-editor tr[data-row]")].map((row) => {
    const result = {};
    row.querySelectorAll("[data-field]").forEach((input) => result[input.dataset.field] = input.value);
    result.Shares = Number(result.Shares);
    result["Average cost per share ($)"] = Number(result["Average cost per share ($)"] || 0);
    result["Current price ($)"] = result["Current price ($)"] === "" ? null : Number(result["Current price ($)"]);
    return result;
  });
}

async function saveHoldings() {
  try {
    const result = await api("/api/holdings/save", { method: "POST", body: JSON.stringify({ holdings: readEditorRows() }) });
    setMessage(`Saved ${result.saved} holding(s) locally.`);
    await loadPositionsPage();
  } catch (error) {
    setMessage(error.message, true);
  }
}

async function loadTransactions() {
  const data = await api("/api/transactions");
  const body = document.querySelector("#transaction-list");
  body.innerHTML = data.transactions.length ? data.transactions.map((row) => `
    <tr><td>${row.trade_date}</td><td><strong>${escapeHtml(row.ticker)}</strong></td><td>${escapeHtml(row.transaction_type)}</td><td>${number(row.quantity, 4)}</td><td>${money(row.price)}</td><td>${money(row.fee)}</td><td><button class="delete-button" data-delete-transaction="${row.id}">Remove</button></td></tr>
  `).join("") : `<tr><td colspan="7">No transactions recorded.</td></tr>`;
}

async function loadWatchlist() {
  const data = await api("/api/watchlist");
  const body = document.querySelector("#watchlist-list");
  body.innerHTML = data.watchlist.length ? data.watchlist.map((row) => `
    <tr><td><strong>${escapeHtml(row.ticker)}</strong></td><td>${money(row.price)}</td><td class="${gainClass(row.day_change)}">${row.day_change == null ? "--" : `${row.day_change >= 0 ? "+" : ""}${number(row.day_change)} (${percent(row.day_change_pct)})`}</td><td>${escapeHtml(row.notes || "")}</td><td><button class="delete-button" data-remove-watch="${escapeAttribute(row.ticker)}">Remove</button></td></tr>
  `).join("") : `<tr><td colspan="5">Your watchlist is empty.</td></tr>`;
}

async function loadResearch(ticker = "MSFT") {
  try {
    const data = await api(`/api/research/${encodeURIComponent(ticker.toUpperCase())}`);
    document.querySelector("#research-company").textContent = data.quote.company || ticker;
    document.querySelector("#research-exchange").textContent = data.quote.exchange || "Not available";
    document.querySelector("#research-price").textContent = money(data.latest.price);
    document.querySelector("#research-date").textContent = data.latest.as_of || "Not available";

    if (researchChart) researchChart.destroy();
    const canvas = document.querySelector("#research-chart");
    if (data.history.length) {
      researchChart = new Chart(canvas, {
        type: "line",
        data: {
          labels: data.history.map((row) => row.date),
          datasets: [
            { label: ticker, data: data.history.map((row) => row.close), borderColor: "#48a9f8", backgroundColor: "rgba(72,169,248,.08)", fill: true, pointRadius: 0, tension: 0.15 },
            { label: "SMA 20", data: data.history.map((row) => row.sma20), borderColor: "#d4a72c", pointRadius: 0, tension: 0.15 },
            { label: "SMA 50", data: data.history.map((row) => row.sma50), borderColor: "#9b7ede", pointRadius: 0, tension: 0.15 },
            { label: "EMA 20", data: data.history.map((row) => row.ema20), borderColor: "#56b870", pointRadius: 0, borderDash: [5, 4], tension: 0.15 },
            { label: "Swing high", type: "scatter", data: (data.pivots?.highs || []).map((pivot) => ({ x: pivot.Date, y: pivot.Price })), borderColor: "#56b870", backgroundColor: "#56b870", showLine: false, pointStyle: "triangle", pointRadius: 7 },
            { label: "Swing low", type: "scatter", data: (data.pivots?.lows || []).map((pivot) => ({ x: pivot.Date, y: pivot.Price })), borderColor: "#e66a73", backgroundColor: "#e66a73", showLine: false, pointStyle: "triangle", pointRadius: 7 },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false, interaction: { mode: "index", intersect: false }, plugins: { legend: { labels: { color: "#b8c4cf" } } }, scales: { x: { ticks: { color: "#7f8c98", maxTicksLimit: 10 }, grid: { color: "#202d38" } }, y: { ticks: { color: "#7f8c98" }, grid: { color: "#202d38" } } } },
      });
    } else {
      canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
    }

    const news = document.querySelector("#research-news");
    news.innerHTML = data.news.length ? data.news.map((item) => `<article class="news-item"><a href="${escapeAttribute(item.url || "#")}" target="_blank" rel="noopener">${escapeHtml(item.title)}</a><span>${escapeHtml(item.provider)} · ${escapeHtml(item.date || "Date unavailable")}</span></article>`).join("") : `<div class="news-item"><span>${escapeHtml(data.news_error || "No recent headlines returned")}</span></div>`;
  } catch (error) {
    document.querySelector("#research-news").textContent = error.message;
  }
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>'"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" }[char]));
}
function escapeAttribute(value) { return escapeHtml(value); }

function downloadCsv(filename, rows) {
  if (!rows.length) return;
  const csv = [Object.keys(rows[0]), ...rows.map((row) => Object.keys(row).map((key) => `"${String(row[key] ?? "").replace(/"/g, '""')}"`))].map((row) => row.join(",")).join("\n");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

document.querySelectorAll(".nav-item").forEach((item) => item.addEventListener("click", () => navigate(item.dataset.page)));

document.querySelector("#refresh-button").addEventListener("click", async () => {
  await api("/api/holdings/refresh", { method: "POST", body: "{}" });
  loadOverview();
});

document.querySelector("#quick-add-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    const result = await api("/api/holdings/quick-add", { method: "POST", body: JSON.stringify({ ticker: form.get("ticker"), shares: form.get("shares"), bought_at: form.get("bought_at"), asset_type: form.get("asset_type"), sector: form.get("sector"), notes: form.get("notes") }) });
    setMessage(`${result.ticker} added. ${result.price == null ? "Price unavailable." : `Latest close ${money(result.price)}.`}`);
    event.currentTarget.reset();
    await loadPositionsPage();
  } catch (error) {
    setMessage(error.message, true);
  }
});

document.querySelector("#save-holdings").addEventListener("click", saveHoldings);
document.querySelector("#refresh-prices").addEventListener("click", async () => {
  try {
    const result = await api("/api/holdings/refresh", { method: "POST", body: "{}" });
    setMessage(`Refreshed ${result.refreshed} provider position(s).`);
    await loadPositionsPage();
  } catch (error) {
    setMessage(error.message, true);
  }
});

document.querySelector("#add-editor-row").addEventListener("click", () => {
  currentHoldings.push({ Ticker: "", Shares: 0, "Average cost per share ($)": 0, "Manual/current price ($)": null, "Asset type": "Stock", Sector: "", Notes: "", "Price source": "Not fetched", "Price as of": "" });
  renderHoldingsEditor();
});

document.querySelector("#save-cash").addEventListener("click", async () => {
  try {
    await api("/api/cash", { method: "POST", body: JSON.stringify({ balance: document.querySelector("#cash-input").value }) });
    setMessage("Cash balance saved locally.");
  } catch (error) {
    setMessage(error.message, true);
  }
});

document.querySelector("#transaction-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    await api("/api/transactions", { method: "POST", body: JSON.stringify({ trade_date: form.get("trade_date"), ticker: form.get("ticker"), transaction_type: form.get("transaction_type"), quantity: form.get("quantity"), price: form.get("price"), fee: form.get("fee") }) });
    event.currentTarget.reset();
    await loadTransactions();
  } catch (error) {
    alert(error.message);
  }
});

document.querySelector("#transaction-list").addEventListener("click", async (event) => {
  const button = event.target.closest("[data-delete-transaction]");
  if (!button) return;
  await api(`/api/transactions/${button.dataset.deleteTransaction}`, { method: "DELETE", body: "{}" });
  await loadTransactions();
});

document.querySelector("#watchlist-form").addEventListener("submit", async (event) => {
  event.preventEvent?.();
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    await api("/api/watchlist", { method: "POST", body: JSON.stringify({ ticker: form.get("ticker"), notes: form.get("notes") }) });
    event.currentTarget.reset();
    await loadWatchlist();
  } catch (error) { alert(error.message); }
});

document.querySelector("#watchlist-list").addEventListener("click", async (event) => {
  const button = event.target.closest("[data-remove-watch]");
  if (!button) return;
  await api(`/api/watchlist/${encodeURIComponent(button.dataset.removeWatch)}`, { method: "DELETE", body: "{}" });
  await loadWatchlist();
});

document.querySelector("#research-form").addEventListener("submit", (event) => {
  event.preventDefault();
  loadResearch(new FormData(event.currentTarget).get("ticker"));
});

document.querySelector("#export-overview").addEventListener("click", async () => {
  const data = await api("/api/overview");
  downloadCsv("portfolio_positions.csv", data.positions);
});

document.querySelector("#page-transactions input[name='trade_date']").value = new Date().toISOString().slice(0, 10);
loadOverview();
loadResearch("MSFT");
