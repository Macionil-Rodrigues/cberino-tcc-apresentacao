import { MockChatError, mockChatService } from "./mockChatService.js";
import { readFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

const MOCK_SCENARIOS = new Map([
  ["[mock:erro]", "error"],
  ["[mock:timeout]", "timeout"],
]);

export class ChatServiceError extends Error {
  constructor(message, code, statusCode) {
    super(message);
    this.name = "ChatServiceError";
    this.code = code;
    this.statusCode = statusCode;
  }
}

function publicPdfUrl(value) {
  if (typeof value !== "string") return null;
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password) return null;
    return url.toString();
  } catch {
    return null;
  }
}

export function sanitizeAssistantMessage(value) {
  return String(value ?? "")
    .replace(
      /[ \t]*(?:\(|\[|\{)?[ \t]*(?:\*\*|`)?EVIDENCE[ _-]*ID(?:\*\*|`)?[ \t]*:[ \t]*(?:`)?[A-Za-z0-9][A-Za-z0-9_-]{2,127}(?:`)?[ \t]*(?:\)|\]|\})?/gi,
      "",
    )
    .replace(/[ \t]+([,.;:!?])/g, "$1")
    .replace(/[ \t]{2,}/g, " ")
    .trim();
}

export async function createChatResponse({ message, sessionId }, options = {}) {
  const mode = (process.env.CHAT_MODE || "unavailable").toLowerCase();

  if (mode === "rag") {
    const endpoint = process.env.N8N_CHAT_URL;
    let secret = process.env.N8N_CHAT_SECRET;
    if (process.env.N8N_CHAT_SECRET_FILE) {
      try {
        secret = (await readFile(process.env.N8N_CHAT_SECRET_FILE, "utf8")).trim();
      } catch {
        throw new ChatServiceError("A conversa está temporariamente indisponível.", "CHAT_UNAVAILABLE", 503);
      }
    }
    const authHeader = process.env.N8N_CHAT_AUTH_HEADER || "x-cberino-token";
    if (!endpoint || !secret || !/^[A-Za-z0-9-]+$/.test(authHeader)) {
      throw new ChatServiceError("A conversa está temporariamente indisponível.", "CHAT_UNAVAILABLE", 503);
    }

    let response;
    try {
      response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json", [authHeader]: secret },
        body: JSON.stringify({
          question: message,
          topK: 6,
          ...(sessionId ? { sessionId, turnId: randomUUID() } : {}),
        }),
        signal: AbortSignal.timeout(40_000),
      });
    } catch {
      throw new ChatServiceError("A conversa está temporariamente indisponível.", "CHAT_UNAVAILABLE", 503);
    }

    if (!response.ok) {
      throw new ChatServiceError("A conversa está temporariamente indisponível.", "CHAT_UNAVAILABLE", 503);
    }

    let payload;
    try {
      payload = await response.json();
    } catch {
      throw new ChatServiceError("A conversa está temporariamente indisponível.", "CHAT_UNAVAILABLE", 503);
    }

    const data = payload?.data;
    if (payload?.ok !== true || typeof data?.answer !== "string" || !Array.isArray(data?.citations)) {
      throw new ChatServiceError("A conversa está temporariamente indisponível.", "CHAT_UNAVAILABLE", 503);
    }
    return {
      message: sanitizeAssistantMessage(data.answer),
      state: "success",
      sources: data.citations.map((source) => ({
        evidenceId: source.evidenceId,
        title: source.title,
        edition: source.edition,
        chapterTitle: source.chapterTitle,
        sectionTitle: source.sectionTitle,
        tableCaption: source.tableCaption,
        pdfPage: source.pdfPage,
        printedPage: source.printedPage,
        sourceType: source.sourceType,
        origin: source.origin,
        pdfUrl: publicPdfUrl(source.pdfUrl),
      })),
      limitations: Array.isArray(data.limitations) ? data.limitations : [],
    };
  }

  if (mode === "unavailable") {
    throw new ChatServiceError("A conversa está temporariamente indisponível.", "CHAT_UNAVAILABLE", 503);
  }

  if (mode !== "mock") {
    throw new ChatServiceError(
      "O modo de chat configurado ainda não está disponível.",
      "CHAT_MODE_UNAVAILABLE",
      503,
    );
  }

  const scenario = MOCK_SCENARIOS.get(message.toLowerCase()) || "success";

  try {
    return await mockChatService({
      message,
      scenario,
      delayMs: options.delayMs,
    });
  } catch (error) {
    if (error instanceof MockChatError) {
      throw error;
    }

    throw new ChatServiceError(
      "O serviço local não conseguiu produzir uma resposta.",
      "CHAT_SERVICE_FAILURE",
      500,
    );
  }
}
