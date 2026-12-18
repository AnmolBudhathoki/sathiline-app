import { apiRequest, clearSession, getAccessToken } from "./api.js";

export function requireAuth() {
  if (!getAccessToken()) {
    window.location.replace("./login.html");
    return false;
  }
  return true;
}

export async function fetchCurrentUser() {
  return apiRequest("/api/auth/me");
}

export function logout() {
  clearSession();
  window.location.replace("./login.html");
}
