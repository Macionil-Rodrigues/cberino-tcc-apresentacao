const DEFAULT_DELAY_MS = 650;
const MAX_DELAY_MS = 5_000;

export class MockChatError extends Error {
  constructor(message, code, statusCode) {
    super(message);
    this.name = "MockChatError";
    this.code = code;
    this.statusCode = statusCode;
  }
}

function getDelayMs(override) {
  const rawValue = override ?? process.env.MOCK_DELAY_MS ?? DEFAULT_DELAY_MS;
  const parsed = Number.parseInt(rawValue, 10);

  if (!Number.isFinite(parsed)) {
    return DEFAULT_DELAY_MS;
  }

  return Math.min(Math.max(parsed, 0), MAX_DELAY_MS);
}

function wait(delayMs) {
  return new Promise((resolve) => setTimeout(resolve, delayMs));
}

function summarize(message) {
  const compact = message.replace(/\s+/g, " ").trim();
  return compact.length > 180 ? `${compact.slice(0, 177)}...` : compact;
}

export async function mockChatService({ message, scenario = "success", delayMs }) {
  await wait(getDelayMs(delayMs));

  if (scenario === "error") {
    throw new MockChatError(
      "Falha simulada do serviço local.",
      "MOCK_ERROR",
      500,
    );
  }

  if (scenario === "timeout") {
    throw new MockChatError(
      "Tempo limite simulado do serviço local.",
      "MOCK_TIMEOUT",
      504,
    );
  }

  return {
    message:
      `Esta é uma resposta simulada do protótipo local. Recebi sua pergunta: ` +
      `“${summarize(message)}”. A integração com o RAG ainda não está ativa, ` +
      "portanto nenhuma fonte foi consultada.",
    state: "success",
    sources: [],
  };
}
