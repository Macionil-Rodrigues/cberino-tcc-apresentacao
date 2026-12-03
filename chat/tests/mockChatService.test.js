import assert from "node:assert/strict";
import { test } from "node:test";
import { mockChatService } from "../server/services/mockChatService.js";

test("mock identifica a resposta e mantém fontes vazias", async () => {
  const result = await mockChatService({
    message: "Explique o Cerrado.",
    delayMs: 0,
  });

  assert.equal(result.state, "success");
  assert.deepEqual(result.sources, []);
  assert.match(result.message, /simulada/i);
  assert.match(result.message, /nenhuma fonte foi consultada/i);
});

test("mock limita o trecho repetido de mensagens longas", async () => {
  const result = await mockChatService({
    message: "a".repeat(500),
    delayMs: 0,
  });

  assert.ok(result.message.length < 500);
  assert.match(result.message, /\.\.\./);
});
