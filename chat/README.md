# Chat do Cberino

Interface web e servidor Node.js do projeto. O modo `mock` permite demonstrar a interface sem serviços externos. As respostas nesse modo são simuladas e não representam resultados do RAG.

## Executar localmente

Requer Node.js 20.6 ou superior. O projeto não usa dependências npm externas.

```bash
cd chat
CHAT_MODE=mock npm start
```

Abra `http://localhost:3000`. Para rodar os testes:

```bash
npm run check
npm test
```

Também é possível iniciar a demonstração com `docker compose up --build`.

## Integração RAG

Para conectar à instância n8n configurada, defina `CHAT_MODE=rag`, `N8N_CHAT_URL` e `N8N_CHAT_SECRET` ou `N8N_CHAT_SECRET_FILE` no ambiente do servidor. Nunca coloque o segredo no navegador ou no repositório. Os fluxos importáveis estão em `../workflows/`.

O código do chat, os testes e os recursos visuais estão, respectivamente, em `server/`, `tests/` e `public/`.
