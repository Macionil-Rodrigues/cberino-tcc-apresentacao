import assert from "node:assert/strict";
import { createServer } from "node:http";
import { test } from "node:test";
import { createChatResponse, sanitizeAssistantMessage } from "../server/services/chatService.js";

test("remove identificadores técnicos do texto sem remover as fontes estruturadas", () => {
  assert.equal(
    sanitizeAssistantMessage("Gramíneas são frequentes (EVIDENCE_ID: 01a14211-8ed7-7c0b-93f7-6a9756564781)."),
    "Gramíneas são frequentes.",
  );
});

test("o modo de publicação não inventa resposta sem RAG", async () => {
  const oldMode = process.env.CHAT_MODE;
  process.env.CHAT_MODE = "unavailable";
  try {
    await assert.rejects(
      createChatResponse({ message: "O que é o Cerrado?" }),
      (error) => error.code === "CHAT_UNAVAILABLE" && error.statusCode === 503,
    );
  } finally {
    if (oldMode === undefined) delete process.env.CHAT_MODE;
    else process.env.CHAT_MODE = oldMode;
  }
});

test("adaptador RAG envia segredo só no servidor e preserva fontes", async () => {
  let received;
  const ragServer = createServer(async (request, response) => {
    let body = "";
    for await (const chunk of request) body += chunk;
    received = { header: request.headers["x-cberino-token"], body: JSON.parse(body) };
    response.writeHead(200, { "Content-Type": "application/json" });
    response.end(JSON.stringify({
      ok: true,
      data: {
        answer: "O Cerrado é um bioma brasileiro (EVIDENCE_ID: e-123456).",
        citations: [{ evidenceId: "e-1", title: "Livro A", pdfPage: 12, sourceType: "TEXT", pdfUrl: "https://example.edu/livro-a.pdf", imageReference: "/files/archive/private.png" }],
        limitations: [],
      },
    }));
  });
  await new Promise((resolve) => ragServer.listen(0, "127.0.0.1", resolve));
  const old = { mode: process.env.CHAT_MODE, url: process.env.N8N_CHAT_URL, secret: process.env.N8N_CHAT_SECRET };
  try {
    process.env.CHAT_MODE = "rag";
    process.env.N8N_CHAT_URL = `http://127.0.0.1:${ragServer.address().port}/rag/v1/query`;
    process.env.N8N_CHAT_SECRET = "test-only-secret";
    const result = await createChatResponse({ message: "O que é o Cerrado?", sessionId: "session-test-123" });
    assert.equal(received.header, "test-only-secret");
    assert.equal(received.body.question, "O que é o Cerrado?");
    assert.equal(received.body.sessionId, "session-test-123");
    assert.match(received.body.turnId, /^[0-9a-f-]{36}$/);
    assert.equal(received.body.topK, 6);
    assert.equal(result.message, "O Cerrado é um bioma brasileiro.");
    assert.equal(result.sources[0].evidenceId, "e-1");
    assert.equal(result.sources[0].pdfPage, 12);
    assert.equal(result.sources[0].pdfUrl, "https://example.edu/livro-a.pdf");
    assert.equal(JSON.stringify(result).includes("/files/archive/"), false);
  } finally {
    for (const [key, value] of [["CHAT_MODE", old.mode], ["N8N_CHAT_URL", old.url], ["N8N_CHAT_SECRET", old.secret]]) {
      if (value === undefined) delete process.env[key];
      else process.env[key] = value;
    }
    await new Promise((resolve) => ragServer.close(resolve));
  }
});
