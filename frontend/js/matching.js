import { apiRequest, API_BASE } from "./api.js";
import { escapeHtml, showToast } from "./utils.js";

export async function renderMatchesView(appMain, state, onOpenChat) {
  const [incoming, matches] = await Promise.all([
    apiRequest("/api/likes/incoming"),
    apiRequest("/api/matches"),
  ]);

  const incomingList = incoming.likes || [];
  const matchList = matches.matches || [];

  appMain.innerHTML = `
    <div class="section-head">
      <h2>Pending Likes</h2>
      <span class="accent-text">${incomingList.length} waiting</span>
    </div>
    ${incomingList.length === 0 ? `<div class="empty-card"><p>No pending likes yet. Keep discovering nearby singles!</p></div>` : incomingList.map((item) => `
      <div class="pending-item">
        <div class="pending-left">
          <img src="${escapeHtml(item.photo ? (item.photo.startsWith("http") ? item.photo : API_BASE + item.photo) : "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=200&q=80")}" alt="${escapeHtml(item.name)}" />
          <div>
            <div style="font-weight:700;font-size:0.9rem;">${escapeHtml(item.name)}, ${escapeHtml(item.age)}</div>
            <div style="font-size:0.74rem;color:var(--text-muted);">${escapeHtml(item.currentCity)} • ${escapeHtml(item.action)}</div>
          </div>
        </div>
        <div class="pending-actions">
          <button type="button" class="icon-circle-btn" data-reject="${escapeHtml(item.like_id)}" aria-label="Decline">✕</button>
          <button type="button" class="gold-btn" data-accept="${escapeHtml(item.like_id)}">Accept</button>
        </div>
      </div>
    `).join("")}

    <div class="section-head" style="margin-top:16px;">
      <h2>Mutual Matches</h2>
      <span class="gold-text">${matchList.length} matched</span>
    </div>
    ${matchList.length === 0 ? `<div class="empty-card"><p>Accept a pending like after verifying your profile to unlock chat.</p></div>` : `
      <div class="new-matches-row">
        ${matchList.map((m) => `
          <div class="match-avatar-item" data-match="${escapeHtml(m.match_id)}" data-name="${escapeHtml(m.name)}" data-city="${escapeHtml(m.currentCity)}">
            <div class="avatar-ring">
              <img src="${escapeHtml(m.photo ? (m.photo.startsWith("http") ? m.photo : API_BASE + m.photo) : "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=200&q=80")}" alt="${escapeHtml(m.name)}" />
              <span class="avatar-badge">✓</span>
            </div>
            <span class="match-name">${escapeHtml(m.name.split(" ")[0])}</span>
          </div>
        `).join("")}
      </div>
    `}
  `;

  appMain.querySelectorAll("[data-accept]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        const res = await apiRequest(`/api/likes/${btn.dataset.accept}/respond`, {
          method: "POST",
          body: JSON.stringify({ decision: "accept" }),
        });
        showToast(res.matched ? "It's a mutual match! ✓" : "Updated");
        renderMatchesView(appMain, state, onOpenChat);
      } catch (err) {
        showToast(err.message);
      }
    };
  });

  appMain.querySelectorAll("[data-reject]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        await apiRequest(`/api/likes/${btn.dataset.reject}/respond`, {
          method: "POST",
          body: JSON.stringify({ decision: "reject" }),
        });
        showToast("Like declined");
        renderMatchesView(appMain, state, onOpenChat);
      } catch (err) {
        showToast(err.message);
      }
    };
  });

  appMain.querySelectorAll("[data-match]").forEach((el) => {
    el.onclick = () => onOpenChat({
      match_id: el.dataset.match,
      name: el.dataset.name,
      currentCity: el.dataset.city,
    });
  });
}
