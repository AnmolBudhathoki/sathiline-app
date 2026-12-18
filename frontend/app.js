import { apiRequest } from "./js/api.js";
import { fetchCurrentUser, requireAuth } from "./js/auth.js";
import { loadDiscovery, renderDiscoverView } from "./js/discovery.js";
import { renderMatchesView } from "./js/matching.js";
import { closeChatSocket, renderChatView } from "./js/messaging.js";
import { renderPaymentConfirmView, renderPaymentView, renderProfileView } from "./js/profile.js";
import { CITY_COORDS, showToast } from "./js/utils.js";

if (!requireAuth()) {
  throw new Error("Redirecting to login");
}

const appMain = document.getElementById("appMain");
const state = {
  route: "discover",
  discoverMode: "near",
  radiusKm: "all",
  userCity: "Itahari",
  locationLoading: false,
  profiles: [],
  profileIndex: 0,
  revealedIds: {},
  activeMatch: null,
  paymentMethod: "esewa",
  promoCode: "",
  promoDiscount: 0,
  promoPerk: "",
  me: null,
  profile: null,
};

function updateHeaderBadge() {
  const btn = document.getElementById("headerVerifiedBtn");
  const txt = document.getElementById("headerVerifiedText");
  if (!btn || !txt || !state.me) return;
  txt.textContent = state.me.is_verified ? "Verified" : "Unverified";
  btn.classList.remove("verified", "premium");
  if (state.me.is_premium && state.me.is_verified) btn.classList.add("premium");
  else if (state.me.is_verified) btn.classList.add("verified");
}

async function navigate(route) {
  closeChatSocket();
  state.route = route;
  window.location.hash = route;
  document.querySelectorAll(".nav-item").forEach((btn) => {
    const activeRoute = (route === "payment" || route === "payment-confirm") ? "profile" : route;
    btn.classList.toggle("active", btn.dataset.route === activeRoute);
  });

  try {
    if (route === "discover") {
      await loadDiscovery(state);
      renderDiscoverView(appMain, state, discoverHandlers);
    } else if (route === "rooms") {
      appMain.innerHTML = `
        <div class="hero-card">
          <div class="hero-top"><div class="live-title"><span class="live-dot"></span> Live City Drops</div><span class="timer-pill">Weekly</span></div>
          <p class="hero-sub">Speed Rooms are scheduled by city and time zone for verified Nepali singles.</p>
        </div>
        <div class="room-card live"><div class="room-head"><div><div class="room-title">Eastern Nepal (Itahari &amp; Biratnagar)</div><div class="room-time">8:30 PM NPT</div></div><span class="status-chip live">Live</span></div><button type="button" class="primary-btn full" onclick="alert('Joined Speed Room queue!')">Join 5-Min Match</button></div>
        <div class="room-card"><div class="room-head"><div><div class="room-title">Kathmandu Evening Drop</div><div class="room-time">8:30 PM NPT</div></div><span class="status-chip">Drop</span></div></div>
      `;
    } else if (route === "matches") {
      await renderMatchesView(appMain, state, (match) => {
        state.activeMatch = match;
        navigate("chat");
      });
    } else if (route === "chat") {
      await renderChatView(appMain, state);
    } else if (route === "profile") {
      await renderProfileView(appMain, state, navigate);
    } else if (route === "payment") {
      renderPaymentView(appMain, state, navigate);
    } else if (route === "payment-confirm") {
      await renderPaymentConfirmView(appMain, state, navigate);
    }
  } catch (err) {
    showToast(err.message || "Could not load data");
  }
}

const discoverHandlers = {
  onModeChange: async (mode) => {
    state.discoverMode = mode;
    await loadDiscovery(state);
    renderDiscoverView(appMain, state, discoverHandlers);
  },
  onRadiusChange: async (r) => {
    state.radiusKm = r;
    await loadDiscovery(state);
    renderDiscoverView(appMain, state, discoverHandlers);
  },
  onCityChange: async (city) => {
    const coords = CITY_COORDS[city];
    if (!coords) return;
    state.userCity = city;
    await apiRequest("/api/profiles/me", {
      method: "PUT",
      body: JSON.stringify({ current_city: city, lat: coords.lat, lng: coords.lng }),
    });
    await loadDiscovery(state);
    showToast(`Showing people near ${city}`);
    renderDiscoverView(appMain, state, discoverHandlers);
  },
  onRequestGPS: () => {
    if (!navigator.geolocation) {
      showToast("Geolocation not supported");
      return;
    }
    state.locationLoading = true;
    renderDiscoverView(appMain, state, discoverHandlers);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        await apiRequest("/api/profiles/me", {
          method: "PUT",
          body: JSON.stringify({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
        });
        state.locationLoading = false;
        await loadDiscovery(state);
        showToast("GPS location updated ✓");
        renderDiscoverView(appMain, state, discoverHandlers);
      },
      () => {
        state.locationLoading = false;
        showToast("Location blocked — select a city manually");
        renderDiscoverView(appMain, state, discoverHandlers);
      }
    );
  },
  onSwipe: async (profile, action, openerText = null) => {
    try {
      await apiRequest("/api/likes", {
        method: "POST",
        body: JSON.stringify({ to_user_id: profile.id, action, opener_text: openerText }),
      });
      if (action === "pass") showToast(`Skipped ${profile.name.split(" ")[0]}`);
      else showToast(`Added ${profile.name.split(" ")[0]} to Likes (waiting for accept)`);
      state.profiles = state.profiles.filter((p) => p.id !== profile.id);
      renderDiscoverView(appMain, state, discoverHandlers);
    } catch (err) {
      showToast(err.message);
    }
  },
};

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.onclick = () => navigate(btn.dataset.route);
});

