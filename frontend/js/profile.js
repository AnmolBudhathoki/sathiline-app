import { apiRequest, API_BASE } from "./api.js";
import { logout } from "./auth.js";
import { escapeHtml, showToast } from "./utils.js";

export async function renderProfileView(appMain, state, navigate) {
  const profile = await apiRequest("/api/profiles/me");
  state.profile = profile;
  const firstPhoto = (profile.photos || [])[0];
  const photoUrl = firstPhoto ? `${API_BASE}${firstPhoto.url}` : null;
  const initial = (profile.display_name || "U").charAt(0).toUpperCase();

  appMain.innerHTML = `
    <div class="profile-hero-card">
      <div class="profile-hero-top">
        <div class="profile-avatar-wrap">
          ${photoUrl ? `<img src="${escapeHtml(photoUrl)}" alt="${escapeHtml(profile.display_name)}" />` : `<span>${escapeHtml(initial)}</span>`}
        </div>
        <div>
          <div style="font-size:1.15rem;font-weight:800;">${escapeHtml(profile.display_name)}, ${escapeHtml(profile.age)}</div>
          <div style="font-size:0.82rem;color:var(--text-muted);margin-top:2px;">${escapeHtml(profile.current_city)} • From ${escapeHtml(profile.hometown)}</div>
        </div>
      </div>
      <div class="verify-bar ${profile.is_premium && profile.is_verified ? "premium" : (profile.is_verified ? "verified" : "")}">
        <span>🛡 Profile Verification</span>
        <span>${profile.is_verified ? "Verified ✓" : "Unverified"}</span>
      </div>
      <button type="button" class="secondary-btn" id="openEditProfileBtn" style="margin-top:10px;">Edit Profile &amp; Verify</button>
    </div>

    <div class="section-head"><h2>SathiLine Plans</h2></div>
    <div class="plans-grid">
      <div class="plan-card">
        <div class="plan-top"><span class="plan-title">Basic</span><span class="plan-price basic">Rs. 0</span></div>
        <ul class="plan-features">
          <li class="included">✓ Nearby distance sorting</li>
          <li class="included">✓ Mutual photo blur</li>
          <li class="excluded">✕ See Who Liked You</li>
          <li class="excluded">✕ Golden Verified badge</li>
        </ul>
        <button type="button" class="secondary-btn plan-btn-sm" disabled>${profile.is_premium ? "Included" : "Current Plan"}</button>
      </div>
      <div class="plan-card plus">
        <div class="plan-top"><span class="plan-title">Premium</span><span class="plan-price">Rs. 199/mo</span></div>
        <ul class="plan-features">
          <li class="included">✓ Unlimited Likes</li>
          <li class="included">✓ See Who Liked You</li>
          <li class="included">✓ Incognito Mode</li>
          <li class="included">✓ Golden Verified badge</li>
        </ul>
        <button type="button" class="primary-btn full plan-btn-sm" id="goPaymentBtn">${profile.is_premium ? "Active ✓" : (profile.is_verified ? "Upgrade" : "Verify First")}</button>
      </div>
    </div>

    <button type="button" class="secondary-btn" id="logoutBtn" style="margin-top:16px;color:#ff8aa0;border-color:rgba(255,92,119,0.3);">Log Out</button>
    <button type="button" class="text-btn muted" id="deleteAccountBtn" style="width:100%;margin-top:12px;">Delete Account Permanently</button>
  `;

  document.getElementById("openEditProfileBtn").onclick = () => {
    document.getElementById("onboardingModalBackdrop").classList.remove("hidden");
  };
  document.getElementById("goPaymentBtn").onclick = () => {
    if (!profile.is_verified) {
      showToast("Verify your profile first before upgrading");
      return;
    }
    if (profile.is_premium) {
      showToast("Premium is already active ✓");
      return;
    }
    navigate("payment");
  };
  document.getElementById("logoutBtn").onclick = logout;
  document.getElementById("deleteAccountBtn").onclick = async () => {
    if (!confirm("Permanently delete your SathiLine account and data?")) return;
    await apiRequest("/api/auth/account", { method: "DELETE" });
    showToast("Account deleted");
    logout();
  };
}

