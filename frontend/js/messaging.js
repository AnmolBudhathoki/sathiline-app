import { apiRequest, getAccessToken, WS_BASE } from "./api.js";
import { escapeHtml, showToast } from "./utils.js";

let activeWs = null;

export function closeChatSocket() {
  if (activeWs) {
    activeWs.close();
    activeWs = null;
  }
}

export async function renderChatView(appMain, state) {
  closeChatSocket();
  const match = state.activeMatch;
  if (!match) {
    const res = await apiRequest("/api/matches");
    const first = (res.matches || [])[0];
    if (!first) {
      appMain.innerHTML = `<div class="empty-card"><h3>No chats yet</h3><p>Get a mutual match in Matches to start chatting in real time.</p></div>`;
      return;
    }
    state.activeMatch = first;
  }

  const m = state.activeMatch;
  const history = await apiRequest(`/api/matches/${m.match_id}/messages`);
  const messages = history.messages || [];

  appMain.innerHTML = `
    <div class="chat-wrap">
      <div class="chat-peer-bar">
        <div class="chat-peer-left">
          <div>
            <div style="font-weight:700;font-size:0.94rem;">${escapeHtml(m.name)} <span style="color:var(--gold);">✔</span></div>
            <div style="font-size:0.74rem;color:var(--text-muted);">${escapeHtml(m.currentCity || "Nearby")} • Real-time WebSocket</div>
          </div>
        </div>
        <div class="chat-peer-actions">
          <button type="button" class="gold-btn" id="revealBtn">Reveal</button>
        </div>
      </div>

      <div class="messages-area" id="messagesArea">
        ${messages.length === 0 ? `<div class="chat-empty-hint">Say hi to ${escapeHtml(m.name.split(" ")[0])}!</div>` : messages.map((msg) => `
          <div class="msg-wrap ${msg.sender_id === state.me.id ? "me" : "them"}">
            <div class="bubble">${escapeHtml(msg.body)}</div>
          </div>
        `).join("")}
      </div>

      <form class="chat-input-row" id="chatForm">
        <input class="chat-input" id="chatInput" type="text" placeholder="Message in Nepali or English..." autocomplete="off" />
        <button class="send-btn" type="submit" aria-label="Send">➤</button>
      </form>
    </div>
  `;

  const area = document.getElementById("messagesArea");
  area.scrollTop = area.scrollHeight;

  const appendMsg = (msg) => {
    const empty = area.querySelector(".chat-empty-hint");
    if (empty) empty.remove();
    const wrap = document.createElement("div");
    wrap.className = `msg-wrap ${msg.sender_id === state.me.id ? "me" : "them"}`;
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = msg.body;
    wrap.appendChild(bubble);
    area.appendChild(wrap);
    area.scrollTop = area.scrollHeight;
  };

  try {
    activeWs = new WebSocket(`${WS_BASE}/ws/chat/${m.match_id}?token=${encodeURIComponent(getAccessToken())}`);
    activeWs.onmessage = (event) => {
      try {
        appendMsg(JSON.parse(event.data));
      } catch {
        // Ignore malformed frame
      }
    };
  } catch {
    // REST fallback still works
  }

  document.getElementById("revealBtn").onclick = async () => {
    try {
      const res = await apiRequest(`/api/matches/${m.match_id}/reveal`, { method: "POST" });
      showToast(res.mutual_revealed ? "Both photos revealed mutually! ✓" : "Photo reveal requested");
    } catch (err) {
      showToast(err.message);
    }
  };

  document.getElementById("chatForm").onsubmit = async (e) => {
    e.preventDefault();
    const input = document.getElementById("chatInput");
    const body = input.value.trim();
    if (!body) return;
    input.value = "";
    if (activeWs && activeWs.readyState === WebSocket.OPEN) {
      activeWs.send(JSON.stringify({ body, message_type: "text" }));
    } else {
      try {
        const saved = await apiRequest(`/api/matches/${m.match_id}/messages`, {
          method: "POST",
          body: JSON.stringify({ body, message_type: "text" }),
        });
        appendMsg(saved);
      } catch (err) {
        showToast(err.message);
      }
    }
  };
}
