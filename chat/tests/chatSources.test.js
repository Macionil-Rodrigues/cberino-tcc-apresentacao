import assert from "node:assert/strict";
import { test } from "node:test";
import {
  appendMessage,
  appendTypewriterMessage,
  formatSourceGroup,
  groupSourcesByBook,
} from "../public/js/chat.js";

function fakeNode(tagName = "node") {
  const classes = new Set();
  return {
    tagName,
    children: [],
    classList: {
      add(...names) { names.forEach((name) => classes.add(name)); },
      contains(name) { return classes.has(name); },
      remove(...names) { names.forEach((name) => classes.delete(name)); },
    },
    append(...children) { this.children.push(...children); },
    setAttribute(name, value) { this[name] = value; },
    scrollTo() {},
    scrollHeight: 0,
  };
}

test("agrupa páginas do mesmo livro e mantém apenas um link", () => {
  const groups = groupSourcesByBook([
    {
      title: "Conhecendo o bioma Cerrado",
      edition: "1",
      pdfPage: 190,
      pdfUrl: "https://doi.org/10.1234/cerrado#page=190",
    },
    {
      title: "Conhecendo o bioma Cerrado",
      edition: "1",
      pdfPage: 173,
      pdfUrl: "https://doi.org/10.1234/cerrado#page=173",
    },
    {
      title: "Conhecendo o bioma Cerrado",
      edition: "1",
      pdfPage: 173,
      pdfUrl: "https://doi.org/10.1234/cerrado",
    },
  ]);

  assert.equal(groups.length, 1);
  assert.deepEqual(groups[0].pdfPages, [173, 190]);
  assert.equal(groups[0].pdfUrl, "https://doi.org/10.1234/cerrado");
  assert.equal(
    formatSourceGroup(groups[0]),
    "Onde encontrar: Conhecendo o bioma Cerrado · edição 1 · páginas PDF 173 e 190",
  );
});

test("a mensagem renderiza uma linha e um link para duas páginas do mesmo livro", () => {
  globalThis.document = {
    createElement: (tagName) => fakeNode(tagName),
    createTextNode: (textContent) => ({ tagName: "#text", textContent }),
  };
  globalThis.window = { requestAnimationFrame: (callback) => callback() };
  const container = fakeNode("container");

  appendMessage(container, {
    role: "assistant",
    message: "Resposta educacional.",
    sources: [
      {
        title: "Conhecendo o bioma Cerrado",
        edition: "1",
        pdfPage: 173,
        pdfUrl: "https://doi.org/10.1234/cerrado",
      },
      {
        title: "Conhecendo o bioma Cerrado",
        edition: "1",
        pdfPage: 190,
        pdfUrl: "https://doi.org/10.1234/cerrado",
      },
    ],
  });

  const sourceList = container.children[0].children[2];
  assert.equal(sourceList.children.length, 1);
  assert.equal(sourceList.children[0].children.filter((child) => child.tagName === "a").length, 1);
  assert.match(sourceList.children[0].children[0].textContent, /páginas PDF 173 e 190/);
});

test("mantém um grupo e um link para cada livro diferente", () => {
  const groups = groupSourcesByBook([
    {
      title: "Conhecendo o bioma Cerrado",
      pdfPage: 10,
      pdfUrl: "https://example.org/cerrado.pdf",
    },
    {
      title: "Conhecendo o bioma Amazônia",
      pdfPage: 20,
      pdfUrl: "https://example.org/amazonia.pdf",
    },
  ]);

  assert.equal(groups.length, 2);
  assert.deepEqual(groups.map((group) => group.pdfUrl), [
    "https://example.org/cerrado.pdf",
    "https://example.org/amazonia.pdf",
  ]);
});

test("referência de catálogo mostra o livro e o link sem inventar página", () => {
  const groups = groupSourcesByBook([
    {
      title: "Conhecendo o bioma Amazônia",
      edition: "1",
      sourceType: "CATALOG",
      pdfPage: null,
      pdfUrl: "https://example.edu/amazonia.pdf",
    },
  ]);

  assert.equal(groups.length, 1);
  assert.equal(groups[0].isCatalogReference, true);
  assert.equal(groups[0].hasUnknownPdfPage, false);
  assert.equal(
    formatSourceGroup(groups[0]),
    "Onde encontrar: Conhecendo o bioma Amazônia · edição 1",
  );
});

test("preserva metadados distintos sem criar link inseguro", () => {
  const [group] = groupSourcesByBook([
    {
      title: "Livro de teste",
      edition: "2",
      chapterTitle: "Clima",
      sectionTitle: "Chuvas",
      tableCaption: "Tabela 4",
      printedPage: "42",
      origin: "AI_GENERATED",
      pdfUrl: "http://example.org/livro.pdf",
    },
  ]);

  assert.equal(group.pdfUrl, null);
  assert.match(formatSourceGroup(group), /capítulo Clima/);
  assert.match(formatSourceGroup(group), /seção Chuvas/);
  assert.match(formatSourceGroup(group), /Tabela 4/);
  assert.match(formatSourceGroup(group), /página impressa 42/);
  assert.match(formatSourceGroup(group), /descrição visual produzida por IA/);
});

test("digita a resposta e só depois adiciona as referências completas", async () => {
  const animationFrames = [];
  globalThis.document = {
    createElement: (tagName) => fakeNode(tagName),
    createTextNode: (textContent) => ({ tagName: "#text", textContent }),
  };
  globalThis.window = {
    matchMedia: () => ({ matches: false }),
    requestAnimationFrame: (callback) => animationFrames.push(callback),
  };
  const container = fakeNode("container");

  const finished = appendTypewriterMessage(container, {
    message: "Resposta.",
    sources: [{
      title: "Conhecendo o bioma Cerrado",
      pdfPage: 10,
      pdfUrl: "https://example.org/cerrado.pdf",
    }],
  });

  assert.equal(container.children[0].children.length, 3);
  assert.equal(container.children[0].children[1].textContent, "");

  let timestamp = 0;
  while (animationFrames.length) {
    animationFrames.shift()(timestamp);
    timestamp += 1_000;
  }
  await finished;

  const article = container.children[0];
  assert.equal(article.children[1].textContent, "Resposta.");
  assert.equal(article.children[1].classList.contains("is-typewriting"), false);
  assert.equal(article.children[3].className, "message-sources");
  assert.equal(article.children[3].children.length, 1);
});

test("movimento reduzido mostra resposta e referências sem animação", async () => {
  globalThis.document = {
    createElement: (tagName) => fakeNode(tagName),
    createTextNode: (textContent) => ({ tagName: "#text", textContent }),
  };
  globalThis.window = {
    matchMedia: () => ({ matches: true }),
    requestAnimationFrame: (callback) => callback(0),
  };
  const container = fakeNode("container");

  const article = await appendTypewriterMessage(container, {
    message: "Resposta imediata.",
    sources: [{ title: "Livro acessível", sourceType: "CATALOG" }],
  });

  assert.equal(article.children[1].textContent, "Resposta imediata.");
  assert.equal(article.children[3].className, "message-sources");
});
