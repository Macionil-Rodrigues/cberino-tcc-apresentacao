import assert from "node:assert/strict";
import { test } from "node:test";

class FakeClock {
  now = 0;
  nextId = 0;
  tasks = new Map();

  setTimeout = (callback, delay) => {
    const id = ++this.nextId;
    this.tasks.set(id, { at: this.now + delay, callback });
    return id;
  };

  clearTimeout = (id) => this.tasks.delete(id);

  advance(ms) {
    const target = this.now + ms;
    while (true) {
      const due = [...this.tasks].filter(([, task]) => task.at <= target)
        .sort((a, b) => a[1].at - b[1].at)[0];
      if (!due) break;
      const [id, task] = due;
      this.tasks.delete(id);
      this.now = task.at;
      task.callback();
    }
    this.now = target;
  }
}

function fakeElement() {
  const classes = new Set();
  const listeners = new Map();
  return {
    hidden: false,
    value: "",
    style: {},
    dataset: {},
    children: [],
    scrollHeight: 20,
    classList: {
      add: (...names) => names.forEach((name) => classes.add(name)),
      remove: (...names) => names.forEach((name) => classes.delete(name)),
      contains: (name) => classes.has(name),
      toggle(name, force) {
        const enabled = force ?? !classes.has(name);
        if (enabled) classes.add(name);
        else classes.delete(name);
        return enabled;
      },
    },
    addEventListener: (name, callback) => listeners.set(name, callback),
    emit: (name, event = {}) => listeners.get(name)?.(event),
    setAttribute() {},
    focus() {},
    scrollTo() {},
    append(...children) { this.children.push(...children); },
    querySelector: () => fakeElement(),
  };
}

test("Cberino pensa ao digitar, só faz joinha após responder e dorme após 1 minuto", async () => {
  const clock = new FakeClock();
  const elements = new Map();
  for (const selector of [
    "#chatPanel", "#chatLauncher", "#launcherCberinoImage", "#minimizeButton",
    "#closeButton", "#messageHistory", "#typingIndicator", "#messageForm",
    ".composer", "#messageInput", "#sendButton", "#formError",
    "#characterCount", "#cberinoImage", "#cberinoStateText",
  ]) elements.set(selector, fakeElement());
  elements.get("#chatPanel").hidden = true;
  let animationNow = 0;

  globalThis.window = {
    setTimeout: clock.setTimeout,
    clearTimeout: clock.clearTimeout,
    setInterval() {},
    requestAnimationFrame: (callback) => callback(animationNow += 1_000),
  };
  globalThis.document = {
    querySelector: (selector) => elements.get(selector),
    createElement: () => fakeElement(),
    createTextNode: (textContent) => ({ textContent }),
    addEventListener() {},
  };
  globalThis.Image = class {};
  globalThis.crypto = {
    randomUUID: () => "00000000-0000-4000-8000-000000000000",
  };
  const session = new Map();
  globalThis.sessionStorage = {
    getItem: (key) => session.get(key) || null,
    setItem: (key, value) => session.set(key, value),
  };

  let completeRequest;
  globalThis.fetch = () => new Promise((resolve) => { completeRequest = resolve; });

  await import("../public/js/app.js");
  const image = elements.get("#cberinoImage");
  const input = elements.get("#messageInput");

  elements.get("#chatLauncher").emit("click");
  clock.advance(120);
  assert.equal(image.src, "/assets/cberino/proud.png");

  clock.advance(59_879);
  assert.equal(image.src, "/assets/cberino/proud.png");
  clock.advance(121);
  assert.equal(image.src, "/assets/cberino/sleeping.png");

  input.value = "Olá, Cberino";
  input.emit("input");
  clock.advance(120);
  assert.equal(image.src, "/assets/cberino/confused.png");

  elements.get("#messageForm").emit("submit", { preventDefault() {} });
  clock.advance(120);
  assert.equal(image.src, "/assets/cberino/confused.png");
  assert.equal(elements.get("#typingIndicator").hidden, false);

  completeRequest({
    ok: true,
    json: async () => ({ message: "Resposta com fontes.", state: "success", sources: [] }),
  });
  for (let i = 0; i < 6; i += 1) await Promise.resolve();
  clock.advance(120);
  assert.equal(image.src, "/assets/cberino/success.png");
  assert.equal(elements.get("#typingIndicator").hidden, true);

  clock.advance(59_879);
  assert.equal(image.src, "/assets/cberino/success.png");
  clock.advance(121);
  assert.equal(image.src, "/assets/cberino/sleeping.png");
});
