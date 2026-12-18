import { apiRequest, API_BASE } from "./api.js";
import { CITY_COORDS, escapeHtml, showToast } from "./utils.js";

export async function loadDiscovery(state) {
  const params = new URLSearchParams({ mode: state.discoverMode });
  if (state.discoverMode === "near" && state.radiusKm !== "all") {
    params.set("radius_km", String(state.radiusKm));
  }
  const data = await apiRequest(`/api/discovery?${params.toString()}`);
  state.profiles = data.profiles || [];
  state.profileIndex = 0;
}

export function renderDiscoverView(appMain, state, handlers) {
  const list = state.profiles || [];
  const p = list.length ? list[state.profileIndex % list.length] : null;
  const isClear = p ? !!state.revealedIds[p.id] : false;
  const photoUrl = p && p.photo
    ? (p.photo.startsWith("http") ? p.photo : `${API_BASE}${p.photo}`)
    : "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=600&q=80";

  appMain.innerHTML = `
    <div class="discover-top-row">
      <div class="mode-toggle">
        <button type="button" class="mode-btn ${state.discoverMode === "near" ? "active" : ""}" id="modeNear">Near Me</button>
        <button type="button" class="mode-btn ${state.discoverMode === "abroad" ? "active" : ""}" id="modeAbroad">Nepal + Abroad</button>
      </div>
      <button type="button" class="filter-icon-btn" id="openFilterBtn" aria-label="Open Filters">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2">
          <line x1="4" y1="6" x2="20" y2="6"/><line x1="7" y1="12" x2="17" y2="12"/><line x1="10" y1="18" x2="14" y2="18"/>
        </svg>
      </button>
    </div>

    <div class="location-bar">
      <button type="button" class="loc-gps-btn" id="findNearMeBtn">${state.locationLoading ? "Locating..." : "Find People Near Me"}</button>
      <select class="loc-city-select" id="manualCitySelect" aria-label="Select city">
        ${Object.keys(CITY_COORDS).map((c) => `<option value="${escapeHtml(c)}" ${state.userCity === c ? "selected" : ""}>${escapeHtml(c)}</option>`).join("")}
      </select>
    </div>

    ${state.discoverMode === "near" ? `
      <div class="radius-pill-row">
        ${["10", "50", "500", "all"].map((r) => `
          <button type="button" class="radius-pill ${String(state.radiusKm) === r ? "active" : ""}" data-radius="${r}">${r === "all" ? "All" : `${r} km`}</button>
        `).join("")}
        <span class="radius-count">${list.length} nearby</span>
      </div>
    ` : ""}

    ${!p ? `
      <div class="empty-nearby-card">
        <h3>No new profiles right now</h3>
        <p>Widen your distance filter or switch to Nepal + Abroad to discover more verified Nepali singles.</p>
        <button type="button" class="primary-btn" id="widenRadiusBtn">Show All</button>
      </div>
    ` : `
      <article class="profile-card">
        <div class="photo-stage">
          <img src="${escapeHtml(photoUrl)}" alt="${escapeHtml(p.name)}" class="photo-bg ${isClear || !p.blur_until_match ? "unblurred" : ""}" />
          <div class="photo-gradient"></div>
          <div class="photo-top-badges">
            <span class="badge-dark">${escapeHtml(p.distanceLabel || "Nearby")}</span>
            <span class="badge-match">${escapeHtml(p.match)}% Match</span>
          </div>
          <div class="photo-bottom-info">
            <div>
              <div class="profile-name">${escapeHtml(p.name)}, ${escapeHtml(p.age)} ${p.is_verified ? '<span style="color:var(--gold);font-size:1rem;">✔</span>' : ""}</div>
              <div class="profile-loc">${escapeHtml(p.currentCity)} • From ${escapeHtml(p.hometown)}</div>
            </div>
            <button type="button" class="peek-btn" id="togglePeekBtn">${isClear ? "Blur Photo" : "Clear Preview"}</button>
          </div>
        </div>
        <div class="card-meta">
          <div class="meta-pills">
            <span class="meta-pill online">● Active</span>
            <span class="meta-pill">${escapeHtml(p.intent)} • ${escapeHtml(p.languages)}</span>
          </div>
          <div class="prompt-card">
            <div class="prompt-label">${escapeHtml(p.prompt1Title)}</div>
            <div class="prompt-text">${escapeHtml(p.prompt1Text)}</div>
          </div>
          <div class="prompt-card">
            <div class="prompt-label">${escapeHtml(p.prompt2Title)}</div>
            <div class="prompt-text">${escapeHtml(p.prompt2Text)}</div>
          </div>
          <button type="button" class="wave-connect-btn" id="waveQuickBtn">Wave &amp; Say Hi to ${escapeHtml((p.name || "").split(" ")[0])} 👋</button>
        </div>
      </article>
      <div class="action-bar">
        <button type="button" class="act-btn" id="passBtn" aria-label="Pass">✕</button>
        <button type="button" class="act-btn sparkle" id="reportBtn" aria-label="Report">⚑</button>
        <button type="button" class="act-btn like" id="likeBtn" aria-label="Like">♥</button>
      </div>
    `}
  `;

  document.getElementById("modeNear").onclick = () => handlers.onModeChange("near");
  document.getElementById("modeAbroad").onclick = () => handlers.onModeChange("abroad");
  document.getElementById("openFilterBtn").onclick = () => document.getElementById("filterModalBackdrop").classList.remove("hidden");
  document.getElementById("findNearMeBtn").onclick = handlers.onRequestGPS;
  document.getElementById("manualCitySelect").onchange = (e) => handlers.onCityChange(e.target.value);
  appMain.querySelectorAll("[data-radius]").forEach((btn) => {
    btn.onclick = () => handlers.onRadiusChange(btn.dataset.radius);
  });
  document.getElementById("widenRadiusBtn")?.addEventListener("click", () => handlers.onRadiusChange("all"));

  if (!p) return;

  document.getElementById("togglePeekBtn").onclick = () => {
    state.revealedIds[p.id] = !state.revealedIds[p.id];
    renderDiscoverView(appMain, state, handlers);
  };
  document.getElementById("passBtn").onclick = () => handlers.onSwipe(p, "pass");
  document.getElementById("likeBtn").onclick = () => handlers.onSwipe(p, "like");
  document.getElementById("waveQuickBtn").onclick = () => handlers.onSwipe(p, "wave", `Hey ${(p.name || "").split(" ")[0]}! Saw we're nearby on SathiLine.`);
  document.getElementById("reportBtn").onclick = async () => {
    try {
      await apiRequest("/api/reports", {
        method: "POST",
        body: JSON.stringify({ reported_id: p.id, reason: "Inappropriate profile" }),
      });
      showToast("Profile reported for moderation");
    } catch (err) {
      showToast(err.message);
    }
  };
}
