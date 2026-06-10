const statusEl = document.getElementById("status");
const resultsEl = document.getElementById("results");
const watchCountEl = document.getElementById("watch-count");
const refreshBtn = document.getElementById("refresh-inventory");

const setStatus = (text) => {
  statusEl.textContent = text;
};

const formatDate = (value) => {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
};

const renderRows = (items) => {
  watchCountEl.textContent = `${items.length} record${items.length === 1 ? "" : "s"}`;

  if (!items || items.length === 0) {
    resultsEl.innerHTML = '<div class="table__empty">No watches found yet.</div>';
    return;
  }

  resultsEl.innerHTML = items
    .map(
      (item) => `
        <div class="table__row">
          <div>
            <strong>${item.brand}</strong>
            <span>Brand</span>
          </div>
          <div>
            <strong>${item.model}</strong>
            <span>Model</span>
          </div>
          <div>
            <strong>${item.reference_number || "-"}</strong>
            <span>Reference</span>
          </div>
          <div>
            <strong>${item.source_title || "-"}</strong>
            <span>Source</span>
          </div>
          <div>
            <strong>${formatDate(item.created_at)}</strong>
            <span>Created</span>
          </div>
        </div>
      `
    )
    .join("");
};

const loadWatches = async () => {
  try {
    const response = await fetch("/watches");
    const data = await response.json();
    renderRows(data.items || []);
    setStatus("Loaded");
  } catch (error) {
    setStatus("Failed to load watches");
  }
};

refreshBtn.addEventListener("click", () => {
  setStatus("Refreshing...");
  loadWatches().finally(() => setStatus("Loaded"));
});

loadWatches().catch(() => setStatus("Failed to load watches"));