document.getElementById("closeFilterBtn")?.addEventListener("click", () => {
  document.getElementById("filterModalBackdrop").classList.add("hidden");
});
document.getElementById("applyFiltersBtn")?.addEventListener("click", async () => {
  document.getElementById("filterModalBackdrop").classList.add("hidden");
  await loadDiscovery(state);
  renderDiscoverView(appMain, state, discoverHandlers);
  showToast("Filters applied");
});

document.getElementById("obBackBtn")?.addEventListener("click", () => {
  document.getElementById("onboardingModalBackdrop").classList.add("hidden");
});
document.getElementById("obSaveProfileBtn")?.addEventListener("click", async () => {
  try {
    await apiRequest("/api/profiles/me", {
      method: "PUT",
      body: JSON.stringify({
        display_name: document.getElementById("obName").value.trim(),
        age: parseInt(document.getElementById("obAge").value, 10),
        gender: document.getElementById("obGender").value,
        current_city: document.getElementById("obCurrentCity").value.trim(),
        hometown: document.getElementById("obHometown").value.trim(),
      }),
    });
    const fileInput = document.getElementById("obPhotoFile");
    if (fileInput.files[0]) {
      const fd = new FormData();
      fd.append("slot_order", "0");
      fd.append("file", fileInput.files[0]);
      await apiRequest("/api/photos/upload", { method: "POST", body: fd });
    }
    document.getElementById("onboardingModalBackdrop").classList.add("hidden");
    showToast("Profile saved ✓");
    navigate("profile");
  } catch (err) {
    showToast(err.message);
  }
});

(async function init() {
  try {
    state.me = await fetchCurrentUser();
    updateHeaderBadge();
    const initialHash = window.location.hash.replace("#", "");
    const allowed = ["discover", "rooms", "matches", "chat", "profile", "payment", "payment-confirm"];
    navigate(allowed.includes(initialHash) ? initialHash : "discover");
  } catch {
    localStorage.removeItem("sathiline_access_token");
    localStorage.removeItem("sathiline_refresh_token");
    window.location.replace("./login.html");
  }
})();

let verifyStream = null;
let faceModelsLoaded = false;

const FACE_MODEL_URL = "https://justadudewhohacks.github.io/face-api.js/models";

function stopVerifyCamera() {
  if (verifyStream) {
    verifyStream.getTracks().forEach((t) => t.stop());
    verifyStream = null;
  }
  const video = document.getElementById("verifyVideo");
  const placeholder = document.getElementById("verifyPlaceholder");
  if (video) {
    video.srcObject = null;
    video.style.display = "none";
  }
  if (placeholder) placeholder.style.display = "block";
}

function setVerifyUIStatus(message, isVerified = false, isError = false) {
  const note = document.getElementById("verifyStatusNote");
  const pill = document.getElementById("verifyBadgePill");
  if (note) {
    note.textContent = message;
    note.style.color = isError ? "#ff6b81" : (isVerified ? "#34D399" : "#A0A0B0");
  }
  if (pill) {
    pill.textContent = isVerified ? "Verified ✓" : (isError ? "Failed" : "Ready");
    pill.style.background = isVerified ? "rgba(52,211,153,0.16)" : (isError ? "rgba(255,77,109,0.16)" : "rgba(255,255,255,0.08)");
    pill.style.color = isVerified ? "#34D399" : (isError ? "#ff6b81" : "#A0A0B0");
  }
}

