const SERVER_URL = "http://localhost:5000";
const HEALTH_URL = SERVER_URL + "/health";
const RESTART_URL = SERVER_URL + "/restart";

const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const serverBtn = document.getElementById("serverBtn");
const serverLabel = document.getElementById("serverLabel");
const openBtn = document.getElementById("openBtn");

let serverOnline = false;
let working = false;

// --- Check server health ---
async function checkHealth() {
  statusDot.className = "status-dot checking";
  statusText.textContent = "Checking server...";

  try {
    const resp = await fetch(HEALTH_URL, { method: "GET", signal: AbortSignal.timeout(3000) });
    if (resp.ok) {
      setOnline(true);
    } else {
      setOnline(false);
    }
  } catch {
    setOnline(false);
  }
}

function setOnline(online) {
  serverOnline = online;
  if (online) {
    statusDot.className = "status-dot online";
    statusText.textContent = "Server running";
    serverBtn.className = "btn btn-server online";
    serverLabel.textContent = "Stop Server";
    serverBtn.disabled = false;
  } else {
    statusDot.className = "status-dot offline";
    statusText.textContent = "Server offline";
    serverBtn.className = "btn btn-server offline";
    serverLabel.textContent = "Start Server";
    serverBtn.disabled = false;
  }
}

function setWorking(text) {
  working = true;
  serverBtn.disabled = true;
  serverBtn.classList.add("working");
  serverLabel.textContent = text;
  statusDot.className = "status-dot checking";
  statusText.textContent = text;
}

// --- Server start/stop ---
serverBtn.addEventListener("click", async () => {
  if (working) return;

  if (serverOnline) {
    // Stop = restart the server process (it will go down, then come back)
    setWorking("Stopping...");
    try {
      await fetch(RESTART_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
        signal: AbortSignal.timeout(5000),
      });
    } catch {
      // Expected — server dies before responding
    }
    // Wait a moment, then check health
    setTimeout(async () => {
      working = false;
      await checkHealth();
    }, 3000);
  } else {
    // Server is offline — try to start it via native messaging
    setWorking("Starting...");
    try {
      await chrome.runtime.sendMessage({ action: "startServer" });
    } catch {
      // Fallback: nothing we can do from the extension alone
    }
    // Poll for server to come up
    let attempts = 0;
    const poll = setInterval(async () => {
      attempts++;
      try {
        const resp = await fetch(HEALTH_URL, { method: "GET", signal: AbortSignal.timeout(2000) });
        if (resp.ok) {
          clearInterval(poll);
          working = false;
          setOnline(true);
          return;
        }
      } catch {}
      if (attempts >= 20) {
        clearInterval(poll);
        working = false;
        setOnline(false);
        statusText.textContent = "Could not start server";
      }
    }, 2000);
  }
});

// --- Open UI ---
openBtn.addEventListener("click", () => {
  chrome.tabs.create({ url: SERVER_URL + "/" });
  window.close();
});

// --- Init ---
checkHealth();
