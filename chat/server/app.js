import { createReadStream } from "node:fs";
import { stat } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { randomUUID } from "node:crypto";
import { isIP } from "node:net";
import { createChatResponse } from "./services/chatService.js";
import { createPreviewLimiter } from "./services/previewLimiter.js";

const PUBLIC_DIRECTORY = fileURLToPath(new URL("../public", import.meta.url));
const MAX_BODY_BYTES = 16_384;
const MAX_MESSAGE_LENGTH = 2_000;

const MIME_TYPES = new Map([
  [".css", "text/css; charset=utf-8"],
  [".html", "text/html; charset=utf-8"],
  [".ico", "image/x-icon"],
  [".js", "text/javascript; charset=utf-8"],
  [".json", "application/json; charset=utf-8"],
  [".png", "image/png"],
  [".svg", "image/svg+xml"],
  [".webp", "image/webp"],
]);

class HttpError extends Error {
  constructor(message, code, statusCode) {
    super(message);
    this.name = "HttpError";
    this.code = code;
    this.statusCode = statusCode;
  }
}

function applySecurityHeaders(response) {
  response.setHeader("Content-Security-Policy", [
    "default-src 'self'",
    "base-uri 'self'",
    "connect-src 'self'",
    "font-src 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "img-src 'self' data:",
    "object-src 'none'",
    "script-src 'self'",
    "style-src 'self'",
  ].join("; "));
  response.setHeader("Permissions-Policy", "camera=(), geolocation=(), microphone=()");
  response.setHeader("Referrer-Policy", "no-referrer");
  response.setHeader("X-Content-Type-Options", "nosniff");
  response.setHeader("X-Frame-Options", "DENY");
}

function sendJson(response, statusCode, payload) {
  const body = JSON.stringify(payload);
  response.writeHead(statusCode, {
    "Cache-Control": "no-store",
    "Content-Length": Buffer.byteLength(body),
    "Content-Type": "application/json; charset=utf-8",
  });
  response.end(body);
}

function readJsonBody(request) {
  return new Promise((resolveBody, rejectBody) => {
    let body = "";
    let size = 0;
    let settled = false;

    request.setEncoding("utf8");
    request.on("data", (chunk) => {
      if (settled) return;

      size += Buffer.byteLength(chunk);
      if (size > MAX_BODY_BYTES) {
        settled = true;
        rejectBody(new HttpError("Payload muito grande.", "PAYLOAD_TOO_LARGE", 413));
        return;
      }

      body += chunk;
    });

    request.on("end", () => {
      if (settled) return;

      try {
        settled = true;
        resolveBody(JSON.parse(body || "{}"));
      } catch {
        settled = true;
        rejectBody(new HttpError("JSON inválido.", "INVALID_JSON", 400));
      }
    });

    request.on("error", () => {
      if (settled) return;
      settled = true;
      rejectBody(new HttpError("Falha ao ler a requisição.", "REQUEST_READ_ERROR", 400));
    });
  });
}

function validateChatPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new HttpError("Payload inválido.", "INVALID_PAYLOAD", 400);
  }

  if (
    typeof payload.sessionId !== "string" ||
    !/^[A-Za-z0-9_-]{8,128}$/.test(payload.sessionId)
  ) {
    throw new HttpError("sessionId inválido.", "INVALID_SESSION_ID", 400);
  }

  if (typeof payload.message !== "string") {
    throw new HttpError("Mensagem inválida.", "INVALID_MESSAGE", 400);
  }

  const message = payload.message.trim();
  if (!message) {
    throw new HttpError("A mensagem não pode estar vazia.", "EMPTY_MESSAGE", 400);
  }

  if (message.length > MAX_MESSAGE_LENGTH) {
    throw new HttpError(
      `A mensagem deve ter no máximo ${MAX_MESSAGE_LENGTH} caracteres.`,
      "MESSAGE_TOO_LONG",
      400,
    );
  }

  return {
    sessionId: payload.sessionId,
    message,
  };
}