export async function renderPaymentView(appMain, state, navigate) {
  let baseAmount = 199;
  try {
    const plansData = await apiRequest("/api/subscriptions/plans");
    baseAmount = plansData.base_amount ?? 199;
  } catch {
    // Keep default Rs. 199 if offline
  }
  const discount = state.promoDiscount || 0;
  const total = Math.max(0, baseAmount - discount);

  appMain.innerHTML = `
    <div class="co-shell">
      <div class="co-topbar">
        <button type="button" class="co-back-btn" id="backFromPaymentBtn" aria-label="Back">‹</button>
        <h2>Order Summary</h2>
        <span class="co-cart-icon" aria-hidden="true">🛍</span>
      </div>

      <div class="co-card">
        <div class="co-item-row">
          <div class="co-item-thumb">★</div>
          <div class="co-item-info">
            <div class="co-item-title">SathiLine Premium</div>
            <div class="co-item-sub">Monthly Plan • Verified Gold</div>
            <div class="co-item-meta">QTY: 1</div>
          </div>
          <div class="co-item-price">Rs. ${baseAmount}</div>
        </div>

        <div class="co-divider"></div>

        <div class="co-section-label">PROMO CODE</div>
        <div class="co-promo-row">
          <input type="text" class="co-underline-input" id="summaryPromoInput" placeholder="Enter code (e.g. SATHI50)" value="${escapeHtml(state.promoCode || "")}" />
          <button type="button" class="co-link-btn" id="summaryApplyPromoBtn">Apply</button>
        </div>
        ${state.promoPerk ? `<div class="co-perk-msg">✓ ${escapeHtml(state.promoPerk)}</div>` : ""}

        <div class="co-divider"></div>

        <div class="co-section-label">COST SUMMARY</div>
        <div class="co-summary-list">
          <div class="co-summary-row"><span>Subtotal</span><span>Rs. ${baseAmount}</span></div>
          <div class="co-summary-row"><span>Discount</span><span>${discount > 0 ? `- Rs. ${discount}` : "Rs. 0"}</span></div>
          <div class="co-summary-row co-summary-total"><span>Total</span><span>Rs. ${total}</span></div>
        </div>
      </div>

      <button type="button" class="co-cta-btn" id="submitCheckoutBtn">CHECK OUT</button>
    </div>
  `;

  document.getElementById("backFromPaymentBtn").onclick = () => navigate("profile");

  document.getElementById("summaryApplyPromoBtn")?.addEventListener("click", async () => {
    const codeVal = document.getElementById("summaryPromoInput").value.trim();
    if (!codeVal) return;
    try {
      const res = await apiRequest("/api/subscriptions/apply-promo", {
        method: "POST",
        body: JSON.stringify({ code: codeVal }),
      });
      state.promoCode = res.code;
      state.promoDiscount = res.discount_npr;
      state.promoPerk = res.perk;
      showToast(`Applied ${res.code} ✓`);
      renderPaymentView(appMain, state, navigate);
    } catch (err) {
      state.promoDiscount = 0;
      state.promoPerk = "";
      showToast(err.message);
      renderPaymentView(appMain, state, navigate);
    }
  });

  document.getElementById("submitCheckoutBtn").onclick = () => navigate("payment-confirm");
}

