-- Executar com conta somente leitura e transação read-only. Substituir run_id conforme 03-fontes-e-localizacao.md.
SELECT current_setting('default_transaction_read_only') AS somente_leitura;
SELECT r.ingestion_run_id, v.title, v.edition_number, f.file_sha256,
       f.page_count, r.run_status, r.review_decision, v.status AS version_status
FROM rag.ingestion_runs AS r
JOIN rag.document_files AS f ON f.document_file_id = r.resulting_document_file_id
JOIN rag.document_versions AS v ON v.document_version_id = r.resulting_document_version_id
WHERE r.ingestion_run_id IN (
  '01a1377a-8026-741f-af63-f34fff2bba74',
  '01a13799-dd04-771e-b7eb-fa28feed8f9c',
  '01a13785-05b0-70a1-a9e6-b8edbf1f0268',
  '01a13795-6e73-7561-a770-d03c92448376',
  '01a1378b-df42-701f-8478-a54dc511418f',
  '01a13790-2203-762f-85c8-2144d3ca5100');
SELECT e.evidence_unit_id, e.ingestion_run_id, e.source_type, e.content_origin,
       e.pdf_page_start, e.pdf_page_end, e.printed_page_label, e.content_text,
       oe.status AS embedding_status, oe.embedding_dimension
FROM rag.evidence_units AS e
LEFT JOIN rag.openai_embeddings AS oe ON oe.evidence_unit_id = e.evidence_unit_id
WHERE e.ingestion_run_id IN (
  '01a1377a-8026-741f-af63-f34fff2bba74',
  '01a13799-dd04-771e-b7eb-fa28feed8f9c',
  '01a13785-05b0-70a1-a9e6-b8edbf1f0268',
  '01a13795-6e73-7561-a770-d03c92448376',
  '01a1378b-df42-701f-8478-a54dc511418f',
  '01a13790-2203-762f-85c8-2144d3ca5100')
ORDER BY e.ingestion_run_id, e.pdf_page_start, e.source_type, e.evidence_unit_id;
-- Conferência opcional de uma página: alterar valores no predicado abaixo.
SELECT e.evidence_unit_id, e.source_type, e.pdf_page_start, e.content_text
FROM rag.evidence_units AS e
WHERE e.ingestion_run_id = '01a1377a-8026-741f-af63-f34fff2bba74'
  AND e.pdf_page_start <= 194 AND e.pdf_page_end >= 194;
