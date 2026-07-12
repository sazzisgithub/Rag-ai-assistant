/*
  Small wrapper around fetch() so every other file doesn't have to
  repeat "add the Authorization header" / "handle 401" logic.

  The backend runs on the same origin as this frontend (FastAPI serves
  both), so we just use relative URLs like "/api/...".
*/

const API_BASE = "/api";

function getToken() {
  return localStorage.getItem("ledger_token");
}

function setToken(token) {
  localStorage.setItem("ledger_token", token);
}

function clearToken() {
  localStorage.removeItem("ledger_token");
  localStorage.removeItem("ledger_user");
}

function getStoredUser() {
  const raw = localStorage.getItem("ledger_user");
  return raw ? JSON.parse(raw) : null;
}

function setStoredUser(user) {
  localStorage.setItem("ledger_user", JSON.stringify(user));
}

/**
 * Generic authenticated JSON request.
 * Throws an Error with a readable message on failure.
 */
async function apiRequest(path, { method = "GET", body = null, isForm = false } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let fetchBody = body;
  if (body && !isForm) {
    headers["Content-Type"] = "application/json";
    fetchBody = JSON.stringify(body);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: fetchBody,
  });

  if (response.status === 401) {
    clearToken();
    window.location.href = "/";
    throw new Error("Session expired. Please log in again.");
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    const message = (data && (data.detail || data.message)) || `Request failed (${response.status})`;
    throw new Error(typeof message === "string" ? message : JSON.stringify(message));
  }

  return data;
}

/** Upload a file with multipart/form-data (needs its own logic, not JSON). */
async function apiUpload(path, file) {
  const formData = new FormData();
  formData.append("file", file);

  const headers = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const response = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers,
    body: formData,
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const message = (data && data.detail) || `Upload failed (${response.status})`;
    throw new Error(typeof message === "string" ? message : JSON.stringify(message));
  }

  return data;
}
