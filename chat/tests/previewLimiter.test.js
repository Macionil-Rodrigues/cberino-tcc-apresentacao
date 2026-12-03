import assert from "node:assert/strict";
import { test } from "node:test";
import { createPreviewLimiter } from "../server/services/previewLimiter.js";

test("limites padrão permitem 50 perguntas por visitante e 500 no total por dia", async () => {
  const limiter = createPreviewLimiter();
  for (let index = 0; index < 500; index += 1) {
    assert.equal(await limiter.run(`192.0.2.${Math.floor(index / 50) + 1}`, async () => true), true);
  }
  await assert.rejects(
    limiter.run("192.0.2.11", async () => true),
    (error) => error.code === "CHAT_DAILY_LIMIT" && error.statusCode === 429,
  );

  const perVisitor = createPreviewLimiter();
  for (let index = 0; index < 50; index += 1) {
    await perVisitor.run("192.0.2.1", async () => true);
  }
  await assert.rejects(
    perVisitor.run("192.0.2.1", async () => true),
    (error) => error.code === "CHAT_RATE_LIMIT" && error.statusCode === 429,
  );
});

test("prévia limita chamadas por visitante e reinicia a janela após uma hora", async () => {
  let time = 0;
  let calls = 0;
  const limiter = createPreviewLimiter({ now: () => time, perIpLimit: 2, dailyLimit: 5 });
  const call = () => limiter.run("192.0.2.1", async () => ++calls);
  await call();
  await call();
  await assert.rejects(call(), (error) => error.code === "CHAT_RATE_LIMIT" && error.statusCode === 429);
  assert.equal(calls, 2);
  time += 60 * 60 * 1000;
  await call();
  assert.equal(calls, 3);
});

test("prévia aplica teto diário compartilhado e libera no dia seguinte", async () => {
  let time = 0;
  const limiter = createPreviewLimiter({ now: () => time, perIpLimit: 5, dailyLimit: 2 });
  await limiter.run("192.0.2.1", async () => true);
  await limiter.run("192.0.2.2", async () => true);
  await assert.rejects(limiter.run("192.0.2.3", async () => true), (error) => error.code === "CHAT_DAILY_LIMIT");
  time += 24 * 60 * 60 * 1000;
  assert.equal(await limiter.run("192.0.2.3", async () => true), true);
});

test("prévia limita simultaneidade e libera vaga depois de falha", async () => {
  const limiter = createPreviewLimiter({ concurrentLimit: 1 });
  let release;
  const pending = limiter.run("192.0.2.1", () => new Promise((_, reject) => { release = reject; }));
  await assert.rejects(limiter.run("192.0.2.2", async () => true), (error) => error.code === "CHAT_BUSY");
  release(new Error("Falha temporária"));
  await assert.rejects(pending, /Falha temporária/);
  assert.equal(await limiter.run("192.0.2.2", async () => true), true);
});
