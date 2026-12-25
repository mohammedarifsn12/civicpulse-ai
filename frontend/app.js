// On CloudFront, requests go to "/api/..." (same HTTPS origin — avoids Mixed Content!).
// CloudFront routes "/api/*" to EC2 and strips "/api" via a CloudFront Function.
const API_BASE = "/api";

const healthBadge = document.getElementById("health-badge");
const incidentsList = document.getElementById("incidents-list");
const docsList = document.getElementById("docs-list");
const statusFilter = document.getElementById("status-filter");
const incidentForm = document.getElementById("incident-form");
const incidentMsg = document.getElementById("incident-msg");
const uploadForm = document.getElementById("upload-form");
const uploadMsg = document.getElementById("upload-msg");

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    healthBadge.textContent = "API Healthy";
    healthBadge.className = "badge badge-ok";
  } catch {
    healthBadge.textContent = "API Unreachable";
    healthBadge.className = "badge badge-err";
  }
}

async function loadIncidents() {
  const filter = statusFilter.value;
  const query = filter ? `?incident_status=${encodeURIComponent(filter)}` : "";
  try {
    const res = await fetch(`${API_BASE}/incidents${query}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const items = await res.json();

    document.getElementById("stat-total").textContent = items.length;
    document.getElementById("stat-open").textContent = items.filter((i) => i.status === "open").length;
    document.getElementById("stat-critical").textContent = items.filter(
      (i) => i.severity === "high" || i.severity === "critical"
    ).length;

    if (items.length === 0) {
      incidentsList.innerHTML = `<div class="empty">No incidents found.</div>`;
      return;
    }

    incidentsList.innerHTML = items
      .map(
        (inc) => `
        <article class="item">
          <div class="item-top">
            <span class="item-title">${escapeHtml(inc.title)}</span>
            <span class="badge badge-${escapeHtml(inc.severity)}">${escapeHtml(inc.severity)}</span>
          </div>
          <p class="item-desc">${escapeHtml(inc.description)}</p>
          <div class="item-meta">
            <span class="badge badge-status">${escapeHtml(inc.status)}</span>
            <span>Category: ${escapeHtml(inc.category)}</span>
            <span>Location: ${escapeHtml(inc.location)}</span>
            <span>${new Date(inc.created_at).toLocaleString()}</span>
          </div>
        </article>`
      )
      .join("");
  } catch (err) {
    incidentsList.innerHTML = `<div class="empty">Failed to load incidents: ${escapeHtml(err.message)}</div>`;
  }
}

async function loadDocuments() {
  try {
    const res = await fetch(`${API_BASE}/documents`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const items = data.documents || [];

    document.getElementById("stat-docs").textContent = items.length;

    if (items.length === 0) {
      docsList.innerHTML = `<div class="empty">No documents uploaded yet.</div>`;
      return;
    }

    docsList.innerHTML = items
      .map((doc) => {
        const name = doc.s3_key.split("/").pop();
        return `
          <article class="item">
            <div class="item-top">
              <span class="item-title">${escapeHtml(name)}</span>
              <button class="btn btn-link" type="button" data-key="${escapeHtml(doc.s3_key)}">
                Download
              </button>
            </div>
            <div class="item-meta">
              <span>${escapeHtml(doc.s3_key)}</span>
              <span>${formatBytes(doc.size_bytes)}</span>
            </div>
          </article>`;
      })
      .join("");
  } catch (err) {
    docsList.innerHTML = `<div class="empty">Failed to load documents: ${escapeHtml(err.message)}</div>`;
  }
}

incidentForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  incidentMsg.textContent = "Saving…";
  incidentMsg.className = "inline-msg";

  const payload = {
    title: document.getElementById("inc-title").value.trim(),
    description: document.getElementById("inc-desc").value.trim(),
    category: document.getElementById("inc-category").value,
    severity: document.getElementById("inc-severity").value,
    location: document.getElementById("inc-location").value.trim(),
  };

  try {
    const res = await fetch(`${API_BASE}/incidents`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    incidentForm.reset();
    incidentMsg.textContent = "Saved to RDS!";
    incidentMsg.className = "inline-msg ok";
    loadIncidents();
  } catch (err) {
    incidentMsg.textContent = `Error: ${err.message}`;
    incidentMsg.className = "inline-msg err";
  }
});

uploadForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fileInput = document.getElementById("doc-file");
  const file = fileInput.files[0];
  if (!file) return;

  const contentType = file.type || "application/octet-stream";
  const folder = document.getElementById("doc-folder").value;

  uploadMsg.textContent = "Requesting URL…";
  uploadMsg.className = "inline-msg";

  try {
    // 1. Ask FastAPI for a temporary pre-signed PUT URL
    const urlRes = await fetch(`${API_BASE}/documents/upload-url`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        filename: file.name,
        content_type: contentType,
        folder,
      }),
    });
    if (!urlRes.ok) throw new Error(`Presign HTTP ${urlRes.status}`);
    const { upload_url } = await urlRes.json();

    // 2. Upload straight from the browser to S3 (never touches EC2!)
    uploadMsg.textContent = "Uploading to S3…";
    const s3Res = await fetch(upload_url, {
      method: "PUT",
      headers: { "Content-Type": contentType },
      body: file,
    });
    if (!s3Res.ok) throw new Error(`S3 HTTP ${s3Res.status}`);

    uploadForm.reset();
    uploadMsg.textContent = "Uploaded to S3!";
    uploadMsg.className = "inline-msg ok";
    loadDocuments();
  } catch (err) {
    uploadMsg.textContent = `Error: ${err.message}`;
    uploadMsg.className = "inline-msg err";
  }
});

docsList.addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-key]");
  if (!btn) return;
  const key = btn.dataset.key;
  try {
    const res = await fetch(`${API_BASE}/documents/download-url?s3_key=${encodeURIComponent(key)}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const { download_url } = await res.json();
    window.open(download_url, "_blank", "noopener");
  } catch (err) {
    alert(`Download failed: ${err.message}`);
  }
});

document.getElementById("refresh-incidents").addEventListener("click", loadIncidents);
document.getElementById("refresh-docs").addEventListener("click", loadDocuments);
statusFilter.addEventListener("change", loadIncidents);

checkHealth();
loadIncidents();
loadDocuments();
