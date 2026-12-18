export function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function showToast(msg) {
  const toastEl = document.getElementById("toast");
  if (!toastEl) return;
  toastEl.textContent = msg;
  toastEl.classList.remove("hidden");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => toastEl.classList.add("hidden"), 2500);
}

export const CITY_COORDS = {
  Itahari: { lat: 26.6646, lng: 87.2718 },
  Biratnagar: { lat: 26.4525, lng: 87.2718 },
  Dharan: { lat: 26.8065, lng: 87.2846 },
  Kathmandu: { lat: 27.7172, lng: 85.3240 },
  Pokhara: { lat: 28.2096, lng: 83.9856 },
  Sydney: { lat: -33.8688, lng: 151.2093 },
  Melbourne: { lat: -37.8136, lng: 144.9631 },
  London: { lat: 51.5072, lng: -0.1276 },
};
