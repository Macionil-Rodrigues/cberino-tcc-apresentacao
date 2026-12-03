export class PreviewLimitError extends Error {
  constructor(message, code) {
    super(message);
    this.name = "PreviewLimitError";
    this.code = code;
    this.statusCode = 429;
  }
}

export function createPreviewLimiter({
  now = Date.now,
  perIpLimit = 50,
  perIpWindowMs = 60 * 60 * 1000,
  dailyLimit = 500,
  concurrentLimit = 2,
} = {}) {
  const attemptsByIp = new Map();
  let currentDay = -1;
  let dailyAttempts = 0;
  let active = 0;

  return {
    async run(ip, operation) {
      const time = now();
      const day = Math.floor(time / (24 * 60 * 60 * 1000));
      if (day !== currentDay) {
        currentDay = day;
        dailyAttempts = 0;
      }

      for (const [key, times] of attemptsByIp) {
        const recent = times.filter((attempt) => time - attempt < perIpWindowMs);
        if (recent.length) attemptsByIp.set(key, recent);
        else attemptsByIp.delete(key);
      }
      const attempts = attemptsByIp.get(ip) || [];

      if (dailyAttempts >= dailyLimit) {
        throw new PreviewLimitError("A prévia atingiu o limite diário. Tente novamente amanhã.", "CHAT_DAILY_LIMIT");
      }
      if (attempts.length >= perIpLimit) {
        throw new PreviewLimitError("Você atingiu o limite de perguntas da prévia. Tente novamente em até uma hora.", "CHAT_RATE_LIMIT");
      }
      if (active >= concurrentLimit) {
        throw new PreviewLimitError("O Cberino está atendendo outras perguntas. Aguarde um momento e tente novamente.", "CHAT_BUSY");
      }

      attempts.push(time);
      attemptsByIp.set(ip, attempts);
      dailyAttempts += 1;
      active += 1;
      try {
        return await operation();
      } finally {
        active -= 1;
      }
    },
  };
}