export async function renderPaymentConfirmView(appMain, state, navigate) {
  const plansData = await apiRequest("/api/subscriptions/plans");
  const info = plansData.merchants[state.paymentMethod] || plansData.merchants.esewa;
  const total = Math.max(0, plansData.base_amount - (state.promoDiscount || 0));

  appMain.innerHTML = `
    <div class="co-shell">
      <div class="co-topbar">
        <button type="button" class="co-back-btn" id="backToMethodsBtn" aria-label="Back">‹</button>
        <h2>Checkout</h2>
        <span class="co-cart-icon" aria-hidden="true">🛍</span>
      </div>

      <div class="co-stepper">
        <div class="co-step done">
          <span class="co-dot"></span>
          <span class="co-step-txt">PLAN</span>
        </div>
        <div class="co-step-line done"></div>
        <div class="co-step active">
          <span class="co-dot"></span>
          <span class="co-step-txt">PAYMENT</span>
        </div>
        <div class="co-step-line"></div>
        <div class="co-step">
          <span class="co-dot"></span>
          <span class="co-step-txt">RECEIPT</span>
        </div>
      </div>

      <div class="co-card">
        <div class="co-section-label">PAYMENT METHOD</div>
        <div class="co-method-grid">
          <button type="button" class="co-method-tile ${state.paymentMethod === "esewa" ? "active" : ""}" data-pay="esewa">
            <img src="./assets/e%20sewa.webp" alt="eSewa" class="co-method-logo" onerror="this.style.display='none'" />
            <span>eSewa</span>
          </button>
          <button type="button" class="co-method-tile ${state.paymentMethod === "khalti" ? "active" : ""}" data-pay="khalti">
            <img src="./assets/khalti.webp" alt="Khalti" class="co-method-logo" onerror="this.style.display='none'" />
            <span>Khalti</span>
          </button>
          <button type="button" class="co-method-tile ${state.paymentMethod === "bank" ? "active" : ""}" data-pay="bank">
            <span class="co-bank-emoji">🏦</span>
            <span>Bank</span>
          </button>
        </div>

        <div class="co-divider"></div>

        <div class="co-section-label">${escapeHtml(info.name.toUpperCase())} TRANSFER DETAILS</div>

        <div class="co-field">
          <span class="co-field-label">ACCOUNT NAME</span>
          <div class="co-field-value">${escapeHtml(info.account_name)}</div>
        </div>

        <div class="co-field">
          <span class="co-field-label">${escapeHtml(info.account_label.toUpperCase())}</span>
          <div class="co-field-value co-field-with-action">
            <span>${escapeHtml(info.account_number)}</span>
            <button type="button" class="co-copy-btn" id="copyAcctBtn">Copy</button>
          </div>
        </div>

        <div class="co-field-row-2">
          <div class="co-field">
            <span class="co-field-label">AMOUNT TO PAY</span>
            <div class="co-field-value">Rs. ${total}</div>
          </div>
          <div class="co-field">
            <span class="co-field-label">PROMO</span>
            <div class="co-field-value">${escapeHtml(state.promoCode || "None")}</div>
          </div>
        </div>

        <form id="receiptForm">
          <label class="co-upload-zone" for="receiptFileInput" id="receiptDropLabel">
            <span class="co-upload-title">Upload ${escapeHtml(info.name)} Receipt</span>
            <span class="co-upload-sub" id="receiptFileName">JPG, PNG, or WEBP • Tap to choose</span>
            <input type="file" id="receiptFileInput" class="co-file-hidden" accept="image/jpeg,image/png,image/webp" required />
          </label>
          <button type="submit" class="co-cta-btn co-submit-inner">CONTINUE (Rs. ${total})</button>
        </form>
      </div>
    </div>
  `;

  document.getElementById("backToMethodsBtn").onclick = () => navigate("payment");

  appMain.querySelectorAll("[data-pay]").forEach((btn) => {
    btn.onclick = () => {
      state.paymentMethod = btn.dataset.pay;
      renderPaymentConfirmView(appMain, state, navigate);
    };
  });

  document.getElementById("copyAcctBtn")?.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(info.account_number);
      showToast(`${info.account_label} copied ✓`);
    } catch {
      showToast("Copy failed — select manually");
    }
  });

  document.getElementById("receiptFileInput")?.addEventListener("change", (e) => {
    const file = e.target.files[0];
    const nameEl = document.getElementById("receiptFileName");
    const boxEl = document.getElementById("receiptDropLabel");
    if (file && nameEl && boxEl) {
      nameEl.textContent = file.name;
      nameEl.classList.add("selected");
      boxEl.classList.add("has-file");
    }
  });

  document.getElementById("receiptForm").onsubmit = async (e) => {
    e.preventDefault();
    const file = document.getElementById("receiptFileInput").files[0];
    if (!file) {
      showToast("Please upload your payment receipt image");
      return;
    }
    const fd = new FormData();
    fd.append("payment_method", state.paymentMethod);
    if (state.promoCode) fd.append("promo_code", state.promoCode);
    fd.append("receipt", file);
    try {
      await apiRequest("/api/subscriptions/checkout", { method: "POST", body: fd });
      showToast("Receipt submitted for admin review ✓");
      navigate("profile");
    } catch (err) {
      showToast(err.message);
    }
  };
}
