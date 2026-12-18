export const API_BASE = window.SATHILINE_API_BASE || "https://sathiline-api.onrender.com";
export const WS_BASE = API_BASE.replace(/^http/, "ws");

export function getAccessToken() {
  return localStorage.getItem("sathiline_access_token") || "";
}

export function setTokens(accessToken, refreshToken) {
  if (accessToken) localStorage.setItem("sathiline_access_token", accessToken);
  if (refreshToken) localStorage.setItem("sathiline_refresh_token", refreshToken);
}

export function clearSession() {
  localStorage.removeItem("sathiline_access_token");
  localStorage.removeItem("sathiline_refresh_token");
  localStorage.removeItem("sathiline_user_email");
}

export async function apiRequest(path, options = {}) {
  const token = getAccessToken();
  const isFormData = options.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && localStorage.getItem("sathiline_refresh_token") && !options._retried) {
    const refreshed = await fetch(`${API_BASE}/api/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: localStorage.getItem("sathiline_refresh_token") }),
    });
    if (refreshed.ok) {
      const data = await refreshed.json();
      setTokens(data.access_token, data.refresh_token);
      return apiRequest(path, { ...options, _retried: true });
    }
    clearSession();
    window.location.replace("./login.html");
    throw new Error("Session expired");
  }

  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }

  if (!res.ok) {
    throw new Error((data && data.detail) || `Request failed (${res.status})`);
  }
  return data;
}