async function ensureFaceModels() {
  if (faceModelsLoaded) return;
  if (typeof faceapi === "undefined") {
    throw new Error("Face verification library is still loading. Check internet and try again.");
  }
  setVerifyUIStatus("Loading face detection models...");
  await Promise.all([
    faceapi.nets.tinyFaceDetector.loadFromUri(FACE_MODEL_URL),
    faceapi.nets.faceLandmark68Net.loadFromUri(FACE_MODEL_URL),
    faceapi.nets.faceRecognitionNet.loadFromUri(FACE_MODEL_URL),
  ]);
  faceModelsLoaded = true;
}

document.getElementById("obBackBtn")?.addEventListener("click", stopVerifyCamera);

document.getElementById("startVerifyCamBtn")?.addEventListener("click", async () => {
  const video = document.getElementById("verifyVideo");
  const placeholder = document.getElementById("verifyPlaceholder");
  if (!navigator.mediaDevices?.getUserMedia) {
    setVerifyUIStatus("Camera API not available in this browser.", false, true);
    return;
  }
  try {
    stopVerifyCamera();
    verifyStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" }, audio: false });
    video.srcObject = verifyStream;
    video.style.display = "block";
    if (placeholder) placeholder.style.display = "none";
    setVerifyUIStatus("Camera ready. Look straight into the oval, then tap Capture & Verify.");
  } catch {
    setVerifyUIStatus("Camera permission denied. Allow camera access and try again.", false, true);
  }
});

document.getElementById("verifyProfileBtn")?.addEventListener("click", async () => {
  const btn = document.getElementById("verifyProfileBtn");
  const video = document.getElementById("verifyVideo");
  const canvas = document.getElementById("verifyCanvas");

  // 1. Block verification if camera is NOT live
  if (!verifyStream || !video || video.readyState < 2 || video.videoWidth === 0) {
    setVerifyUIStatus("Start the live camera first before capturing.", false, true);
    showToast("Click Start Camera first");
    return;
  }

  btn.disabled = true;
  try {
    // 2. Upload newly selected primary photo if any
    const fileInput = document.getElementById("obPhotoFile");
    if (fileInput?.files[0]) {
      const fd = new FormData();
      fd.append("slot_order", "0");
      fd.append("file", fileInput.files[0]);
      await apiRequest("/api/photos/upload", { method: "POST", body: fd });
    }

    // 3. Get the user's saved primary photo URL
    const profile = await apiRequest("/api/profiles/me");
    const primary = (profile.photos || [])[0];
    if (!primary || !primary.url) {
      throw new Error("Upload a primary profile photo first.");
    }

    // 4. Load face-api models and detect BOTH faces
    await ensureFaceModels();

    setVerifyUIStatus("Scanning live selfie...");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);

    const detectorOpts = new faceapi.TinyFaceDetectorOptions({ inputSize: 320, scoreThreshold: 0.5 });
    const selfieDet = await faceapi
      .detectSingleFace(canvas, detectorOpts)
      .withFaceLandmarks()
      .withFaceDescriptor();

    if (!selfieDet) {
      throw new Error("No face detected in the camera. Improve lighting and center your face.");
    }

    setVerifyUIStatus("Comparing selfie with your profile photo...");
    const refImg = new Image();
    refImg.crossOrigin = "anonymous";
    const apiBase = window.SATHILINE_API_BASE || "https://sathiline-api.onrender.com";
    refImg.src = primary.url.startsWith("http") ? primary.url : `${apiBase}${primary.url}`;
    await new Promise((resolve, reject) => {
      refImg.onload = resolve;
      refImg.onerror = () => reject(new Error("Could not load profile photo for comparison."));
    });

    const refDet = await faceapi
      .detectSingleFace(refImg, detectorOpts)
      .withFaceLandmarks()
      .withFaceDescriptor();

    if (!refDet) {
      throw new Error("No clear face found in your primary profile photo.");
    }

    const distance = faceapi.euclideanDistance(selfieDet.descriptor, refDet.descriptor);
    const score = Math.max(0, Math.min(100, Math.round((1 - distance) * 100)));

    if (score < 50) {
      throw new Error(`Face does not match your profile photo (score: ${score}%). Try again.`);
    }

    // 5. Submit real match score to backend
    const res = await apiRequest("/api/profiles/me/verify", {
      method: "POST",
      body: JSON.stringify({ face_match_score: score }),
    });

    state.me.is_verified = Boolean(res.is_verified);
    updateHeaderBadge();
    stopVerifyCamera();
    setVerifyUIStatus(`Verified! Face match score: ${score}%`, true);
    showToast(`Profile verified (${score}%) ✓`);
    setTimeout(() => {
      document.getElementById("onboardingModalBackdrop").classList.add("hidden");
      navigate("profile");
    }, 700);
  } catch (err) {
    setVerifyUIStatus(err.message || "Verification failed.", false, true);
    showToast(err.message || "Verification failed");
  } finally {
    btn.disabled = false;
  }
});
