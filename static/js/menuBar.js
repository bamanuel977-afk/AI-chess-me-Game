import { initWizardChess } from "./wizardChessEngine.js";

let pythonSessionId = null;

async function ensurePythonSession(playMode = "both", playerColor = "both") {
  const badge = document.getElementById("backend-status-badge");
  try {
    const res = await fetch("/api/game/new", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ playMode, playerColor }),
    });
    if (res.ok) {
      const data = await res.json();
      pythonSessionId = data.state?.sessionId || null;
      if (badge) {
        badge.textContent = "Python API ●";
        badge.title = `Python Backend Active (Session: ${pythonSessionId})`;
      }
      return pythonSessionId;
    }
  } catch (err) {
    if (badge) badge.textContent = "Local Mode";
  }
  return null;
}

window.__wizardPythonBridge = {
  getSessionId: () => pythonSessionId,

  async syncMode(playMode = "both", playerColor = "both") {
    if (!pythonSessionId) {
      await ensurePythonSession(playMode, playerColor);
      return;
    }
    try {
      const res = await fetch(`/api/game/${pythonSessionId}/mode`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ playMode, playerColor }),
      });
      if (!res.ok) {
        await ensurePythonSession(playMode, playerColor);
      }
    } catch (e) {}
  },

  async syncReset(playerColor = "both", playMode = "both") {
    if (!pythonSessionId) {
      await ensurePythonSession(playMode, playerColor);
      return;
    }
    try {
      const res = await fetch(`/api/game/${pythonSessionId}/reset`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ playMode, playerColor }),
      });
      if (!res.ok) {
        await ensurePythonSession(playMode, playerColor);
      }
    } catch (e) {}
  },

  async syncMove(fromR, fromC, toR, toC, promotion = "queen") {
    if (!pythonSessionId) return;
    try {
      await fetch(`/api/game/${pythonSessionId}/move`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fromR, fromC, toR, toC, promotion }),
      });
    } catch (e) {}
  },

  async requestAIMove() {
    if (!pythonSessionId) return null;
    try {
      const res = await fetch(`/api/game/${pythonSessionId}/ai-move`, {
        method: "POST",
      });
      if (!res.ok) return null;
      const data = await res.json();
      return data.ok && data.move ? data.move : null;
    } catch (e) {
      return null;
    }
  },
};

function setupMenuBar() {
  const menuItems = Array.from(document.querySelectorAll(".menubar-item"));
  const mobileBtn = document.getElementById("btn-mobile-controls");
  const hudRight = document.getElementById("hud-right");
  const backdrop = document.getElementById("mobile-sheet-backdrop");
  const closeBtn = document.getElementById("btn-mobile-sheet-close");
  const handleWrap = document.getElementById("mobile-sheet-handle-wrap");
  const restoreUiBtn = document.getElementById("btn-mobile-show-ui");
  const activeCamTag = document.getElementById("active-cam-tag");

  function closeAllDropdowns() {
    menuItems.forEach((item) => {
      item.classList.remove("open");
      item
        .querySelector(".menubar-trigger")
        ?.setAttribute("aria-expanded", "false");
    });
  }

  function setMobileSheet(open) {
    hudRight?.classList.toggle("mobile-sheet-open", open);
    backdrop?.classList.toggle("open", open);
    mobileBtn?.classList.toggle("active", open);
    if (mobileBtn) {
      mobileBtn.setAttribute("aria-expanded", String(open));
      mobileBtn.textContent = open ? "Close" : "Menu ☰";
    }
  }

  menuItems.forEach((item) => {
    const trigger = item.querySelector(".menubar-trigger");
    trigger?.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = !item.classList.contains("open");
      closeAllDropdowns();
      if (willOpen) {
        item.classList.add("open");
        trigger.setAttribute("aria-expanded", "true");
      }
    });
  });

  document
    .querySelectorAll(".menu-action-btn, .nav-mode-btn")
    .forEach((btn) => {
      btn.addEventListener("click", () => {
        closeAllDropdowns();
        setMobileSheet(false);
      });
    });

  document.querySelectorAll(".menu-cam-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (activeCamTag) activeCamTag.textContent = btn.textContent.trim();
    });
  });

  mobileBtn?.addEventListener("click", () => {
    const isOpen = hudRight?.classList.contains("mobile-sheet-open");
    setMobileSheet(!isOpen);
  });
  backdrop?.addEventListener("click", () => setMobileSheet(false));
  closeBtn?.addEventListener("click", () => setMobileSheet(false));
  handleWrap?.addEventListener("click", () => setMobileSheet(false));

  restoreUiBtn?.addEventListener("click", () => {
    if (window.wizardChess?.toggleUI) {
      window.wizardChess.toggleUI(false);
    } else {
      document.body.classList.remove("cinematic-ui-hidden");
      const btnHide = document.getElementById("btn-hide-ui");
      if (btnHide) btnHide.textContent = "Hide UI [H]";
    }
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".menubar-item")) closeAllDropdowns();
  });
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeAllDropdowns();
      setMobileSheet(false);
    }
  });
  window.addEventListener("resize", () => {
    if (window.innerWidth > 768) setMobileSheet(false);
  });
}

let appBooted = false;
function bootWizardChessApp() {
  if (appBooted) return;
  appBooted = true;
  window.__wizardChessBooted = true;

  setupMenuBar();

  const params = new URLSearchParams(window.location.search);
  const urlSide = params.get("side");
  const initMode =
    urlSide === "w" ||
    urlSide === "white" ||
    urlSide === "b" ||
    urlSide === "black"
      ? "single"
      : "both";
  const initColor =
    initMode === "single"
      ? urlSide === "b" || urlSide === "black"
        ? "b"
        : "w"
      : "both";

  // Initialize Python backend session non-blocking while 3D engine boots immediately
  ensurePythonSession(initMode, initColor);
  initWizardChess();
}

// ES modules are deferred and often finish loading AFTER DOMContentLoaded has already fired!
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bootWizardChessApp, {
    once: true,
  });
} else {
  bootWizardChessApp();
}