async function serveStatic(request, response, pathname, publicDirectory) {
  let decodedPath;

  try {
    decodedPath = decodeURIComponent(pathname);
  } catch {
    throw new HttpError("Caminho inválido.", "INVALID_PATH", 400);
  }

  const relativePath = decodedPath === "/" ? "index.html" : decodedPath.slice(1);
  const root = resolve(publicDirectory);
  const filePath = resolve(root, relativePath);

  if (filePath !== root && !filePath.startsWith(`${root}${sep}`)) {
    throw new HttpError("Acesso negado.", "PATH_NOT_ALLOWED", 403);
  }

  let fileStats;
  try {
    fileStats = await stat(filePath);
  } catch {
    throw new HttpError("Recurso não encontrado.", "NOT_FOUND", 404);
  }

  if (!fileStats.isFile()) {
    throw new HttpError("Recurso não encontrado.", "NOT_FOUND", 404);
  }

  const extension = extname(filePath).toLowerCase();
  const cacheControl = [".ico", ".png", ".webp"].includes(extension)
    ? "public, max-age=3600"
    : "no-cache";

  response.writeHead(200, {
    "Cache-Control": cacheControl,
    "Content-Length": fileStats.size,
    "Content-Type": MIME_TYPES.get(extension) || "application/octet-stream",
  });

  if (request.method === "HEAD") {
    response.end();
    return;
  }

  await new Promise((resolveStream, rejectStream) => {
    const stream = createReadStream(filePath);
    stream.on("error", rejectStream);
    stream.on("end", resolveStream);
    stream.pipe(response);
  });
}

function normalizeError(error) {
  if (error && Number.isInteger(error.statusCode) && error.code) {
    return error;
  }

  return new HttpError("Erro interno do servidor.", "INTERNAL_ERROR", 500);
}

export function createRequestHandler(options = {}) {
  const chatService = options.chatService || createChatResponse;
  const logger = options.logger || console.log;
  const publicDirectory = options.publicDirectory || PUBLIC_DIRECTORY;
  const previewLimiter = options.previewLimiter || createPreviewLimiter();

  return async function requestHandler(request, response) {
    const startedAt = performance.now();
    const requestId = randomUUID();
    let statusCode = 500;
    let errorType;

    applySecurityHeaders(response);

    try {
      const url = new URL(request.url || "/", "http://localhost");

      if (request.method === "GET" && url.pathname === "/health") {
        statusCode = 200;
        sendJson(response, statusCode, {
          status: "ok",
          chatAvailable: (process.env.CHAT_MODE || "unavailable").toLowerCase() === "rag",
        });
        return;
      }

      if (request.method === "POST" && url.pathname === "/api/chat") {
        const contentType = request.headers["content-type"] || "";
        if (!contentType.toLowerCase().startsWith("application/json")) {
          throw new HttpError(
            "Content-Type deve ser application/json.",
            "INVALID_CONTENT_TYPE",
            415,
          );
        }

        const payload = validateChatPayload(await readJsonBody(request));
        const claimedIp = request.headers["x-real-ip"];
        const clientIp = typeof claimedIp === "string" && isIP(claimedIp) ? claimedIp : request.socket.remoteAddress || "unknown";
        const result = (process.env.CHAT_MODE || "unavailable").toLowerCase() === "rag"
          ? await previewLimiter.run(clientIp, () => chatService(payload))
          : await chatService(payload);
        statusCode = 200;
        sendJson(response, statusCode, result);
        return;
      }

      if ((request.method === "GET" || request.method === "HEAD") && url.pathname !== "/api/chat") {
        await serveStatic(request, response, url.pathname, publicDirectory);
        statusCode = 200;
        return;
      }

      throw new HttpError("Rota não encontrada.", "NOT_FOUND", 404);
    } catch (caughtError) {
      const error = normalizeError(caughtError);
      statusCode = error.statusCode;
      errorType = error.code;

      if (!response.headersSent) {
        sendJson(response, statusCode, {
          error: {
            code: error.code,
            message: error.message,
          },
          requestId,
        });
      } else if (!response.writableEnded) {
        response.destroy();
      }
    } finally {
      logger(JSON.stringify({
        timestamp: new Date().toISOString(),
        requestId,
        status: statusCode,
        durationMs: Math.round(performance.now() - startedAt),
        ...(errorType ? { errorType } : {}),
      }));
    }
  };
}

export function createAppServer(options = {}) {
  return createServer(createRequestHandler(options));
}
