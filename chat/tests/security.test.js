import assert from "node:assert/strict";
import { readFile, stat } from "node:fs/promises";
import { test } from "node:test";

const FRONTEND_FILES = [
  new URL("../public/index.html", import.meta.url),
  new URL("../public/js/app.js", import.meta.url),
  new URL("../public/js/chat.js", import.meta.url),
  new URL("../public/js/cberino.js", import.meta.url),
];

test("frontend não contém atribuições de secrets conhecidas", async () => {
  const contents = await Promise.all(FRONTEND_FILES.map((file) => readFile(file, "utf8")));
  const frontend = contents.join("\n");
  const secretAssignment = /(OPENAI_API_KEY|N8N_API_KEY|SUPABASE_KEY|JWT_SECRET|N8N_CHAT_SECRET)\s*[:=]\s*[^\s]+/i;

  assert.doesNotMatch(frontend, secretAssignment);
  assert.doesNotMatch(frontend, /innerHTML\s*=/);
});

test("arquivo .env real não existe no projeto", async () => {
  const envFile = new URL("../.env", import.meta.url);

  await assert.rejects(stat(envFile), { code: "ENOENT" });
});
