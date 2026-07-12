/*
  Powers dashboard.html:
  - upload documents (click or drag & drop)
  - poll the document list so "processing" flips to "ready" automatically
  - send chat messages and render answers with clickable source chips
*/

let documents = [];
let pollTimer = null;

document.addEventListener("DOMContentLoaded", () => {
  if (!getToken()) {
    window.location.href = "/";
    return;
  }

  const user = getStoredUser();
  document.getElementById("user-name").textContent = user ? (user.full_name || user.email) : "";

  document.getElementById("logout-btn").addEventListener("click", logout);
  document.getElementById("refresh-docs-btn").addEventListener("click", loadDocuments);
  document.getElementById("browse-btn").addEventListener("click", () => document.getElementById("file-input").click());
  document.getElementById("file-input").addEventListener("change", onFileSelected);
  document.getElementById("chat-form").addEventListener("submit", onSendMessage);

  setupDragAndDrop();
  loadDocuments();
  loadHistory();

  // Keep the document list fresh while anything is still "processing"
  pollTimer = setInterval(() => {
    if (documents.some((d) => d.status === "processing")) {
      loadDocuments();
    }
  }, 3000);
});

function logout() {
  clearToken();
  window.location.href = "/";
}

/* ---------------- Upload ---------------- */

function setupDragAndDrop() {
  const zone = document.getElementById("upload-zone");

  ["dragenter", "dragover"].forEach((evt) =>
    zone.addEventListener(evt, (e) => {
      e.preventDefault();
      zone.classList.add("dragover");
    })
  );

  ["dragleave", "drop"].forEach((evt) =>
    zone.addEventListener(evt, (e) => {
      e.preventDefault();
      zone.classList.remove("dragover");
    })
  );

  zone.addEventListener("drop", (e) => {
    const file = e.dataTransfer.files[0];
    if (file) uploadFile(file);
  });
}

function onFileSelected(event) {
  const file = event.target.files[0];
  if (file) uploadFile(file);
  event.target.value = ""; // allow re-selecting the same file later
}

async function uploadFile(file) {
  const allowed = ["pdf", "docx", "txt"];
  const ext = file.name.split(".").pop().toLowerCase();
  if (!allowed.includes(ext)) {
    alert("Only PDF, DOCX and TXT files are supported.");
    return;
  }

  try {
    await apiUpload("/documents/upload", file);
    await loadDocuments();
  } catch (err) {
    alert(`Upload failed: ${err.message}`);
  }
}

/* ---------------- Document list ---------------- */

async function loadDocuments() {
  try {
    documents = await apiRequest("/documents");
    renderDocumentList();
    renderScopeOptions();
  } catch (err) {
    console.error("Failed to load documents:", err);
  }
}

function renderDocumentList() {
  const list = document.getElementById("doc-list");

  if (documents.length === 0) {
    list.innerHTML = `<p class="doc-empty">No documents yet. Upload one to get started.</p>`;
    return;
  }

  list.innerHTML = documents
    .map((doc) => {
      const statusLabel = { processing: "Processing…", ready: `Ready · ${doc.chunk_count} chunks`, failed: "Failed" }[doc.status] || doc.status;
      return `
        <div class="doc-card">
          <div class="doc-card-top">
            <span class="doc-name" title="${escapeHtml(doc.filename)}">${escapeHtml(doc.filename)}</span>
            <button class="doc-remove" title="Delete" onclick="deleteDocument(${doc.id})">✕</button>
          </div>
          <div class="doc-status ${doc.status}">
            <span class="status-dot ${doc.status}"></span>
            ${statusLabel}
          </div>
          ${doc.status === "failed" && doc.error_message ? `<div class="doc-status failed" style="margin-top:2px;">${escapeHtml(doc.error_message)}</div>` : ""}
        </div>
      `;
    })
    .join("");
}

