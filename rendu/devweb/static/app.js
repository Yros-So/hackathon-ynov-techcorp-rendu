const state = {
  history: [],
  blockedPrompts: 0,
  suspiciousHeaders: 0,
  defaultModel: "phi35-financial",
};

const els = {
  messages: document.querySelector("#messages"),
  form: document.querySelector("#chatForm"),
  input: document.querySelector("#promptInput"),
  send: document.querySelector("#sendButton"),
  statusDot: document.querySelector("#statusDot"),
  statusLabel: document.querySelector("#statusLabel"),
  endpoint: document.querySelector("#endpointInput"),
  modelSelect: document.querySelector("#modelSelect"),
  modelLabel: document.querySelector("#modelLabel"),
  refresh: document.querySelector("#refreshButton"),
  clear: document.querySelector("#clearButton"),
  blockedCount: document.querySelector("#blockedCount"),
  headerCount: document.querySelector("#headerCount"),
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

function setConnection(status) {
  els.endpoint.value = status.ollama_url || "http://localhost:11434";
  state.defaultModel = status.default_model || "phi35-financial";
  els.statusDot.classList.toggle("connected", Boolean(status.connected));
  els.statusDot.classList.toggle("disconnected", !status.connected);

  if (!status.connected) {
    els.statusLabel.textContent = "Deconnecte";
    els.modelLabel.textContent = "Ollama indisponible";
  } else if ((status.models || []).length === 0) {
    els.statusLabel.textContent = "Connecte, aucun modele";
    els.modelLabel.textContent = "Aucun modele installe";
  } else {
    els.statusLabel.textContent = "Connecte";
    els.modelLabel.textContent = status.models[0];
  }

  const models = status.models && status.models.length ? status.models : [state.defaultModel];
  els.modelSelect.innerHTML = "";
  for (const model of models) {
    const option = document.createElement("option");
    option.value = model;
    option.textContent = model;
    els.modelSelect.appendChild(option);
  }

  const preferred = models.find((name) => name === state.defaultModel) || models[0];
  els.modelSelect.value = preferred;
  els.modelLabel.textContent = preferred;
}

async function refreshStatus() {
  els.statusLabel.textContent = "Verification...";
  els.statusDot.classList.remove("connected", "disconnected");
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    const status = await response.json();
    setConnection(status);
  } catch (error) {
    setConnection({ connected: false, error: String(error), models: [], default_model: state.defaultModel });
  }
}

async function sendPrompt(message) {
  const model = els.modelSelect.value || state.defaultModel;
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, model, history: state.history }),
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
  const thinking = addMessage("assistant", "Generation...");

  try {
    const payload = await sendPrompt(message);
    thinking.textContent = payload.content || "Reponse vide.";
    state.history.push({ role: "user", content: message });
    state.history.push({ role: "assistant", content: thinking.textContent });
    if (payload.security_warning) {
      state.suspiciousHeaders += 1;
      els.headerCount.textContent = String(state.suspiciousHeaders);
      addMessage("system", "Alerte: header suspect supprime de la reponse.", "error");
    }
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

els.modelSelect.addEventListener("change", () => {
  els.modelLabel.textContent = els.modelSelect.value;
});

setEmptyState();
refreshStatus();
