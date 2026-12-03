const REQUEST_TIMEOUT_MS = 45_000;
const TYPEWRITER_MIN_DELAY_MS = 8;
const TYPEWRITER_MAX_DELAY_MS = 24;
const TYPEWRITER_MAX_DURATION_MS = 8_000;

export class ChatRequestError extends Error {
  constructor(message, code) {
    super(message);
    this.name = "ChatRequestError";
    this.code = code;
  }
}

function normalizeText(value) {
  return typeof value === "string" ? value.trim() : "";
}

function normalizePublicPdfUrl(value) {
  if (typeof value !== "string") return null;

  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password) return null;
    url.hash = "";
    return url.toString();
  } catch {
    return null;
  }
}

function uniqueText(values) {
  return [...new Set(values.map(normalizeText).filter(Boolean))];
}

function uniquePositiveIntegers(values) {
  return [...new Set(values.filter((value) => Number.isInteger(value) && value > 0))]
    .sort((left, right) => left - right);
}

function formatList(values) {
  if (values.length < 2) return String(values[0] ?? "");
  if (values.length === 2) return `${values[0]} e ${values[1]}`;
  return `${values.slice(0, -1).join(", ")} e ${values.at(-1)}`;
}

export function groupSourcesByBook(sources) {
  const groups = new Map();

  for (const source of sources) {
    const title = normalizeText(source?.title) || "Fonte";
    const edition = normalizeText(source?.edition);
    const pdfUrl = normalizePublicPdfUrl(source?.pdfUrl);
    const identity = pdfUrl
      ? `url:${pdfUrl}`
      : `metadata:${title.toLocaleLowerCase("pt-BR")}\u0000${edition.toLocaleLowerCase("pt-BR")}`;

    if (!groups.has(identity)) {
      groups.set(identity, {
        title,
        edition,
        pdfUrl,
        pdfPages: [],
        hasUnknownPdfPage: false,
        printedPages: [],
        chapterTitles: [],
        sectionTitles: [],
        tableCaptions: [],
        hasAiGeneratedContent: false,
        isCatalogReference: false,
      });
    }

    const group = groups.get(identity);
    if (!group.pdfUrl && pdfUrl) group.pdfUrl = pdfUrl;
    if (source?.sourceType === "CATALOG") group.isCatalogReference = true;
    if (Number.isInteger(source?.pdfPage) && source.pdfPage > 0) group.pdfPages.push(source.pdfPage);
    else if (source?.sourceType !== "CATALOG") group.hasUnknownPdfPage = true;
    if (source?.printedPage) group.printedPages.push(source.printedPage);
    if (source?.chapterTitle) group.chapterTitles.push(source.chapterTitle);
    if (source?.sectionTitle) group.sectionTitles.push(source.sectionTitle);
    if (source?.tableCaption) group.tableCaptions.push(source.tableCaption);
    if (source?.origin === "AI_GENERATED") group.hasAiGeneratedContent = true;
  }

  return [...groups.values()].map((group) => ({
    ...group,
    pdfPages: uniquePositiveIntegers(group.pdfPages),
    printedPages: uniqueText(group.printedPages),
    chapterTitles: uniqueText(group.chapterTitles),
    sectionTitles: uniqueText(group.sectionTitles),
    tableCaptions: uniqueText(group.tableCaptions),
  }));
}

export function formatSourceGroup(group) {
  const details = [group.title];
  if (group.edition) details.push(`edição ${group.edition}`);
  if (group.chapterTitles.length) details.push(`capítulo ${formatList(group.chapterTitles)}`);
  if (group.sectionTitles.length) details.push(`seção ${formatList(group.sectionTitles)}`);
  if (group.tableCaptions.length) details.push(formatList(group.tableCaptions));

  if (group.pdfPages.length) {
    const pageLabel = group.pdfPages.length === 1 ? "página PDF" : "páginas PDF";
    details.push(`${pageLabel} ${formatList(group.pdfPages)}`);
  }
  if (group.hasUnknownPdfPage) details.push("página PDF não identificada");

  if (group.printedPages.length) {
    const printedLabel = group.printedPages.length === 1 ? "página impressa" : "páginas impressas";
    details.push(`${printedLabel} ${formatList(group.printedPages)}`);
  }
  if (group.hasAiGeneratedContent) details.push("descrição visual produzida por IA");

  return `Onde encontrar: ${details.join(" · ")}`;
}

function scrollToLatestMessage(container, behavior = "smooth") {
  container.scrollTo({ top: container.scrollHeight, behavior });
}

