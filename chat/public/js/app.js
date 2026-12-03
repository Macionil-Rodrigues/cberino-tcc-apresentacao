import {
  createCberinoController,
  getCberinoState,
  getNextLauncherCberinoState,
  preloadCoreCberinoStates,
} from "./cberino.js";
import {
  appendMessage,
  appendTypewriterMessage,
  requestChat,
  setTypingIndicator,
} from "./chat.js";

const MAX_MESSAGE_LENGTH = 2_000;
const SLEEPING_AFTER_MS = 60_000;
const SESSION_STORAGE_KEY = "cberino-session-id";
const LAUNCHER_STATE_STORAGE_KEY = "cberino-launcher-state";

const elements = {
  panel: document.querySelector("#chatPanel"),
  launcher: document.querySelector("#chatLauncher"),
  launcherImage: document.querySelector("#launcherCberinoImage"),
  minimizeButton: document.querySelector("#minimizeButton"),
  closeButton: document.querySelector("#closeButton"),
  messageHistory: document.querySelector("#messageHistory"),
  typingIndicator: document.querySelector("#typingIndicator"),
  form: document.querySelector("#messageForm"),
  composer: document.querySelector(".composer"),
  input: document.querySelector("#messageInput"),
  sendButton: document.querySelector("#sendButton"),
  formError: document.querySelector("#formError"),
  characterCount: document.querySelector("#characterCount"),
  cberinoImage: document.querySelector("#cberinoImage"),
  cberinoStateText: document.querySelector("#cberinoStateText"),
};

const cberino = createCberinoController(
  elements.cberinoImage,
  elements.cberinoStateText,
);

let isBusy = false;
let inactivityTimer;

