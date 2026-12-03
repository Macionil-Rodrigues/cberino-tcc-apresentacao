# Cberino — projeto completo do TCC

Código e materiais de reprodução da aplicação educacional com geração de respostas apoiada por recuperação de informações (RAG). Este repositório reúne a interface do chat, os fluxos n8n, o esquema do banco e a avaliação documentada para apresentação acadêmica.

## Comece por aqui

| Pasta | Conteúdo |
| --- | --- |
| [`chat/`](chat/) | Interface web, servidor Node.js e testes. |
| [`workflows/`](workflows/) | Três fluxos n8n: recepção/revisão, processamento/indexação e consulta com evidências. |
| [`db/`](db/) | Esquema SQL do banco RAG, sem dados de produção. |
| [`avaliacao/`](avaliacao/) | Consolidação final: metodologia, scripts, tabelas, gráficos e textos do TCC. |
| [`avaliacao-definitiva-cberino/`](avaliacao-definitiva-cberino/) | Registros e scripts de execução usados para reproduzir a avaliação. |
| [`curadoria-60-perguntas-cberino/`](curadoria-60-perguntas-cberino/) | Perguntas e gabaritos da curadoria. |
| [`avaliacao-cientifica-cberino-2026-11/`](avaliacao-cientifica-cberino-2026-11/) | Manifesto de hashes dos arquivos de origem. |

## Demonstração do chat

Com Node.js 20.6 ou superior:

```bash
cd chat
CHAT_MODE=mock npm start
```

Abra `http://localhost:3000`. O modo de demonstração usa respostas simuladas. Para conectar o chat a uma instância RAG, veja [`chat/README.md`](chat/README.md); são necessárias credenciais próprias e uma instância n8n configurada.

## Verificação do código

```bash
cd chat
npm run check
npm test
cd ../avaliacao
python3 -m unittest discover -s tests -v
```

Os scripts e dados da avaliação estão descritos em [`avaliacao/README.md`](avaliacao/README.md). Essa pasta distingue resultados medidos, análises assistidas e etapas ainda pendentes; suas métricas não devem ser apresentadas como validação humana ou execução RAGAS concluída.

## Fluxos e banco

Importe os arquivos JSON de `workflows/` no n8n e configure as credenciais de OpenAI, PostgreSQL e autenticação dos webhooks na sua própria instância. Execute `db/schema.sql` em um banco de teste antes da importação. Os exports preservam referências de configuração e precisam de adaptação ao ambiente de destino.

## Escopo da publicação

O repositório contém código e dados acadêmicos preparados para compartilhamento. Segredos, dados de produção, cópias duplicadas e arquivos privados da avaliação foram excluídos. A demonstração local do chat funciona sem serviços externos; a integração RAG depende de infraestrutura configurada separadamente.