function appendSources(article, sources) {
  if (!sources.length) return;

  const list = document.createElement("ul");
  list.className = "message-sources";
  for (const source of groupSourcesByBook(sources)) {
    const item = document.createElement("li");
    item.append(document.createTextNode(formatSourceGroup(source)));

    if (source.pdfUrl) {
      const url = new URL(source.pdfUrl);
      if (source.pdfPages.length) url.hash = `page=${source.pdfPages[0]}`;
      const link = document.createElement("a");
      link.href = url.toString();
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = "Abrir PDF para conferir";
      item.append(document.createTextNode(" — "), link);
    }
    list.append(item);
  }
  article.append(list);
}

function splitVisibleCharacters(message) {
  if (typeof Intl?.Segmenter === "function") {
    const segmenter = new Intl.Segmenter("pt-BR", { granularity: "grapheme" });
    return [...segmenter.segment(message)].map(({ segment }) => segment);
  }

  return Array.from(message);
}

function shouldReduceMotion() {
  return typeof window.matchMedia === "function"
    && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function animateTypewriter(paragraph, message, onProgress) {
  const characters = splitVisibleCharacters(message);
  if (!characters.length || shouldReduceMotion()) {
    paragraph.textContent = message;
    return Promise.resolve();
  }

  const delay = Math.max(
    TYPEWRITER_MIN_DELAY_MS,
    Math.min(TYPEWRITER_MAX_DELAY_MS, TYPEWRITER_MAX_DURATION_MS / characters.length),
  );

  return new Promise((resolve) => {
    let startedAt;
    let visibleCharacters = 0;

    function renderFrame(timestamp) {
      if (startedAt === undefined) startedAt = timestamp;
      const nextVisibleCharacters = Math.min(
        characters.length,
        Math.max(1, Math.floor((timestamp - startedAt) / delay) + 1),
      );

      if (nextVisibleCharacters !== visibleCharacters) {
        visibleCharacters = nextVisibleCharacters;
        paragraph.textContent = characters.slice(0, visibleCharacters).join("");
        onProgress();
      }

      if (visibleCharacters < characters.length) {
        window.requestAnimationFrame(renderFrame);
      } else {
        resolve();
      }
    }

    window.requestAnimationFrame(renderFrame);
  });
}

export function appendMessage(container, {
  role,
  message,
  variant = "default",
  sources = [],
}) {
  const article = document.createElement("article");
  const author = document.createElement("span");
  const paragraph = document.createElement("p");

  article.classList.add("message", role === "user" ? "message-user" : "message-assistant");
  if (variant === "error") {
    article.classList.add("message-error");
  }

  author.className = "message-author";
  author.textContent = role === "user" ? "Você" : "Cberino";
  paragraph.textContent = message;

  article.append(author, paragraph);

  if (role !== "user") appendSources(article, sources);

  container.append(article);

  window.requestAnimationFrame(() => {
    scrollToLatestMessage(container);
  });

  return article;
}

export async function appendTypewriterMessage(container, {
  message,
  sources = [],
}) {
  const article = appendMessage(container, {
    role: "assistant",
    message: "",
  });
  const paragraph = article.children[1];
  const accessibleMessage = document.createElement("span");

  accessibleMessage.className = "sr-only";
  accessibleMessage.textContent = message;
  paragraph.setAttribute("aria-hidden", "true");
  paragraph.classList.add("is-typewriting");
  article.append(accessibleMessage);

  await animateTypewriter(paragraph, message, () => {
    scrollToLatestMessage(container, "auto");
  });

  paragraph.classList.remove("is-typewriting");
  appendSources(article, sources);
  scrollToLatestMessage(container);
  return article;
}

export function setTypingIndicator(indicator, isVisible) {
  indicator.hidden = !isVisible;
}

export async function requestChat({ sessionId, message }) {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ sessionId, message }),
      signal: controller.signal,
    });

    let payload;
    try {
      payload = await response.json();
    } catch {
      throw new ChatRequestError("O servidor retornou uma resposta inválida.", "INVALID_RESPONSE");
    }

    if (!response.ok) {
      throw new ChatRequestError(
        payload?.error?.message || "Não foi possível obter uma resposta.",
        payload?.error?.code || "REQUEST_FAILED",
      );
    }

    if (
      typeof payload?.message !== "string" ||
      typeof payload?.state !== "string" ||
      !Array.isArray(payload?.sources)
    ) {
      throw new ChatRequestError("O formato da resposta é inválido.", "INVALID_RESPONSE");
    }

    return payload;
  } catch (error) {
    if (error.name === "AbortError") {
      throw new ChatRequestError("A requisição excedeu o tempo limite.", "CLIENT_TIMEOUT");
    }

    if (error instanceof ChatRequestError) {
      throw error;
    }

    throw new ChatRequestError("Não foi possível acessar o servidor local.", "NETWORK_ERROR");
  } finally {
    window.clearTimeout(timeout);
  }
}