function generateSessionId() {
  if (typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }

  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function getSessionId() {
  try {
    const existing = sessionStorage.getItem(SESSION_STORAGE_KEY);
    if (existing) return existing;

    const created = generateSessionId();
    sessionStorage.setItem(SESSION_STORAGE_KEY, created);
    return created;
  } catch {
    return generateSessionId();
  }
}

const sessionId = getSessionId();

function advanceLauncherAvatar() {
  let currentState = "";

  try {
    currentState = sessionStorage.getItem(LAUNCHER_STATE_STORAGE_KEY) || "";
  } catch {
    currentState = elements.launcherImage.dataset.state || "";
  }

  const nextStateName = getNextLauncherCberinoState(currentState);
  elements.launcherImage.src = getCberinoState(nextStateName).asset;
  elements.launcherImage.dataset.state = nextStateName;

  try {
    sessionStorage.setItem(LAUNCHER_STATE_STORAGE_KEY, nextStateName);
  } catch {
    // Keep the selected image in memory when storage is unavailable.
  }
}

function setFormError(message = "") {
  elements.formError.textContent = message;
  elements.formError.hidden = !message;
  elements.composer.classList.toggle("has-error", Boolean(message));
  elements.input.setAttribute("aria-invalid", String(Boolean(message)));
}

function resizeInput() {
  elements.input.style.height = "auto";
  elements.input.style.height = `${Math.min(elements.input.scrollHeight, 120)}px`;
}

function updateCharacterCount() {
  elements.characterCount.textContent = `${elements.input.value.length}/${MAX_MESSAGE_LENGTH}`;
}

function resetInactivityTimer() {
  window.clearTimeout(inactivityTimer);

  if (!isBusy && !elements.panel.hidden && !elements.panel.classList.contains("is-minimized")) {
    inactivityTimer = window.setTimeout(() => {
      cberino.setCberinoState("sleeping");
    }, SLEEPING_AFTER_MS);
  }
}

function registerActivity() {
  resetInactivityTimer();
}

function setBusy(nextBusyState) {
  isBusy = nextBusyState;
  elements.input.disabled = nextBusyState;
  elements.sendButton.disabled = nextBusyState;
  elements.form.setAttribute("aria-busy", String(nextBusyState));
  setTypingIndicator(elements.typingIndicator, nextBusyState);
  resetInactivityTimer();
}

function getFriendlyError(code) {
  if (code === "CLIENT_TIMEOUT") {
    return "A resposta demorou além do limite. Tente novamente.";
  }

  if (code === "CHAT_DAILY_LIMIT") {
    return "A prévia atingiu o limite de hoje. Você poderá perguntar novamente amanhã.";
  }

  if (code === "CHAT_RATE_LIMIT") {
    return "Você atingiu o limite de perguntas da prévia. Tente novamente em até uma hora.";
  }

  if (code === "CHAT_BUSY") {
    return "O Cberino está atendendo outras perguntas. Aguarde um momento e tente novamente.";
  }

  return "A conversa está temporariamente indisponível. Tente novamente mais tarde.";
}

async function submitMessage() {
  const message = elements.input.value.trim();

  if (!message) {
    setFormError("Digite uma mensagem antes de enviar.");
    elements.input.focus();
    return;
  }

  if (message.length > MAX_MESSAGE_LENGTH) {
    setFormError(`Use no máximo ${MAX_MESSAGE_LENGTH} caracteres.`);
    elements.input.focus();
    return;
  }

  setFormError();
  appendMessage(elements.messageHistory, { role: "user", message });
  elements.input.value = "";
  updateCharacterCount();
  resizeInput();
  cberino.setCberinoState("thinking");
  setBusy(true);

  try {
    const response = await requestChat({ sessionId, message });
    setTypingIndicator(elements.typingIndicator, false);
    await appendTypewriterMessage(elements.messageHistory, {
      message: response.message,
      sources: response.sources,
    });
    cberino.setCberinoState(response.state === "success" ? "success" : "idle");
  } catch (error) {
    appendMessage(elements.messageHistory, {
      role: "assistant",
      message: getFriendlyError(error.code),
      variant: "error",
    });
    cberino.setCberinoState("sad");
  } finally {
    setBusy(false);
    elements.input.focus();
  }
}

function minimizeChat() {
  const isMinimized = elements.panel.classList.toggle("is-minimized");
  elements.minimizeButton.setAttribute("aria-expanded", String(!isMinimized));
  elements.minimizeButton.setAttribute(
    "aria-label",
    isMinimized ? "Restaurar conversa" : "Minimizar conversa",
  );
  elements.minimizeButton.title = isMinimized ? "Restaurar" : "Minimizar";
  elements.minimizeButton.querySelector("span").textContent = isMinimized ? "□" : "−";

  if (!isMinimized) {
    cberino.setCberinoState(elements.input.value.trim() ? "thinking" : "idle");
    window.setTimeout(() => elements.input.focus(), 220);
  }

  resetInactivityTimer();
}

function closeChat(event) {
  event?.preventDefault();
  event?.stopPropagation();
  advanceLauncherAvatar();
  cberino.setCberinoState("goodbye");
  window.clearTimeout(inactivityTimer);
  elements.panel.classList.remove("is-closing", "is-minimized", "is-opening");
  elements.panel.hidden = true;
  elements.panel.style.display = "none";
  elements.launcher.hidden = false;
  elements.launcher.style.display = "grid";
  elements.launcher.setAttribute("aria-expanded", "false");
  elements.launcher.focus();
}

function openChat() {
  elements.launcher.hidden = true;
  elements.launcher.style.display = "";
  elements.panel.hidden = false;
  elements.panel.style.display = "grid";
  elements.panel.classList.add("is-opening");
  elements.minimizeButton.setAttribute("aria-expanded", "true");
  elements.minimizeButton.setAttribute("aria-label", "Minimizar conversa");
  elements.minimizeButton.title = "Minimizar";
  elements.minimizeButton.querySelector("span").textContent = "−";
  elements.launcher.setAttribute("aria-expanded", "true");
  cberino.setCberinoState(elements.input.value.trim() ? "thinking" : "idle");

  window.requestAnimationFrame(() => {
    elements.panel.classList.remove("is-opening");
    window.setTimeout(() => elements.input.focus(), 190);
  });

  resetInactivityTimer();
}

elements.form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!isBusy) submitMessage();
});

elements.input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    if (!isBusy) submitMessage();
  }
});

elements.input.addEventListener("input", () => {
  setFormError();
  updateCharacterCount();
  resizeInput();
  if (!isBusy) {
    const nextState = elements.input.value.trim() ? "thinking" : "idle";
    if (cberino.getStateName() !== nextState) {
      cberino.setCberinoState(nextState);
    }
  }
  registerActivity();
});

elements.minimizeButton.addEventListener("click", minimizeChat);
elements.closeButton.addEventListener("click", closeChat);
elements.launcher.addEventListener("click", openChat);

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !elements.panel.hidden) {
    closeChat();
  }
});

elements.panel.addEventListener("pointerdown", registerActivity);

preloadCoreCberinoStates();
advanceLauncherAvatar();
window.setInterval(advanceLauncherAvatar, 60_000);
cberino.setCberinoState("idle");
updateCharacterCount();
resizeInput();
resetInactivityTimer();
