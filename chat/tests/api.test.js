import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { createAppServer } from "../server/app.js";
import { createChatResponse } from "../server/services/chatService.js";

let server;
let baseUrl;
const previousMode = process.env.CHAT_MODE;

before(async () => {
  process.env.CHAT_MODE = "mock";
  server = createAppServer({
    chatService: (payload) => createChatResponse(payload, { delayMs: 0 }),
    logger: () => {},
  });

  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const address = server.address();
  baseUrl = `http://127.0.0.1:${address.port}`;
});

after(async () => {
  await new Promise((resolve, reject) => {
    server.close((error) => error ? reject(error) : resolve());
  });
  if (previousMode === undefined) delete process.env.CHAT_MODE;
  else process.env.CHAT_MODE = previousMode;
});

async function postChat(payload) {
  return fetch(`${baseUrl}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

test("GET /health informa que o servidor está ativo", async () => {
  const response = await fetch(`${baseUrl}/health`);
  const body = await response.json();

  assert.equal(response.status, 200);
  assert.deepEqual(body, { status: "ok", chatAvailable: false });
});

test("GET / entrega a interface e cabeçalhos de segurança", async () => {
  const response = await fetch(`${baseUrl}/`);
  const body = await response.text();

  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-security-policy"), /default-src 'self'/);
  assert.equal(response.headers.get("x-content-type-options"), "nosniff");
  assert.match(body, /Cberino/);
});

test("POST /api/chat normaliza uma resposta mock válida", async () => {
  const response = await postChat({
    sessionId: "test-session_123",
    message: "O que é sensoriamento remoto?",
  });
  const body = await response.json();

  assert.equal(response.status, 200);
  assert.equal(body.state, "success");
  assert.deepEqual(body.sources, []);
  assert.match(body.message, /resposta simulada/i);
  assert.match(body.message, /RAG ainda não está ativa/i);
});

test("POST /api/chat rejeita payload inválido", async () => {
  const response = await postChat({ message: "Olá" });
  const body = await response.json();

  assert.equal(response.status, 400);
  assert.equal(body.error.code, "INVALID_SESSION_ID");
});

test("POST /api/chat rejeita mensagem vazia", async () => {
  const response = await postChat({
    sessionId: "test-session_123",
    message: "   ",
  });
  const body = await response.json();

  assert.equal(response.status, 400);
  assert.equal(body.error.code, "EMPTY_MESSAGE");
});

test("POST /api/chat rejeita JSON malformado", async () => {
  const response = await fetch(`${baseUrl}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: "{",
  });
  const body = await response.json();

  assert.equal(response.status, 400);
  assert.equal(body.error.code, "INVALID_JSON");
});

test("POST /api/chat expõe falha simulada sem inventar resposta", async () => {
  const response = await postChat({
    sessionId: "test-session_123",
    message: "[mock:erro]",
  });
  const body = await response.json();

  assert.equal(response.status, 500);
  assert.equal(body.error.code, "MOCK_ERROR");
});

test("POST /api/chat expõe timeout simulado", async () => {
  const response = await postChat({
    sessionId: "test-session_123",
    message: "[mock:timeout]",
  });
  const body = await response.json();

  assert.equal(response.status, 504);
  assert.equal(body.error.code, "MOCK_TIMEOUT");
});
