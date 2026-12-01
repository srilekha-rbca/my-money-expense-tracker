const $ = s => document.querySelector(s);
const rupee = n => "₹" + Number(n).toLocaleString("en-IN", {maximumFractionDigits: 2});
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let toastTimer;

function toast(msg, err) {
  const t = $("#toast"); t.textContent = msg; t.className = "show" + (err ? " err" : "");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.className = "", 2800);
}
async function api(url, method = "GET", body) {
  try {
    const r = await fetch(url, {method, headers: {"Content-Type": "application/json"}, body: body ? JSON.stringify(body) : undefined});
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || "Something went wrong.");
    return data;
  } catch (e) { toast(e.message, true); throw e; }
}
function show(page) {
  document.querySelectorAll(".page").forEach(p => p.classList.toggle("on", p.id === page));
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("on", b.dataset.page === page));
  if (page === "dashboard") loadDashboard();
  if (page === "history") loadHistory();
  if (page === "analytics") loadAnalytics();
  if (page === "budgets") loadBudgets();
  if (page === "goal") loadGoal();
  if (page === "settings") loadSettings();
}
document.querySelectorAll("nav button").forEach(b => b.onclick = () => { if (b.dataset.page === "add") resetForm(); show(b.dataset.page); });

async function loadDashboard() {
  const s = await api("/api/summary");
  $("#pocket").textContent = rupee(s.pocket_money);
  $("#spent").textContent = rupee(s.total_spent);
  $("#today").textContent = rupee(s.today_spent);
  $("#remaining").textContent = rupee(s.remaining);
  $("#pocketInput").value = s.pocket_money || "";
  const pct = s.pocket_money > 0 ? s.total_spent / s.pocket_money * 100 : 0;
  const bar = $("#usedBar"); bar.style.width = Math.min(pct, 100) + "%";
  bar.className = pct >= 100 ? "over" : pct >= 80 ? "warn" : "";
  $("#usedText").textContent = s.pocket_money > 0
    ? (pct >= 100 ? `You are over budget by ${rupee(s.total_spent - s.pocket_money)}.` : `${pct.toFixed(0)}% of your pocket money is spent.`)
    : "Set your monthly pocket money to see your balance.";
  const colors = ["#6b4fb3", "#c2456b", "#e0a21b", "#3a9d8f", "#4a7fd4", "#a678d9", "#e0745a", "#8a8697"];
  $("#cats").innerHTML = s.by_category.length ? s.by_category.map((c, i) =>
    `<div class="cat"><i class="dot" style="background:${colors[i % 8]}"></i><span>${esc(c.category)}</span><b>${rupee(c.total)}</b><small>${(c.total / s.total_spent * 100).toFixed(0)}%</small></div>`).join("")
    : "<p class='lbl'>No expenses this month yet.</p>";
  drawChart("catChart", "doughnut", {labels: s.by_category.map(c => c.category), datasets: [{data: s.by_category.map(c => c.total), backgroundColor: colors, borderWidth: 0}]},
    {cutout: "65%", plugins: {legend: {display: false}}});
  drawChart("dayChart", "bar", {labels: s.daily.map(d => d.date.slice(8)), datasets: [{data: s.daily.map(d => d.total), backgroundColor: "#6b4fb3", borderRadius: 6}]},
    {plugins: {legend: {display: false}}, scales: {y: {beginAtZero: true, grid: {color: "#ece6f3"}}, x: {grid: {display: false}}}});
  $("#recent").innerHTML = s.recent.length ? s.recent.map(r =>
    `<div class="rec"><div><b>${esc(r.name)}</b><small>${esc(r.date)} · ${esc(r.category)}</small></div><span>${rupee(r.amount)}</span></div>`).join("")
    : "<p class='lbl'>No expenses yet.</p>";
  $("#insights").innerHTML = s.insights.map(t => `<div class="tip ${esc(t.kind)}"><b>${esc(t.title)}</b>${esc(t.text)}</div>`).join("");
}
const charts = {};
function drawChart(id, type, data, options) {
  if (charts[id]) charts[id].destroy();
  if (!window.Chart) return;
  charts[id] = new Chart($("#" + id), {type, data, options: {responsive: true, maintainAspectRatio: false, ...options}});
}
$("#pocketBtn").onclick = async () => {
  await api("/api/pocket-money", "PUT", {amount: $("#pocketInput").value});
  toast("Pocket money saved"); loadDashboard();
};

async function loadMeta() {
  const m = await api("/api/meta");
  const opts = m.categories.map(c => `<option>${c}</option>`).join("");
  $("#category").innerHTML = `<option value="">Select</option>` + opts;
  $("#fCat").innerHTML += opts;
  $("#method").innerHTML = m.methods.map(c => `<option>${c}</option>`).join("");
}
function resetForm() {
  $("#form").reset(); $("#eid").value = ""; $("#date").value = new Date().toISOString().slice(0, 10);
  $("#formTitle").textContent = "Add expense"; $("#saveBtn").textContent = "Add expense"; $("#cancelBtn").hidden = true;
}
$("#cancelBtn").onclick = () => { resetForm(); show("history"); };
$("#form").onsubmit = async e => {
  e.preventDefault();
  const body = {name: $("#name").value, amount: $("#amount").value, category: $("#category").value,
                date: $("#date").value, method: $("#method").value, notes: $("#notes").value};
  const id = $("#eid").value;
  const res = await api(id ? `/api/expenses/${id}` : "/api/expenses", id ? "PUT" : "POST", body);
  toast(res.alert || (id ? "Expense updated" : "Expense added"), !!res.alert && res.alert.startsWith("Over"));
  resetForm(); show(id ? "history" : "dashboard");
};

