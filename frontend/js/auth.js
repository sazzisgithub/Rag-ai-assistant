/*
  Handles the two forms on index.html: login and register.
  On success, stores the JWT + user info and redirects to the dashboard.
*/

document.addEventListener("DOMContentLoaded", () => {
  // If already logged in, skip straight to the dashboard
  if (getToken()) {
    window.location.href = "/dashboard.html";
    return;
  }

  const loginForm = document.getElementById("login-form");
  const registerForm = document.getElementById("register-form");

  loginForm.addEventListener("submit", handleLogin);
  registerForm.addEventListener("submit", handleRegister);
});

function switchTab(which) {
  const isLogin = which === "login";

  document.getElementById("tab-login").classList.toggle("active", isLogin);
  document.getElementById("tab-register").classList.toggle("active", !isLogin);

  document.getElementById("login-form").classList.toggle("hidden", !isLogin);
  document.getElementById("register-form").classList.toggle("hidden", isLogin);

  document.getElementById("login-error").textContent = "";
  document.getElementById("register-error").textContent = "";
}

async function handleLogin(event) {
  event.preventDefault();

  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  const errorEl = document.getElementById("login-error");
  const btn = document.getElementById("login-btn");

  errorEl.textContent = "";
  btn.disabled = true;
  btn.textContent = "Logging in…";

  try {
    // The login endpoint expects OAuth2 form data (username + password),
    // not JSON — that's a FastAPI convention for its built-in auth form.
    const formBody = new URLSearchParams();
    formBody.append("username", email);
    formBody.append("password", password);

    const response = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: formBody,
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Login failed");
    }

    setToken(data.access_token);
    setStoredUser(data.user);
    window.location.href = "/dashboard.html";
  } catch (err) {
    errorEl.textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = "Log in";
  }
}

async function handleRegister(event) {
  event.preventDefault();

  const full_name = document.getElementById("register-name").value.trim();
  const email = document.getElementById("register-email").value.trim();
  const password = document.getElementById("register-password").value;
  const errorEl = document.getElementById("register-error");
  const btn = document.getElementById("register-btn");

  errorEl.textContent = "";
  btn.disabled = true;
  btn.textContent = "Creating account…";

  try {
    await apiRequest("/auth/register", {
      method: "POST",
      body: { email, password, full_name },
    });

    // Auto-login right after registering, so the user doesn't have
    // to type their details twice.
    const formBody = new URLSearchParams();
    formBody.append("username", email);
    formBody.append("password", password);

    const response = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: formBody,
    });
    const data = await response.json();

    if (!response.ok) throw new Error(data.detail || "Registered, but auto login failed. Please log in.");

    setToken(data.access_token);
    setStoredUser(data.user);
    window.location.href = "/dashboard.html";
  } catch (err) {
    errorEl.textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = "Create account";
  }
}
