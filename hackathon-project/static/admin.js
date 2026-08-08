// admin.js — loads stats + complaints for the service-team dashboard.

const PRIORITY_COLORS = {
    Critical: "#f85149", High: "#f0a020", Medium: "#4dd0e1", Low: "#3fb950",
};
const STATUS_OPTIONS = ["Open", "Assigned", "In Progress", "Resolved"];

document.addEventListener("DOMContentLoaded", () => {
    loadStats();
    loadComplaints();
    loadActivity();
});

// ---------------- Stats + charts ----------------
async function loadStats() {
    const res = await fetch("/api/stats");
    const { stats } = await res.json();

    document.getElementById("kpiTotal").textContent = stats.total;
    document.getElementById("kpiUrgent").textContent = stats.urgent_open;
    document.getElementById("kpiResolved").textContent = stats.resolution_rate + "%";
    document.getElementById("kpiCommon").textContent = stats.most_common_category;
    document.getElementById("kpiConf").textContent = stats.average_confidence;

    renderBars("catChart", stats.by_category);
    renderBars("priChart", stats.by_priority, PRIORITY_COLORS);
    renderBars("statChart", stats.by_status);
}

function renderBars(elId, data, colorMap) {
    const el = document.getElementById(elId);
    const entries = Object.entries(data);
    const max = Math.max(1, ...entries.map(([, v]) => v));

    if (entries.every(([, v]) => v === 0)) {
        el.innerHTML = '<p class="muted">No data yet</p>';
        return;
    }

    el.innerHTML = entries.map(([label, val]) => {
        const pct = (val / max) * 100;
        const color = colorMap ? colorMap[label] : null;
        const style = color ? `background:${color}` : "";
        return `
          <div class="bar-row">
            <span>${label}</span>
            <div class="bar-track"><div class="bar-fill" style="width:${pct}%;${style}"></div></div>
            <span class="bar-count">${val}</span>
          </div>`;
    }).join("");
}

// ---------------- Complaints table ----------------
async function loadComplaints() {
    const params = new URLSearchParams({
        category: document.getElementById("fCategory").value,
        priority: document.getElementById("fPriority").value,
        status: document.getElementById("fStatus").value,
        search: document.getElementById("fSearch").value,
    });

    const res = await fetch("/api/complaints?" + params.toString());
    const { complaints } = await res.json();
    const tbody = document.getElementById("complaintTable");

    if (!complaints.length) {
        tbody.innerHTML = '<tr><td colspan="8" class="muted">No complaints match.</td></tr>';
        return;
    }

    tbody.innerHTML = complaints.map(c => `
        <tr>
            <td><b>${c.id}</b></td>
            <td>${c.image
                ? `<a href="/static/${c.image}" target="_blank"><img class="thumb" src="/static/${c.image}" alt="photo"></a>`
                : '<span class="muted-sm">—</span>'}</td>
            <td class="desc-cell">${escapeHtml(c.description)}</td>
            <td>${c.category}</td>
            <td><span class="pill p-${c.priority}" style="background:${hexA(PRIORITY_COLORS[c.priority])}">${c.priority}</span></td>
            <td>${c.assigned_department}</td>
            <td>${escapeHtml(c.location)}</td>
            <td>${c.date}</td>
            <td>
                <select class="status-select" onchange="changeStatus('${c.id}', this.value)">
                    ${STATUS_OPTIONS.map(s =>
                        `<option ${s === c.status ? "selected" : ""}>${s}</option>`).join("")}
                </select>
            </td>
        </tr>`).join("");
}

async function changeStatus(id, status) {
    await fetch(`/api/complaints/${id}/status`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
    });
    loadStats();     // refresh KPIs (resolution rate etc.)
    loadActivity();  // a status change produces a new notification
}

// ---------------- Recent activity (NotificationManager) ----------------
async function loadActivity() {
    const res = await fetch("/api/notifications");
    const { notifications } = await res.json();
    const feed = document.getElementById("activityFeed");

    if (!notifications.length) {
        feed.innerHTML = '<p class="muted">No activity yet.</p>';
        return;
    }

    const icon = { "new-complaint": "🆕", "status-update": "🔄", "system": "🔔" };
    feed.innerHTML = notifications.map(n => `
        <div class="activity-item">
            <span class="activity-icon">${icon[n.channel] || "🔔"}</span>
            <div>
                <div class="activity-msg">${escapeHtml(n.message)}</div>
                <div class="activity-time">${n.time}</div>
            </div>
        </div>`).join("");
}

// ---------------- helpers ----------------
function escapeHtml(str) {
    return (str || "").replace(/[&<>"']/g, m => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[m]));
}
function hexA(hex) {  // translucent background for the pill
    return hex ? hex + "22" : "transparent";
}