function renderScopeOptions() {
  const select = document.getElementById("scope-select");
  const currentValue = select.value;

  const readyDocs = documents.filter((d) => d.status === "ready");

  select.innerHTML =
    `<option value="">All documents</option>` +
    readyDocs.map((d) => `<option value="${d.id}">${escapeHtml(d.filename)}</option>`).join("");

  select.value = currentValue || "";

  select.onchange = () => {
    const scopeLabel = document.getElementById("chat-scope");
    if (select.value === "") {
      scopeLabel.textContent = "Searching across all your documents";
    } else {
      const doc = documents.find((d) => String(d.id) === select.value);
      scopeLabel.textContent = `Searching only: ${doc ? doc.filename : ""}`;
    }
  };
}

async function deleteDocument(docId) {
  if (!confirm("Delete this document? This can't be undone.")) return;

  try {
    await apiRequest(`/documents/${docId}`, { method: "DELETE" });
    await loadDocuments();
  } catch (err) {
    alert(`Could not delete document: ${err.message}`);
  }
}

/* ---------------- Chat ---------------- */

async function loadHistory() {
  try {
    const history = await apiRequest("/history");
    if (history.length === 0) return;

    const log = document.getElementById("chat-log");
    log.innerHTML = ""; // remove the welcome message

    history.forEach((msg) => {
      const sources = msg.sources ? JSON.parse(msg.sources) : [];
      appendMessage(msg.role, msg.content, sources);
    });
    scrollChatToBottom();
  } catch (err) {
    console.error("Failed to load chat history:", err);
  }
}

async function onSendMessage(event) {
  event.preventDefault();

  const input = document.getElementById("chat-input");
  const message = input.value.trim();
  if (!message) return;

  const sendBtn = document.getElementById("send-btn");
  const scopeSelect = document.getElementById("scope-select");
  const documentId = scopeSelect.value ? parseInt(scopeSelect.value, 10) : null;

  clearWelcomeMessage();
  appendMessage("user", message, []);
  input.value = "";
  scrollChatToBottom();

  const thinkingEl = appendThinkingIndicator();
  sendBtn.disabled = true;

  try {
    const result = await apiRequest("/chat", {
      method: "POST",
      body: { message, document_id: documentId },
    });

    thinkingEl.remove();
    appendMessage("assistant", result.answer, result.sources);
  } catch (err) {
    thinkingEl.remove();
    appendMessage("assistant", `Something went wrong: ${err.message}`, []);
  } finally {
    sendBtn.disabled = false;
    scrollChatToBottom();
  }
}

function clearWelcomeMessage() {
  const welcome = document.querySelector(".chat-welcome");
  if (welcome) welcome.remove();
}

function appendThinkingIndicator() {
  const log = document.getElementById("chat-log");
  const el = document.createElement("div");
  el.className = "msg msg-assistant";
  el.innerHTML = `<div class="msg-bubble msg-thinking">Reading your documents…</div>`;
  log.appendChild(el);
  scrollChatToBottom();
  return el;
}

function appendMessage(role, content, sources) {
  const log = document.getElementById("chat-log");
  const el = document.createElement("div");
  el.className = `msg msg-${role}`;

  const sourcesHtml =
    sources && sources.length
      ? `<div class="msg-sources">${sources
          .map(
            (s, i) => `
          <span class="source-chip">
            <span class="chip-index">[${i + 1}]</span>${escapeHtml(s.document_name)}
            <span class="source-preview">${escapeHtml(s.chunk_text.slice(0, 220))}${s.chunk_text.length > 220 ? "…" : ""}</span>
          </span>`
          )
          .join("")}</div>`
      : "";

  el.innerHTML = `<div class="msg-bubble">${escapeHtml(content)}</div>${sourcesHtml}`;
  log.appendChild(el);
}

function scrollChatToBottom() {
  const log = document.getElementById("chat-log");
  log.scrollTop = log.scrollHeight;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}
