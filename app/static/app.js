const statusEl = document.getElementById("status");
const resultsEl = document.getElementById("results");
const scheduledResultsEl = document.getElementById("scheduled-results");
const watchCountEl = document.getElementById("watch-count");
const scheduledRunMetaEl = document.getElementById("scheduled-run-meta");
const scheduledRunQueryEl = document.getElementById("scheduled-run-query");
const scheduledRunUpsertedEl = document.getElementById("scheduled-run-upserted");
const scheduledRunCreatedEl = document.getElementById("scheduled-run-created");
const formEl = document.getElementById("extract-form");
const runBtn = document.getElementById("run-extract");
const refreshBtn = document.getElementById("refresh-list");
const scheduleFormEl = document.getElementById("schedule-form");
const scheduleExpressionEl = document.getElementById("schedule-expression");
const scheduleStatusEl = document.getElementById("schedule-status");
const scheduleMinuteEl = document.getElementById("schedule-minute");
const scheduleHourEl = document.getElementById("schedule-hour");
const scheduleDayOfMonthEl = document.getElementById("schedule-day-of-month");
const scheduleMonthOfYearEl = document.getElementById("schedule-month-of-year");
const scheduleDayOfWeekEl = document.getElementById("schedule-day-of-week");

const setStatus = (text) => {
  statusEl.textContent = text;
};

const setScheduleStatus = (text) => {
  scheduleStatusEl.textContent = text;
};

const formatDate = (value) => {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
};

const applySchedule = (schedule) => {
  scheduleMinuteEl.value = schedule.minute || "*";
  scheduleHourEl.value = schedule.hour || "*";
  scheduleDayOfMonthEl.value = schedule.day_of_month || "*";
  scheduleMonthOfYearEl.value = schedule.month_of_year || "*";
  scheduleDayOfWeekEl.value = schedule.day_of_week || "*";
  scheduleExpressionEl.textContent = schedule.expression || "Unknown schedule";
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

const renderScheduledRows = (items) => {

  if (!items || items.length === 0) {
    scheduledResultsEl.innerHTML = '<div class="table__empty">No scheduled data found yet.</div>';
    return;
  }

  const formatDate = (value) => {
    if (!value) return "-";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
  };

  scheduledResultsEl.innerHTML = items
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
  } catch (error) {
    setStatus("Failed to load watches");
  }
};

const loadScheduledData = async () => {
  try {
    const response = await fetch("/schedule/latest");
    const data = await response.json();
    const run = data.run;

    if (!run) {
      scheduledRunMetaEl.textContent = "No runs yet";
      scheduledRunQueryEl.textContent = "-";
      scheduledRunUpsertedEl.textContent = "0";
      scheduledRunCreatedEl.textContent = "-";
      scheduledResultsEl.innerHTML = '<div class="table__empty">No scheduled runs found yet.</div>';
      return;
    }

    scheduledRunMetaEl.textContent = `Run #${run.id}`;
    scheduledRunQueryEl.textContent = run.query || "-";
    scheduledRunUpsertedEl.textContent = String(run.upserted ?? 0);
    scheduledRunCreatedEl.textContent = formatDate(run.created_at);
    renderScheduledRows(run.items || []);
  } catch (error) {
    scheduledResultsEl.innerHTML = '<div class="table__empty">Failed to load scheduled data.</div>';
  }
};

const loadSchedule = async () => {
  try {
    const response = await fetch("/schedule");
    const data = await response.json();
    applySchedule(data.schedule || {});
    setScheduleStatus("Schedule loaded");
  } catch (error) {
    setScheduleStatus("Failed to load schedule");
  }
};

const saveSchedule = async () => {
  setScheduleStatus("Saving schedule...");
  try {
    const response = await fetch("/schedule", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        minute: scheduleMinuteEl.value.trim(),
        hour: scheduleHourEl.value.trim(),
        day_of_month: scheduleDayOfMonthEl.value.trim(),
        month_of_year: scheduleMonthOfYearEl.value.trim(),
        day_of_week: scheduleDayOfWeekEl.value.trim(),
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      setScheduleStatus(data.error || "Failed to save schedule");
      return;
    }

    applySchedule(data.schedule || {});
    setScheduleStatus("Schedule saved");
  } catch (error) {
    setScheduleStatus("Network error while saving schedule");
  }
};

const extractWatches = async (query, maxResults) => {
  setStatus("Extracting...");
  try {
    const response = await fetch("/extract", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, max_results: maxResults }),
    });

    if (!response.ok) {
      let message = "Extraction failed";
      try {
        const error = await response.json();
        message = error.error || message;
      } catch (err) {
        const text = await response.text();
        if (text) {
          message = text;
        }
      }
      setStatus(message);
      return;
    }

    const data = await response.json();
    setStatus(`Upserted ${data.upserted}`);
    renderRows(data.items || []);
  } catch (error) {
    setStatus("Network error during extraction");
  }
};

formEl.addEventListener("submit", (event) => {
  event.preventDefault();
  const query = document.getElementById("query").value.trim();
  const maxResults = Number.parseInt(document.getElementById("max-results").value, 10) || 3;
  extractWatches(query, maxResults);
});

runBtn.addEventListener("click", () => {
  const query = document.getElementById("query").value.trim();
  const maxResults = Number.parseInt(document.getElementById("max-results").value, 10) || 3;
  extractWatches(query, maxResults);
});

refreshBtn.addEventListener("click", () => {
  setStatus("Refreshing...");
  loadWatches().finally(() => setStatus("Idle"));
});

scheduleFormEl.addEventListener("submit", (event) => {
  event.preventDefault();
  saveSchedule();
});

loadWatches().catch(() => setStatus("Idle"));
loadSchedule().catch(() => setScheduleStatus("Failed to load schedule"));
loadScheduledData().catch(() => undefined);