let rows = [];
async function loadHistory() {
  const q = new URLSearchParams({category: $("#fCat").value, start: $("#fStart").value, end: $("#fEnd").value});
  rows = await api("/api/expenses?" + q);
  $("#fExport").href = "/export.csv?" + q;
  $("#empty").hidden = rows.length > 0;
  $("#rows").innerHTML = rows.map(r => `<tr><td>${esc(r.date)}</td><td>${esc(r.name)}</td>
    <td><span class="pill">${esc(r.category)}</span></td><td>${esc(r.method)}</td><td class="r">${rupee(r.amount)}</td>
    <td><button class="act" data-edit="${r.id}">Edit</button> <button class="act del" data-del="${r.id}">Delete</button></td></tr>`).join("");
}
$("#rows").onclick = async e => {
  const ed = e.target.dataset.edit, del = e.target.dataset.del;
  if (ed) {
    const r = rows.find(x => x.id == ed);
    $("#eid").value = r.id; $("#name").value = r.name; $("#amount").value = r.amount; $("#category").value = r.category;
    $("#date").value = r.date; $("#method").value = r.method; $("#notes").value = r.notes;
    $("#formTitle").textContent = "Edit expense"; $("#saveBtn").textContent = "Save changes"; $("#cancelBtn").hidden = false;
    show("add");
  }
  if (del && confirm("Delete this expense?")) { await api(`/api/expenses/${del}`, "DELETE"); toast("Expense deleted"); loadHistory(); }
};
["#fCat", "#fStart", "#fEnd"].forEach(s => $(s).onchange = loadHistory);
$("#fClear").onclick = () => { $("#fCat").value = $("#fStart").value = $("#fEnd").value = ""; loadHistory(); };

async function loadAnalytics() {
  const m = (await api("/api/analytics")).monthly;
  drawChart("monthChart", "bar", {labels: m.map(x => x.month), datasets: [{data: m.map(x => x.total), backgroundColor: "#6b4fb3", borderRadius: 6}]},
    {plugins: {legend: {display: false}}, scales: {y: {beginAtZero: true, grid: {color: "#ece6f3"}}, x: {grid: {display: false}}}});
  const n = m.length;
  $("#monthNote").textContent = n >= 2
    ? `${m[n-1].month}: ${rupee(m[n-1].total)} vs ${m[n-2].month}: ${rupee(m[n-2].total)} (${m[n-1].total >= m[n-2].total ? "up" : "down"} ${rupee(Math.abs(m[n-1].total - m[n-2].total))}).`
    : "Add expenses in more than one month to compare months.";
}
$("#reportBtn").onclick = async () => {
  $("#reportBox").textContent = "Writing your report..."; $("#reportSrc").textContent = "";
  const r = await api("/api/report");
  $("#reportBox").textContent = r.text; $("#reportSrc").textContent = r.source;
};
$("#csvBtn").onclick = async () => {
  const f = $("#csvFile").files[0];
  if (!f) return toast("Choose a CSV file first.", true);
  const fd = new FormData(); fd.append("file", f);
  try {
    const r = await fetch("/api/upload-csv", {method: "POST", body: fd}); const d = await r.json();
    if (!r.ok) throw new Error(d.error);
    $("#csvResult").textContent = `Imported ${d.imported} expenses (${rupee(d.total)})` + (d.skipped ? `, skipped ${d.skipped} invalid rows.` : ".");
    toast("CSV imported"); $("#csvFile").value = "";
  } catch (e) { toast(e.message, true); }
};

async function loadBudgets() {
  const b = await api("/api/budgets");
  $("#budgetRows").innerHTML = b.map(r => `<div class="brow"><span>${esc(r.category)}</span>
    <div><div class="bar"><i class="${r.pct >= 100 ? "over" : r.pct >= 80 ? "warn" : ""}" style="width:${Math.min(r.pct, 100)}%"></i></div>
    <small class="lbl">${rupee(r.spent)} of ${r.budget ? rupee(r.budget) : "no limit"}</small></div>
    <input type="number" min="0" step="1" value="${r.budget || 0}" data-cat="${esc(r.category)}"><button class="act" data-set="${esc(r.category)}">Save</button></div>`).join("");
}
$("#budgetRows").onclick = async e => {
  const cat = e.target.dataset.set; if (!cat) return;
  const amount = document.querySelector(`input[data-cat="${cat}"]`).value;
  await api("/api/budgets", "PUT", {category: cat, amount}); toast(cat + " budget saved"); loadBudgets();
};
async function loadGoal() {
  const g = await api("/api/goal");
  $("#goalInput").value = g.goal || "";
  $("#goalBar").style.width = g.pct + "%";
  $("#goalText").textContent = g.goal > 0 ? `You have saved ${rupee(g.saved)} of your ${rupee(g.goal)} goal (${g.pct}%).` : "Set a savings goal to track your progress.";
}
$("#goalBtn").onclick = async () => { await api("/api/goal", "PUT", {amount: $("#goalInput").value}); toast("Goal saved"); loadGoal(); };
async function loadSettings() { $("#setPocket").value = (await api("/api/summary")).pocket_money || ""; }
$("#setPocketBtn").onclick = async () => { await api("/api/pocket-money", "PUT", {amount: $("#setPocket").value}); toast("Pocket money saved"); };
$("#resetBtn").onclick = async () => {
  if (prompt("This deletes ALL your data. Type DELETE to confirm.") !== "DELETE") return toast("Reset cancelled", true);
  await api("/api/reset", "POST", {confirm: "DELETE"}); toast("All data reset"); show("dashboard");
};

loadMeta().then(() => { resetForm(); loadDashboard(); });
