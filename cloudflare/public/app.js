const state = {
  history: [],
  blockedPrompts: 0,
  model: "Cloudflare Workers AI",
};

const els = {
  messages: document.querySelector("#messages"),
  form: document.querySelector("#chatForm"),
  input: document.querySelector("#promptInput"),
  send: document.querySelector("#sendButton"),
  statusDot: document.querySelector("#statusDot"),
  statusLabel: document.querySelector("#statusLabel"),
  modelInput: document.querySelector("#modelInput"),
  modelLabel: document.querySelector("#modelLabel"),
  refresh: document.querySelector("#refreshButton"),
  clear: document.querySelector("#clearButton"),
  blockedCount: document.querySelector("#blockedCount"),
};

function setEmptyState() {
  if (state.history.length > 0) return;
  els.messages.innerHTML = '<div class="empty-state">Conversation prete.</div>';
}

function clearEmptyState() {
  const empty = els.messages.querySelector(".empty-state");
  if (empty) empty.remove();
}

function addMessage(role, content, extraClass = "") {
  clearEmptyState();
  const bubble = document.createElement("div");
  bubble.className = `message ${role} ${extraClass}`.trim();
  bubble.textContent = content;
  els.messages.appendChild(bubble);
  els.messages.scrollTop = els.messages.scrollHeight;
  return bubble;
}

async function refreshStatus() {
  els.statusLabel.textContent = "Verification...";
  els.statusDot.classList.remove("connected", "disconnected");
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    const status = await response.json();
    state.model = status.default_model || "Cloudflare Workers AI";
    els.modelInput.value = state.model;
    els.modelLabel.textContent = state.model;
    els.statusLabel.textContent = status.connected ? "Connecte" : "Deconnecte";
    els.statusDot.classList.toggle("connected", Boolean(status.connected));
    els.statusDot.classList.toggle("disconnected", !status.connected);
  } catch (error) {
    els.statusLabel.textContent = "Deconnecte";
    els.modelLabel.textContent = "Modele indisponible";
    els.statusDot.classList.add("disconnected");
  }
}

async function sendPrompt(message) {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history: state.history }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload.error || `Erreur HTTP ${response.status}`);
    error.payload = payload;
    throw error;
  }
  return payload;
}

els.form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = els.input.value.trim();
  if (!message) return;

  els.input.value = "";
  els.send.disabled = true;
  addMessage("user", message);
  const thinking = addMessage("assistant", "Generation cloud...");

  try {
    const payload = await sendPrompt(message);
    thinking.textContent = payload.content || "Reponse vide.";
    state.history.push({ role: "user", content: message });
    state.history.push({ role: "assistant", content: thinking.textContent });
  } catch (error) {
    thinking.remove();
    if (error.payload && error.payload.security_event === "known_backdoor_trigger") {
      state.blockedPrompts += 1;
      els.blockedCount.textContent = String(state.blockedPrompts);
      addMessage("system", "Prompt bloque: trigger compromis detecte.", "error");
    } else {
      addMessage("system", error.message || "Erreur inconnue.", "error");
    }
  } finally {
    els.send.disabled = false;
    els.input.focus();
  }
});

els.refresh.addEventListener("click", refreshStatus);
els.clear.addEventListener("click", () => {
  state.history = [];
  els.messages.innerHTML = "";
  setEmptyState();
  els.input.focus();
});

setEmptyState();
refreshStatus();
