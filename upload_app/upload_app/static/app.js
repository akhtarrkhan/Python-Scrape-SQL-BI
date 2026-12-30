const el = (id) => document.getElementById(id);
let currentFile = null;
let rejected = [];

// Send the file to Python and return its answer, or throw the reason it failed.
async function send(url, file) {
  const options = {};
  if (file) {
    options.method = "POST";
    options.body = new FormData();
    options.body.append("file", file);
  }
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Can't reach the app. Is it still running in the terminal?");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(typeof body.detail === "string" ? body.detail : "Something went wrong. Check the terminal.");
  }
  return body;
}

function say(text, kind = "") {
  el("message").textContent = text;
  el("message").className = "message " + kind;
  el("message").hidden = !text;
}

// textContent, never innerHTML: a CSV cell could contain HTML or a script.
function addRow(tbody, cells) {
  const tr = document.createElement("tr");
  for (const [text, className] of cells) {
    const td = document.createElement("td");
    td.textContent = text;
    if (className) td.className = className;
    tr.append(td);
  }
  tbody.append(tr);
}

async function checkFile(file) {
  if (!file) return;
  currentFile = null;
  el("results").hidden = true;
  el("file-name").textContent = file.name;
  say("Checking…");
  try {
    const result = await send("/api/validate", file);
    currentFile = file;
    showResults(result);
    say("");
  } catch (error) {
    say(error.message, "error");
  }
}

function showResults(result) {
  rejected = result.rejected;
  el("n-new").textContent = result.new;
  el("n-updated").textContent = result.updated;
  el("n-same").textContent = result.same;
  el("n-rejected").textContent = rejected.length;
  el("n-warnings").textContent = result.warnings.length;

  const count = result.new + result.updated;
  el("load").disabled = count === 0;
  el("load").textContent = count === 0 ? "Nothing new to load" : `Load ${count} ${count === 1 ? "row" : "rows"}`;
  el("download").hidden = rejected.length === 0;

  const tbody = el("problem-rows");
  tbody.replaceChildren();
  for (const [rows, label, style] of [[rejected, "Rejected", "bad"], [result.warnings, "Warning", "warn"]]) {
    for (const r of rows) {
      addRow(tbody, [[r.row_number], [label, style], [r.incident_id], [r.entity_name], [r.reasons.join("; ")]]);
    }
  }
  el("problems").hidden = tbody.children.length === 0;
  el("results").hidden = false;
}

async function loadFile() {
  el("load").disabled = true;
  say("Loading…");
  try {
    const result = await send("/api/load", currentFile);
    el("results").hidden = true;
    say(`Loaded: ${result.new} new, ${result.updated} updated, ${result.rejected.length} rejected. Now click Refresh in Power BI.`, "success");
    await showSummary();
  } catch (error) {
    say(error.message, "error");
    el("load").disabled = false;
  }
}

function downloadRejected() {
  const columns = Object.keys(rejected[0].raw);
  const quote = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
  const lines = [[...columns, "reject_reason"], ...rejected.map((r) => [...columns.map((c) => r.raw[c]), r.reasons.join("; ")])];
  const csv = "\ufeff" + lines.map((line) => line.map(quote).join(",")).join("\r\n");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  link.download = "rejected_rows.csv";
  link.click();
  URL.revokeObjectURL(link.href);
}

async function showSummary() {
  try {
    const { totals, uploads } = await send("/api/summary");
    el("t-incidents").textContent = totals.incidents.toLocaleString();
    el("t-grievances").textContent = totals.grievances.toLocaleString();
    el("t-cities").textContent = totals.cities;
    el("t-latest").textContent = totals.latest
      ? new Date(totals.latest + "T00:00").toLocaleDateString("en-IE", { day: "numeric", month: "short", year: "numeric" }) : "–";
    const tbody = el("upload-rows");
    tbody.replaceChildren();
    if (!uploads.length) addRow(tbody, [["No uploads yet"]]);
    for (const u of uploads) {
      const when = new Date(u.uploaded_at).toLocaleString("en-IE", { dateStyle: "medium", timeStyle: "short" });
      addRow(tbody, [[when], [u.file_name], [u.rows_new, "num"], [u.rows_updated, "num"], [u.rows_rejected, "num"]]);
    }
  } catch (error) {
    say(error.message, "error");
  }
}

el("file").addEventListener("change", (event) => {
  checkFile(event.target.files[0]);
  event.target.value = ""; // so picking the same file again re-checks it
});
el("load").addEventListener("click", loadFile);
el("download").addEventListener("click", downloadRejected);
for (const type of ["dragover", "dragleave", "drop"]) {
  el("drop").addEventListener(type, (event) => {
    event.preventDefault();
    el("drop").classList.toggle("over", type === "dragover");
    if (type === "drop") checkFile(event.dataTransfer.files[0]);
  });
}
showSummary();
