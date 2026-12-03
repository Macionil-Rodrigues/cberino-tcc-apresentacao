--
-- PostgreSQL database dump
--

\restrict BJk6q4ZLnFVXcmTNUqC0bHUe32WVFJfmoM2Lg8zYUXTOK2grLcyRGocESn4kW8D

-- Dumped from database version 18.6 (Debian 18.6-1.pgdg12+2)
-- Dumped by pg_dump version 18.6 (Debian 18.6-1.pgdg12+2)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: rag; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA rag;


--
-- Name: save_chat_turn(text, uuid, text, text, jsonb); Type: FUNCTION; Schema: rag; Owner: -
--

CREATE FUNCTION rag.save_chat_turn(p_session_id text, p_turn_id uuid, p_question text, p_answer text, p_citations jsonb) RETURNS integer
    LANGUAGE plpgsql SECURITY DEFINER
    SET search_path TO 'pg_catalog', 'rag'
    AS $_$
DECLARE
  kept integer;
BEGIN
  -- Direct RAG API callers without a session remain stateless.
  IF p_session_id IS NULL OR p_session_id = '' OR p_turn_id IS NULL THEN
    RETURN 0;
  END IF;
  IF p_session_id !~ '^[A-Za-z0-9_-]{8,128}$' THEN
    RAISE EXCEPTION 'Invalid chat session identifier';
  END IF;

  PERFORM pg_advisory_xact_lock(hashtextextended(p_session_id, 0));
  INSERT INTO rag.chat_turns (turn_id, session_id, question, answer, citations)
  VALUES (p_turn_id, p_session_id, p_question, p_answer, COALESCE(p_citations, '[]'::jsonb))
  ON CONFLICT (turn_id) DO NOTHING;

  DELETE FROM rag.chat_turns
  WHERE session_id = p_session_id
    AND turn_id IN (
      SELECT turn_id FROM rag.chat_turns
      WHERE session_id = p_session_id
      ORDER BY turn_order DESC
      OFFSET 30
    );
  SELECT count(*) INTO kept FROM rag.chat_turns WHERE session_id = p_session_id;
  RETURN kept;
END;
$_$;


--
-- Name: touch_updated_at(); Type: FUNCTION; Schema: rag; Owner: -
--

CREATE FUNCTION rag.touch_updated_at() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.updated_at := CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: ai_usage_events; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.ai_usage_events (
    usage_event_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid,
    processing_task_id uuid,
    request_id text,
    provider text DEFAULT 'OPENAI'::text NOT NULL,
    operation text NOT NULL,
    model text NOT NULL,
    input_tokens integer,
    cached_input_tokens integer,
    output_tokens integer,
    total_tokens integer,
    image_count integer DEFAULT 0 NOT NULL,
    latency_ms integer,
    price_input_per_million_usd numeric(14,8),
    price_output_per_million_usd numeric(14,8),
    estimated_cost_usd numeric(18,10),
    price_accessed_on date NOT NULL,
    raw_usage jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ai_usage_events_cached_input_tokens_check CHECK (((cached_input_tokens IS NULL) OR (cached_input_tokens >= 0))),
    CONSTRAINT ai_usage_events_image_count_check CHECK ((image_count >= 0)),
    CONSTRAINT ai_usage_events_input_tokens_check CHECK (((input_tokens IS NULL) OR (input_tokens >= 0))),
    CONSTRAINT ai_usage_events_latency_ms_check CHECK (((latency_ms IS NULL) OR (latency_ms >= 0))),
    CONSTRAINT ai_usage_events_output_tokens_check CHECK (((output_tokens IS NULL) OR (output_tokens >= 0))),
    CONSTRAINT ai_usage_events_total_tokens_check CHECK (((total_tokens IS NULL) OR (total_tokens >= 0))),
    CONSTRAINT ck_ai_usage_operation CHECK ((operation = ANY (ARRAY['EMBEDDING'::text, 'VISION'::text, 'ANSWER'::text]))),
    CONSTRAINT ck_ai_usage_provider CHECK ((provider = 'OPENAI'::text)),
    CONSTRAINT ck_ai_usage_raw CHECK ((jsonb_typeof(raw_usage) = 'object'::text))
);


--
-- Name: chat_turns; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.chat_turns (
    turn_id uuid NOT NULL,
    session_id text NOT NULL,
    question text NOT NULL,
    answer text NOT NULL,
    citations jsonb DEFAULT '[]'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    turn_order bigint NOT NULL,
    CONSTRAINT chat_turns_answer_check CHECK (((length(answer) >= 1) AND (length(answer) <= 5000))),
    CONSTRAINT chat_turns_citations_check CHECK ((jsonb_typeof(citations) = 'array'::text)),
    CONSTRAINT chat_turns_question_check CHECK (((length(question) >= 1) AND (length(question) <= 2000))),
    CONSTRAINT chat_turns_session_id_check CHECK ((session_id ~ '^[A-Za-z0-9_-]{8,128}$'::text))
);


--
-- Name: chat_turns_turn_order_seq; Type: SEQUENCE; Schema: rag; Owner: -
--

ALTER TABLE rag.chat_turns ALTER COLUMN turn_order ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME rag.chat_turns_turn_order_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: chunk_embeddings; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.chunk_embeddings (
    embedding_id uuid DEFAULT uuidv7() NOT NULL,
    chunk_id uuid NOT NULL,
    embedding public.vector,
    embedding_provider text NOT NULL,
    embedding_model text NOT NULL,
    embedding_model_version text,
    embedding_dimension integer NOT NULL,
    embedding_config_hash text NOT NULL,
    status text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_chunk_embeddings_config_hash CHECK ((btrim(embedding_config_hash) <> ''::text)),
    CONSTRAINT ck_chunk_embeddings_dimension CHECK ((embedding_dimension > 0)),
    CONSTRAINT ck_chunk_embeddings_model CHECK ((btrim(embedding_model) <> ''::text)),
    CONSTRAINT ck_chunk_embeddings_provider CHECK ((btrim(embedding_provider) <> ''::text)),
    CONSTRAINT ck_chunk_embeddings_ready_vector CHECK (((status <> 'READY'::text) OR (embedding IS NOT NULL))),
    CONSTRAINT ck_chunk_embeddings_status CHECK ((status = ANY (ARRAY['PENDING'::text, 'READY'::text, 'FAILED'::text]))),
    CONSTRAINT ck_chunk_embeddings_vector_dimension CHECK (((embedding IS NULL) OR (public.vector_dims(embedding) = embedding_dimension)))
);


--
-- Name: chunk_visual_assets; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.chunk_visual_assets (
    chunk_id uuid NOT NULL,
    visual_asset_id uuid NOT NULL,
    ingestion_run_id uuid NOT NULL,
    relation_type text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_chunk_visual_assets_relation CHECK ((relation_type = ANY (ARRAY['PRIMARY_SOURCE'::text, 'SUPPORTING_VISUAL'::text, 'CAPTION_CONTEXT'::text, 'DERIVED_FROM'::text])))
);


--
-- Name: chunks; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.chunks (
    chunk_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid NOT NULL,
    chunk_index integer NOT NULL,
    source_type text NOT NULL,
    content_text text NOT NULL,
    content_sha256 text NOT NULL,
    page_start integer,
    page_end integer,
    page_precision text NOT NULL,
    chapter_title text,
    section_title text,
    heading_path jsonb,
    character_count integer,
    token_count integer,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_chunks_character_count CHECK (((character_count IS NULL) OR (character_count >= 0))),
    CONSTRAINT ck_chunks_content CHECK ((btrim(content_text) <> ''::text)),
    CONSTRAINT ck_chunks_heading_path CHECK (((heading_path IS NULL) OR (jsonb_typeof(heading_path) = 'array'::text))),
    CONSTRAINT ck_chunks_index CHECK ((chunk_index >= 0)),
    CONSTRAINT ck_chunks_page_precision CHECK ((page_precision = ANY (ARRAY['EXACT'::text, 'RANGE'::text, 'UNKNOWN'::text]))),
    CONSTRAINT ck_chunks_pages CHECK ((((page_precision = 'EXACT'::text) AND (page_start IS NOT NULL) AND (page_end IS NOT NULL) AND (page_start > 0) AND (page_end = page_start)) OR ((page_precision = 'RANGE'::text) AND (page_start IS NOT NULL) AND (page_end IS NOT NULL) AND (page_start > 0) AND (page_end > page_start)) OR ((page_precision = 'UNKNOWN'::text) AND (page_start IS NULL) AND (page_end IS NULL)))),
    CONSTRAINT ck_chunks_sha256 CHECK ((content_sha256 ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT ck_chunks_source_type CHECK ((source_type = ANY (ARRAY['TEXT'::text, 'VISUAL'::text, 'MIXED'::text]))),
    CONSTRAINT ck_chunks_token_count CHECK (((token_count IS NULL) OR (token_count >= 0)))
);


--
-- Name: creators; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.creators (
    creator_id uuid DEFAULT uuidv7() NOT NULL,
    canonical_name text NOT NULL,
    normalized_name text NOT NULL,
    creator_kind text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_creators_kind CHECK ((creator_kind = 'PERSON'::text)),
    CONSTRAINT ck_creators_names CHECK (((btrim(canonical_name) <> ''::text) AND (btrim(normalized_name) <> ''::text)))
);


--
-- Name: document_creators; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.document_creators (
    document_creator_id uuid DEFAULT uuidv7() NOT NULL,
    document_version_id uuid NOT NULL,
    creator_id uuid NOT NULL,
    role text NOT NULL,
    role_label_raw text,
    display_name text NOT NULL,
    "position" integer,
    evidence_page_number integer,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_document_creators_display_name CHECK ((btrim(display_name) <> ''::text)),
    CONSTRAINT ck_document_creators_page CHECK (((evidence_page_number IS NULL) OR (evidence_page_number > 0))),
    CONSTRAINT ck_document_creators_position CHECK ((("position" IS NULL) OR ("position" > 0))),
    CONSTRAINT ck_document_creators_role CHECK ((role = ANY (ARRAY['AUTHOR'::text, 'ORGANIZER'::text, 'EDITOR'::text, 'COORDINATOR'::text, 'COLLABORATOR'::text, 'OTHER'::text])))
);


--
-- Name: document_families; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.document_families (
    document_family_id uuid DEFAULT uuidv7() NOT NULL,
    canonical_title text NOT NULL,
    normalized_title text NOT NULL,
    canonical_subtitle text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_document_families_canonical_title CHECK ((btrim(canonical_title) <> ''::text)),
    CONSTRAINT ck_document_families_normalized_title CHECK ((btrim(normalized_title) <> ''::text))
);


--
-- Name: document_files; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.document_files (
    document_file_id uuid DEFAULT uuidv7() NOT NULL,
    document_version_id uuid NOT NULL,
    original_filename text NOT NULL,
    file_sha256 text NOT NULL,
    mime_type text NOT NULL,
    file_size_bytes bigint NOT NULL,
    page_count integer,
    storage_reference text NOT NULL,
    uploaded_at timestamp with time zone NOT NULL,
    source_origin text NOT NULL,
    role text NOT NULL,
    active_ingestion_run_id uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_document_files_filename CHECK ((btrim(original_filename) <> ''::text)),
    CONSTRAINT ck_document_files_mime_type CHECK ((btrim(mime_type) <> ''::text)),
    CONSTRAINT ck_document_files_page_count CHECK (((page_count IS NULL) OR (page_count > 0))),
    CONSTRAINT ck_document_files_role CHECK ((role = ANY (ARRAY['PRIMARY'::text, 'ALTERNATE'::text]))),
    CONSTRAINT ck_document_files_sha256 CHECK ((file_sha256 ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT ck_document_files_size CHECK ((file_size_bytes > 0)),
    CONSTRAINT ck_document_files_source_origin CHECK ((btrim(source_origin) <> ''::text)),
    CONSTRAINT ck_document_files_storage_reference CHECK ((btrim(storage_reference) <> ''::text))
);


--
-- Name: document_identifiers; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.document_identifiers (
    document_identifier_id uuid DEFAULT uuidv7() NOT NULL,
    document_version_id uuid NOT NULL,
    identifier_type text NOT NULL,
    identifier_value text NOT NULL,
    normalized_value text NOT NULL,
    qualifier text,
    evidence_page_number integer,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_document_identifiers_page CHECK (((evidence_page_number IS NULL) OR (evidence_page_number > 0))),
    CONSTRAINT ck_document_identifiers_type CHECK ((identifier_type = ANY (ARRAY['ISBN'::text, 'DOI'::text, 'OTHER'::text]))),
    CONSTRAINT ck_document_identifiers_value CHECK (((btrim(identifier_value) <> ''::text) AND (btrim(normalized_value) <> ''::text)))
);


--
-- Name: document_public_links; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.document_public_links (
    document_file_id uuid NOT NULL,
    pdf_url text NOT NULL,
    link_label text,
    verified_at timestamp with time zone,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT document_public_links_pdf_url_check CHECK ((pdf_url ~* '^https://[^[:space:]]+$'::text))
);


--
-- Name: document_versions; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.document_versions (
    document_version_id uuid DEFAULT uuidv7() NOT NULL,
    document_family_id uuid NOT NULL,
    title text NOT NULL,
    subtitle text,
    edition_statement text,
    edition_number integer,
    volume_statement text,
    series_name text,
    publication_date date,
    publication_year smallint,
    publication_month smallint,
    publication_date_precision text NOT NULL,
    publication_date_raw text,
    publisher text,
    publication_place text,
    subject text,
    status text NOT NULL,
    processing_completed_at timestamp with time zone,
    current_since timestamp with time zone,
    superseded_at timestamp with time zone,
    superseded_by_version_id uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_document_versions_date_consistency CHECK ((((publication_date_precision = 'DAY'::text) AND (publication_date IS NOT NULL) AND (publication_year IS NOT NULL) AND (publication_month IS NOT NULL) AND (publication_year = (EXTRACT(year FROM publication_date))::integer) AND (publication_month = (EXTRACT(month FROM publication_date))::integer)) OR ((publication_date_precision = 'MONTH'::text) AND (publication_date IS NULL) AND (publication_year IS NOT NULL) AND (publication_month IS NOT NULL)) OR ((publication_date_precision = 'YEAR'::text) AND (publication_date IS NULL) AND (publication_year IS NOT NULL) AND (publication_month IS NULL)) OR ((publication_date_precision = 'UNKNOWN'::text) AND (publication_date IS NULL) AND (publication_year IS NULL) AND (publication_month IS NULL)))),
    CONSTRAINT ck_document_versions_date_precision CHECK ((publication_date_precision = ANY (ARRAY['DAY'::text, 'MONTH'::text, 'YEAR'::text, 'UNKNOWN'::text]))),
    CONSTRAINT ck_document_versions_edition_number CHECK (((edition_number IS NULL) OR (edition_number > 0))),
    CONSTRAINT ck_document_versions_not_self_superseded CHECK (((superseded_by_version_id IS NULL) OR (superseded_by_version_id <> document_version_id))),
    CONSTRAINT ck_document_versions_publication_month CHECK (((publication_month IS NULL) OR ((publication_month >= 1) AND (publication_month <= 12)))),
    CONSTRAINT ck_document_versions_publication_year CHECK (((publication_year IS NULL) OR (publication_year > 0))),
    CONSTRAINT ck_document_versions_status CHECK ((status = ANY (ARRAY['PROCESSING'::text, 'CURRENT'::text, 'SUPERSEDED'::text, 'FAILED'::text]))),
    CONSTRAINT ck_document_versions_title CHECK ((btrim(title) <> ''::text))
);


--
-- Name: evidence_units; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.evidence_units (
    evidence_unit_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid NOT NULL,
    pipeline_config_hash text NOT NULL,
    source_type text NOT NULL,
    content_origin text NOT NULL,
    source_ref_type text NOT NULL,
    source_ref_id text NOT NULL,
    sequence_index integer NOT NULL,
    content_text text NOT NULL,
    content_sha256 text NOT NULL,
    pdf_page_start integer,
    pdf_page_end integer,
    printed_page_label text,
    chapter_title text,
    section_title text,
    heading_path jsonb,
    provenance jsonb NOT NULL,
    token_count integer,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_evidence_units_heading CHECK (((heading_path IS NULL) OR (jsonb_typeof(heading_path) = 'array'::text))),
    CONSTRAINT ck_evidence_units_origin CHECK ((content_origin = ANY (ARRAY['NATIVE'::text, 'OCR'::text, 'DETERMINISTIC_TABLE'::text, 'AI_GENERATED'::text]))),
    CONSTRAINT ck_evidence_units_pages CHECK ((((pdf_page_start IS NULL) AND (pdf_page_end IS NULL)) OR ((pdf_page_start > 0) AND (pdf_page_end >= pdf_page_start)))),
    CONSTRAINT ck_evidence_units_provenance CHECK ((jsonb_typeof(provenance) = 'object'::text)),
    CONSTRAINT ck_evidence_units_source_type CHECK ((source_type = ANY (ARRAY['TEXT'::text, 'VISUAL'::text, 'MIXED'::text]))),
    CONSTRAINT evidence_units_content_sha256_check CHECK ((content_sha256 ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT evidence_units_content_text_check CHECK ((btrim(content_text) <> ''::text)),
    CONSTRAINT evidence_units_sequence_index_check CHECK ((sequence_index >= 0)),
    CONSTRAINT evidence_units_token_count_check CHECK (((token_count IS NULL) OR (token_count >= 0)))
);


--
-- Name: extracted_tables; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.extracted_tables (
    table_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid NOT NULL,
    page_extraction_id uuid NOT NULL,
    pipeline_config_hash text NOT NULL,
    table_index_on_page integer NOT NULL,
    table_label text,
    caption text,
    pdf_page_start integer NOT NULL,
    pdf_page_end integer NOT NULL,
    bbox jsonb,
    headers jsonb NOT NULL,
    rows_json jsonb NOT NULL,
    markdown_text text NOT NULL,
    units_and_notes text,
    continuation_group text,
    ambiguity_notes text,
    extraction_method text NOT NULL,
    content_sha256 text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_extracted_tables_bbox CHECK (((bbox IS NULL) OR (jsonb_typeof(bbox) = 'object'::text))),
    CONSTRAINT ck_extracted_tables_headers CHECK ((jsonb_typeof(headers) = 'array'::text)),
    CONSTRAINT ck_extracted_tables_rows CHECK ((jsonb_typeof(rows_json) = 'array'::text)),
    CONSTRAINT extracted_tables_check CHECK ((pdf_page_end >= pdf_page_start)),
    CONSTRAINT extracted_tables_content_sha256_check CHECK ((content_sha256 ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT extracted_tables_markdown_text_check CHECK ((btrim(markdown_text) <> ''::text)),
    CONSTRAINT extracted_tables_pdf_page_start_check CHECK ((pdf_page_start > 0)),
    CONSTRAINT extracted_tables_table_index_on_page_check CHECK ((table_index_on_page >= 0))
);


--
-- Name: ingestion_runs; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.ingestion_runs (
    ingestion_run_id uuid DEFAULT uuidv7() NOT NULL,
    document_file_id uuid,
    incoming_filename text NOT NULL,
    incoming_sha256 text NOT NULL,
    incoming_mime_type text NOT NULL,
    incoming_file_size_bytes bigint NOT NULL,
    received_at timestamp with time zone NOT NULL,
    source_origin text NOT NULL,
    proposed_family_id uuid,
    matched_existing_file_id uuid,
    matched_existing_version_id uuid,
    resulting_document_file_id uuid,
    resulting_document_version_id uuid,
    preliminary_classification text,
    final_classification text,
    run_status text NOT NULL,
    extracted_metadata_snapshot jsonb,
    reviewed_metadata_snapshot jsonb,
    review_decision text,
    reviewed_at timestamp with time zone,
    reviewed_by_actor_ref text,
    pipeline_version text NOT NULL,
    text_extraction_method text,
    text_extraction_version text,
    ocr_method text,
    ocr_version text,
    visual_processing_method text,
    visual_model text,
    visual_prompt_version text,
    chunking_strategy text,
    chunk_size integer,
    chunk_overlap integer,
    chunk_unit text,
    chunking_config_hash text,
    embedding_provider text,
    embedding_model text,
    embedding_dimension integer,
    embedding_config_hash text,
    started_processing_at timestamp with time zone,
    completed_at timestamp with time zone,
    created_chunk_count integer DEFAULT 0 NOT NULL,
    created_asset_count integer DEFAULT 0 NOT NULL,
    created_embedding_count integer DEFAULT 0 NOT NULL,
    error_code text,
    error_message_sanitized text,
    processor_attempt_count integer DEFAULT 0 NOT NULL,
    processor_available_at timestamp with time zone DEFAULT now() NOT NULL,
    processor_completed_at timestamp with time zone,
    CONSTRAINT ck_ingestion_runs_chunk_overlap CHECK (((chunk_overlap IS NULL) OR (chunk_overlap >= 0))),
    CONSTRAINT ck_ingestion_runs_chunk_relation CHECK (((chunk_size IS NULL) OR (chunk_overlap IS NULL) OR (chunk_overlap < chunk_size))),
    CONSTRAINT ck_ingestion_runs_chunk_size CHECK (((chunk_size IS NULL) OR (chunk_size > 0))),
    CONSTRAINT ck_ingestion_runs_counts CHECK (((created_chunk_count >= 0) AND (created_asset_count >= 0) AND (created_embedding_count >= 0))),
    CONSTRAINT ck_ingestion_runs_embedding_dimension CHECK (((embedding_dimension IS NULL) OR (embedding_dimension > 0))),
    CONSTRAINT ck_ingestion_runs_extracted_snapshot CHECK (((extracted_metadata_snapshot IS NULL) OR (jsonb_typeof(extracted_metadata_snapshot) = 'object'::text))),
    CONSTRAINT ck_ingestion_runs_final_classification CHECK (((final_classification IS NULL) OR (final_classification = ANY (ARRAY['NEW_DOCUMENT'::text, 'NEW_VERSION'::text, 'DUPLICATE_EXACT'::text, 'SAME_VERSION_ALTERNATE_FILE'::text, 'REVIEW_REQUIRED'::text])))),
    CONSTRAINT ck_ingestion_runs_incoming_filename CHECK ((btrim(incoming_filename) <> ''::text)),
    CONSTRAINT ck_ingestion_runs_incoming_mime CHECK ((btrim(incoming_mime_type) <> ''::text)),
    CONSTRAINT ck_ingestion_runs_incoming_sha256 CHECK ((incoming_sha256 ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT ck_ingestion_runs_incoming_size CHECK ((incoming_file_size_bytes > 0)),
    CONSTRAINT ck_ingestion_runs_preliminary_classification CHECK (((preliminary_classification IS NULL) OR (preliminary_classification = ANY (ARRAY['NEW_DOCUMENT'::text, 'POSSIBLE_NEW_VERSION'::text, 'DUPLICATE_EXACT'::text, 'SAME_VERSION_ALTERNATE_FILE'::text, 'REVIEW_REQUIRED'::text])))),
    CONSTRAINT ck_ingestion_runs_processing_dates CHECK (((started_processing_at IS NULL) OR (completed_at IS NULL) OR (completed_at >= started_processing_at))),
    CONSTRAINT ck_ingestion_runs_processor_attempt_count CHECK ((processor_attempt_count >= 0)),
    CONSTRAINT ck_ingestion_runs_reviewed_snapshot CHECK (((reviewed_metadata_snapshot IS NULL) OR (jsonb_typeof(reviewed_metadata_snapshot) = 'object'::text))),
    CONSTRAINT ck_ingestion_runs_source_origin CHECK ((btrim(source_origin) <> ''::text)),
    CONSTRAINT ck_ingestion_runs_status CHECK ((run_status = ANY (ARRAY['PENDING_REVIEW'::text, 'PROCESSING'::text, 'COMPLETED'::text, 'FAILED'::text])))
);


--
-- Name: manual_processing_control; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.manual_processing_control (
    ingestion_run_id uuid NOT NULL,
    state text DEFAULT 'PAUSED'::text NOT NULL,
    call_ceiling integer DEFAULT 0 NOT NULL,
    requested_at timestamp with time zone,
    paused_at timestamp with time zone,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT manual_processing_control_call_ceiling_check CHECK ((call_ceiling >= 0)),
    CONSTRAINT manual_processing_control_state_check CHECK ((state = ANY (ARRAY['PAUSED'::text, 'RUNNING'::text])))
);


--
-- Name: openai_embeddings; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.openai_embeddings (
    embedding_id uuid DEFAULT uuidv7() NOT NULL,
    evidence_unit_id uuid NOT NULL,
    embedding public.vector(1536),
    embedding_provider text DEFAULT 'OPENAI'::text NOT NULL,
    embedding_model text NOT NULL,
    embedding_model_version text,
    embedding_dimension integer DEFAULT 1536 NOT NULL,
    embedding_config_hash text NOT NULL,
    input_sha256 text NOT NULL,
    status text NOT NULL,
    error_message_sanitized text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_openai_embeddings_config_hash CHECK ((embedding_config_hash ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT ck_openai_embeddings_dimension CHECK ((embedding_dimension = 1536)),
    CONSTRAINT ck_openai_embeddings_provider CHECK ((embedding_provider = 'OPENAI'::text)),
    CONSTRAINT ck_openai_embeddings_ready CHECK (((status <> 'READY'::text) OR ((embedding IS NOT NULL) AND (public.vector_dims(embedding) = 1536)))),
    CONSTRAINT ck_openai_embeddings_status CHECK ((status = ANY (ARRAY['PENDING'::text, 'READY'::text, 'FAILED'::text]))),
    CONSTRAINT openai_embeddings_input_sha256_check CHECK ((input_sha256 ~ '^[0-9a-f]{64}$'::text))
);


--
-- Name: openai_visual_assets; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.openai_visual_assets (
    visual_asset_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid NOT NULL,
    page_extraction_id uuid NOT NULL,
    pipeline_config_hash text NOT NULL,
    asset_index_on_page integer NOT NULL,
    asset_type text NOT NULL,
    selection_decision text NOT NULL,
    selection_reason text NOT NULL,
    bbox jsonb,
    caption_context text,
    image_storage_ref text,
    image_sha256 text,
    context_sha256 text NOT NULL,
    cache_key text NOT NULL,
    analysis_json jsonb,
    observation_text text,
    interpretation_text text,
    limitations_text text,
    vision_model text,
    vision_prompt_version text,
    status text NOT NULL,
    error_message_sanitized text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_openai_visual_analysis CHECK (((analysis_json IS NULL) OR (jsonb_typeof(analysis_json) = 'object'::text))),
    CONSTRAINT ck_openai_visual_decision CHECK ((selection_decision = ANY (ARRAY['SELECTED'::text, 'DISCARDED'::text]))),
    CONSTRAINT ck_openai_visual_hash CHECK (((image_sha256 IS NULL) OR (image_sha256 ~ '^[0-9a-f]{64}$'::text))),
    CONSTRAINT ck_openai_visual_selected_file CHECK (((selection_decision = 'DISCARDED'::text) OR ((image_storage_ref IS NOT NULL) AND (image_sha256 IS NOT NULL)))),
    CONSTRAINT ck_openai_visual_status CHECK ((status = ANY (ARRAY['PENDING'::text, 'PROCESSING'::text, 'READY'::text, 'FAILED'::text, 'SKIPPED'::text]))),
    CONSTRAINT ck_openai_visual_type CHECK ((asset_type = ANY (ARRAY['MAP'::text, 'CHART'::text, 'TABLE'::text, 'DIAGRAM'::text, 'PHOTO'::text, 'ILLUSTRATION'::text, 'OTHER'::text]))),
    CONSTRAINT openai_visual_assets_asset_index_on_page_check CHECK ((asset_index_on_page >= 0)),
    CONSTRAINT openai_visual_assets_cache_key_check CHECK ((cache_key ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT openai_visual_assets_context_sha256_check CHECK ((context_sha256 ~ '^[0-9a-f]{64}$'::text))
);


--
-- Name: page_extractions; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.page_extractions (
    page_extraction_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid NOT NULL,
    pipeline_config_hash text NOT NULL,
    pdf_page_number integer NOT NULL,
    printed_page_label text,
    native_text text,
    ocr_text text,
    selected_text text,
    selected_origin text NOT NULL,
    native_character_count integer DEFAULT 0 NOT NULL,
    corruption_ratio numeric(7,6) DEFAULT 0 NOT NULL,
    ocr_required boolean NOT NULL,
    ocr_reason text,
    page_image_storage_ref text,
    page_image_sha256 text,
    extractor_version text NOT NULL,
    status text NOT NULL,
    error_message_sanitized text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_page_extractions_image_hash CHECK (((page_image_sha256 IS NULL) OR (page_image_sha256 ~ '^[0-9a-f]{64}$'::text))),
    CONSTRAINT ck_page_extractions_origin CHECK ((selected_origin = ANY (ARRAY['NATIVE'::text, 'OCR'::text, 'NONE'::text]))),
    CONSTRAINT ck_page_extractions_selected CHECK ((((selected_origin = 'NATIVE'::text) AND (selected_text IS NOT NULL) AND (btrim(selected_text) <> ''::text)) OR ((selected_origin = 'OCR'::text) AND (selected_text IS NOT NULL) AND (btrim(selected_text) <> ''::text)) OR ((selected_origin = 'NONE'::text) AND (selected_text IS NULL)))),
    CONSTRAINT ck_page_extractions_status CHECK ((status = ANY (ARRAY['READY'::text, 'FAILED'::text]))),
    CONSTRAINT page_extractions_corruption_ratio_check CHECK (((corruption_ratio >= (0)::numeric) AND (corruption_ratio <= (1)::numeric))),
    CONSTRAINT page_extractions_native_character_count_check CHECK ((native_character_count >= 0)),
    CONSTRAINT page_extractions_pdf_page_number_check CHECK ((pdf_page_number > 0))
);


--
-- Name: page_visuals; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.page_visuals (
    page_visual_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid NOT NULL,
    page_number integer NOT NULL,
    embedding_config_hash text NOT NULL,
    has_visual boolean NOT NULL,
    description text,
    image_storage_reference text,
    image_embedding public.vector(768),
    vision_model text NOT NULL,
    embedding_model text NOT NULL,
    status text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_page_visuals_ready CHECK (((status <> 'READY'::text) OR ((NOT has_visual) OR ((description IS NOT NULL) AND (btrim(description) <> ''::text) AND (image_storage_reference IS NOT NULL) AND (image_embedding IS NOT NULL))))),
    CONSTRAINT page_visuals_embedding_config_hash_check CHECK ((btrim(embedding_config_hash) <> ''::text)),
    CONSTRAINT page_visuals_page_number_check CHECK ((page_number > 0)),
    CONSTRAINT page_visuals_status_check CHECK ((status = ANY (ARRAY['READY'::text, 'FAILED'::text])))
);


--
-- Name: pilot_results; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.pilot_results (
    pilot_result_id uuid DEFAULT uuidv7() NOT NULL,
    pipeline_config_hash text NOT NULL,
    sample_label text NOT NULL,
    sample_reference jsonb NOT NULL,
    test_type text NOT NULL,
    status text NOT NULL,
    observed_result jsonb DEFAULT '{}'::jsonb NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_pilot_observed_result CHECK ((jsonb_typeof(observed_result) = 'object'::text)),
    CONSTRAINT ck_pilot_sample_reference CHECK ((jsonb_typeof(sample_reference) = 'object'::text)),
    CONSTRAINT ck_pilot_status CHECK ((status = ANY (ARRAY['PROPOSED'::text, 'VALIDATED'::text, 'FAILED'::text, 'INCONCLUSIVE'::text]))),
    CONSTRAINT ck_pilot_test_type CHECK ((test_type = ANY (ARRAY['AUTH'::text, 'EMBEDDING'::text, 'VISION'::text, 'RETRIEVAL'::text, 'ANSWER'::text, 'OCR'::text, 'TABLE'::text, 'RESUME'::text, 'DEDUPLICATION'::text])))
);


--
-- Name: pipeline_configurations; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.pipeline_configurations (
    pipeline_config_hash text NOT NULL,
    pipeline_version text NOT NULL,
    provider text NOT NULL,
    embedding_model text NOT NULL,
    embedding_dimension integer NOT NULL,
    vision_model text NOT NULL,
    answer_model text NOT NULL,
    chunk_size integer NOT NULL,
    chunk_overlap integer NOT NULL,
    vision_prompt_version text NOT NULL,
    settings jsonb DEFAULT '{}'::jsonb NOT NULL,
    status text DEFAULT 'PROPOSED'::text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    activated_at timestamp with time zone,
    CONSTRAINT ck_pipeline_chunking CHECK (((chunk_size > 0) AND (chunk_overlap >= 0) AND (chunk_overlap < chunk_size))),
    CONSTRAINT ck_pipeline_config_hash CHECK ((pipeline_config_hash ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT ck_pipeline_dimension CHECK ((embedding_dimension = 1536)),
    CONSTRAINT ck_pipeline_provider CHECK ((provider = 'OPENAI'::text)),
    CONSTRAINT ck_pipeline_settings CHECK ((jsonb_typeof(settings) = 'object'::text)),
    CONSTRAINT ck_pipeline_status CHECK ((status = ANY (ARRAY['PROPOSED'::text, 'PILOT'::text, 'ACTIVE'::text, 'DISABLED'::text])))
);


--
-- Name: processing_tasks; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.processing_tasks (
    processing_task_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid NOT NULL,
    pipeline_config_hash text NOT NULL,
    task_type text NOT NULL,
    source_ref_type text NOT NULL,
    source_ref_id text NOT NULL,
    status text DEFAULT 'PENDING'::text NOT NULL,
    attempt_count integer DEFAULT 0 NOT NULL,
    max_attempts integer DEFAULT 3 NOT NULL,
    available_at timestamp with time zone DEFAULT now() NOT NULL,
    locked_at timestamp with time zone,
    completed_at timestamp with time zone,
    error_code text,
    error_message_sanitized text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    manual_retry_count integer DEFAULT 0 NOT NULL,
    CONSTRAINT ck_processing_tasks_status CHECK ((status = ANY (ARRAY['PENDING'::text, 'RUNNING'::text, 'READY'::text, 'FAILED'::text, 'SKIPPED'::text]))),
    CONSTRAINT ck_processing_tasks_type CHECK ((task_type = ANY (ARRAY['EMBED_EVIDENCE'::text, 'ANALYZE_VISUAL'::text]))),
    CONSTRAINT processing_tasks_attempt_count_check CHECK ((attempt_count >= 0)),
    CONSTRAINT processing_tasks_manual_retry_count_check CHECK (((manual_retry_count >= 0) AND (manual_retry_count <= 3))),
    CONSTRAINT processing_tasks_max_attempts_check CHECK ((max_attempts > 0))
);


--
-- Name: visual_assets; Type: TABLE; Schema: rag; Owner: -
--

CREATE TABLE rag.visual_assets (
    visual_asset_id uuid DEFAULT uuidv7() NOT NULL,
    ingestion_run_id uuid NOT NULL,
    page_number integer,
    figure_number text,
    asset_type text NOT NULL,
    caption text,
    source_attribution text,
    visual_description text,
    extracted_text text,
    image_hash text NOT NULL,
    asset_storage_ref text,
    processing_status text NOT NULL,
    interpretation_model text,
    interpretation_model_version text,
    interpretation_prompt_version text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_visual_assets_completed_description CHECK (((processing_status <> 'COMPLETED'::text) OR ((visual_description IS NOT NULL) AND (btrim(visual_description) <> ''::text)))),
    CONSTRAINT ck_visual_assets_image_hash CHECK ((btrim(image_hash) <> ''::text)),
    CONSTRAINT ck_visual_assets_page CHECK (((page_number IS NULL) OR (page_number > 0))),
    CONSTRAINT ck_visual_assets_status CHECK ((processing_status = ANY (ARRAY['PENDING'::text, 'COMPLETED'::text, 'FAILED'::text]))),
    CONSTRAINT ck_visual_assets_type CHECK ((asset_type = ANY (ARRAY['MAP'::text, 'CHART'::text, 'TABLE'::text, 'DIAGRAM'::text, 'PHOTO'::text, 'ILLUSTRATION'::text, 'OTHER'::text])))
);


--
-- Name: ai_usage_events ai_usage_events_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ai_usage_events
    ADD CONSTRAINT ai_usage_events_pkey PRIMARY KEY (usage_event_id);


--
-- Name: chat_turns chat_turns_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chat_turns
    ADD CONSTRAINT chat_turns_pkey PRIMARY KEY (turn_id);


--
-- Name: chunk_embeddings chunk_embeddings_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunk_embeddings
    ADD CONSTRAINT chunk_embeddings_pkey PRIMARY KEY (embedding_id);


--
-- Name: chunks chunks_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT chunks_pkey PRIMARY KEY (chunk_id);


--
-- Name: creators creators_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.creators
    ADD CONSTRAINT creators_pkey PRIMARY KEY (creator_id);


--
-- Name: document_creators document_creators_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_creators
    ADD CONSTRAINT document_creators_pkey PRIMARY KEY (document_creator_id);


--
-- Name: document_families document_families_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_families
    ADD CONSTRAINT document_families_pkey PRIMARY KEY (document_family_id);


--
-- Name: document_files document_files_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_files
    ADD CONSTRAINT document_files_pkey PRIMARY KEY (document_file_id);


--
-- Name: document_identifiers document_identifiers_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_identifiers
    ADD CONSTRAINT document_identifiers_pkey PRIMARY KEY (document_identifier_id);


--
-- Name: document_public_links document_public_links_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_public_links
    ADD CONSTRAINT document_public_links_pkey PRIMARY KEY (document_file_id);


--
-- Name: document_versions document_versions_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT document_versions_pkey PRIMARY KEY (document_version_id);


--
-- Name: evidence_units evidence_units_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.evidence_units
    ADD CONSTRAINT evidence_units_pkey PRIMARY KEY (evidence_unit_id);


--
-- Name: extracted_tables extracted_tables_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.extracted_tables
    ADD CONSTRAINT extracted_tables_pkey PRIMARY KEY (table_id);


--
-- Name: ingestion_runs ingestion_runs_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ingestion_runs
    ADD CONSTRAINT ingestion_runs_pkey PRIMARY KEY (ingestion_run_id);


--
-- Name: manual_processing_control manual_processing_control_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.manual_processing_control
    ADD CONSTRAINT manual_processing_control_pkey PRIMARY KEY (ingestion_run_id);


--
-- Name: openai_embeddings openai_embeddings_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.openai_embeddings
    ADD CONSTRAINT openai_embeddings_pkey PRIMARY KEY (embedding_id);


--
-- Name: openai_visual_assets openai_visual_assets_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.openai_visual_assets
    ADD CONSTRAINT openai_visual_assets_pkey PRIMARY KEY (visual_asset_id);


--
-- Name: page_extractions page_extractions_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.page_extractions
    ADD CONSTRAINT page_extractions_pkey PRIMARY KEY (page_extraction_id);


--
-- Name: page_visuals page_visuals_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.page_visuals
    ADD CONSTRAINT page_visuals_pkey PRIMARY KEY (page_visual_id);


--
-- Name: pilot_results pilot_results_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.pilot_results
    ADD CONSTRAINT pilot_results_pkey PRIMARY KEY (pilot_result_id);


--
-- Name: pipeline_configurations pipeline_configurations_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.pipeline_configurations
    ADD CONSTRAINT pipeline_configurations_pkey PRIMARY KEY (pipeline_config_hash);


--
-- Name: chunk_visual_assets pk_chunk_visual_assets; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunk_visual_assets
    ADD CONSTRAINT pk_chunk_visual_assets PRIMARY KEY (chunk_id, visual_asset_id);


--
-- Name: processing_tasks processing_tasks_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.processing_tasks
    ADD CONSTRAINT processing_tasks_pkey PRIMARY KEY (processing_task_id);


--
-- Name: chunk_embeddings uq_chunk_embeddings_chunk_config; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunk_embeddings
    ADD CONSTRAINT uq_chunk_embeddings_chunk_config UNIQUE (chunk_id, embedding_config_hash);


--
-- Name: chunks uq_chunks_run_chunk; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT uq_chunks_run_chunk UNIQUE (ingestion_run_id, chunk_id);


--
-- Name: chunks uq_chunks_run_index; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT uq_chunks_run_index UNIQUE (ingestion_run_id, chunk_index);


--
-- Name: document_creators uq_document_creators_version_creator_role; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_creators
    ADD CONSTRAINT uq_document_creators_version_creator_role UNIQUE (document_version_id, creator_id, role);


--
-- Name: document_files uq_document_files_sha256; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_files
    ADD CONSTRAINT uq_document_files_sha256 UNIQUE (file_sha256);


--
-- Name: document_identifiers uq_document_identifiers_version_type_value; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_identifiers
    ADD CONSTRAINT uq_document_identifiers_version_type_value UNIQUE (document_version_id, identifier_type, normalized_value);


--
-- Name: evidence_units uq_evidence_units_source; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.evidence_units
    ADD CONSTRAINT uq_evidence_units_source UNIQUE (ingestion_run_id, pipeline_config_hash, source_ref_type, source_ref_id, sequence_index);


--
-- Name: extracted_tables uq_extracted_tables_page_index_config; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.extracted_tables
    ADD CONSTRAINT uq_extracted_tables_page_index_config UNIQUE (page_extraction_id, table_index_on_page, pipeline_config_hash);


--
-- Name: ingestion_runs uq_ingestion_runs_file_run; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ingestion_runs
    ADD CONSTRAINT uq_ingestion_runs_file_run UNIQUE (document_file_id, ingestion_run_id);


--
-- Name: openai_embeddings uq_openai_embeddings_evidence_config; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.openai_embeddings
    ADD CONSTRAINT uq_openai_embeddings_evidence_config UNIQUE (evidence_unit_id, embedding_config_hash);


--
-- Name: openai_visual_assets uq_openai_visual_asset_occurrence; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.openai_visual_assets
    ADD CONSTRAINT uq_openai_visual_asset_occurrence UNIQUE (page_extraction_id, asset_index_on_page, pipeline_config_hash);


--
-- Name: page_extractions uq_page_extractions_run_page_config; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.page_extractions
    ADD CONSTRAINT uq_page_extractions_run_page_config UNIQUE (ingestion_run_id, pdf_page_number, pipeline_config_hash);


--
-- Name: page_visuals uq_page_visuals_run_page_config; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.page_visuals
    ADD CONSTRAINT uq_page_visuals_run_page_config UNIQUE (ingestion_run_id, page_number, embedding_config_hash);


--
-- Name: processing_tasks uq_processing_tasks_source; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.processing_tasks
    ADD CONSTRAINT uq_processing_tasks_source UNIQUE (ingestion_run_id, pipeline_config_hash, task_type, source_ref_type, source_ref_id);


--
-- Name: visual_assets uq_visual_assets_run_asset; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.visual_assets
    ADD CONSTRAINT uq_visual_assets_run_asset UNIQUE (ingestion_run_id, visual_asset_id);


--
-- Name: visual_assets visual_assets_pkey; Type: CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.visual_assets
    ADD CONSTRAINT visual_assets_pkey PRIMARY KEY (visual_asset_id);


--
-- Name: chat_turns_session_order_idx; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX chat_turns_session_order_idx ON rag.chat_turns USING btree (session_id, turn_order DESC);


--
-- Name: chat_turns_session_recent_idx; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX chat_turns_session_recent_idx ON rag.chat_turns USING btree (session_id, created_at DESC, turn_id DESC);


--
-- Name: chat_turns_turn_order_uidx; Type: INDEX; Schema: rag; Owner: -
--

CREATE UNIQUE INDEX chat_turns_turn_order_uidx ON rag.chat_turns USING btree (turn_order);


--
-- Name: idx_ai_usage_events_run; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_ai_usage_events_run ON rag.ai_usage_events USING btree (ingestion_run_id, operation, created_at);


--
-- Name: idx_chunk_embeddings_config_status; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_chunk_embeddings_config_status ON rag.chunk_embeddings USING btree (embedding_config_hash, status);


--
-- Name: idx_chunk_visual_assets_visual; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_chunk_visual_assets_visual ON rag.chunk_visual_assets USING btree (visual_asset_id);


--
-- Name: idx_chunks_content_sha256; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_chunks_content_sha256 ON rag.chunks USING btree (content_sha256);


--
-- Name: idx_creators_normalized_name; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_creators_normalized_name ON rag.creators USING btree (normalized_name);


--
-- Name: idx_document_creators_creator; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_document_creators_creator ON rag.document_creators USING btree (creator_id);


--
-- Name: idx_document_families_normalized_title; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_document_families_normalized_title ON rag.document_families USING btree (normalized_title);


--
-- Name: idx_document_files_version; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_document_files_version ON rag.document_files USING btree (document_version_id);


--
-- Name: idx_document_identifiers_lookup; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_document_identifiers_lookup ON rag.document_identifiers USING btree (identifier_type, normalized_value);


--
-- Name: idx_document_versions_family; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_document_versions_family ON rag.document_versions USING btree (document_family_id);


--
-- Name: idx_evidence_units_content_sha; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_evidence_units_content_sha ON rag.evidence_units USING btree (content_sha256);


--
-- Name: idx_evidence_units_run_config; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_evidence_units_run_config ON rag.evidence_units USING btree (ingestion_run_id, pipeline_config_hash, source_type, sequence_index);


--
-- Name: idx_ingestion_runs_incoming_sha256; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_ingestion_runs_incoming_sha256 ON rag.ingestion_runs USING btree (incoming_sha256);


--
-- Name: idx_ingestion_runs_status; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_ingestion_runs_status ON rag.ingestion_runs USING btree (run_status);


--
-- Name: idx_openai_embeddings_config_status; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_openai_embeddings_config_status ON rag.openai_embeddings USING btree (embedding_config_hash, status);


--
-- Name: idx_openai_embeddings_hnsw_cosine; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_openai_embeddings_hnsw_cosine ON rag.openai_embeddings USING hnsw (embedding public.vector_cosine_ops) WHERE (status = 'READY'::text);


--
-- Name: idx_openai_visual_assets_cache; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_openai_visual_assets_cache ON rag.openai_visual_assets USING btree (cache_key, status);


--
-- Name: idx_openai_visual_assets_work; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_openai_visual_assets_work ON rag.openai_visual_assets USING btree (pipeline_config_hash, status, ingestion_run_id);


--
-- Name: idx_page_extractions_run_status; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_page_extractions_run_status ON rag.page_extractions USING btree (ingestion_run_id, pipeline_config_hash, status, pdf_page_number);


--
-- Name: idx_page_visuals_run_status; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_page_visuals_run_status ON rag.page_visuals USING btree (ingestion_run_id, embedding_config_hash, status);


--
-- Name: idx_processing_tasks_claim; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_processing_tasks_claim ON rag.processing_tasks USING btree (task_type, status, available_at, created_at);


--
-- Name: idx_visual_assets_run_page; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX idx_visual_assets_run_page ON rag.visual_assets USING btree (ingestion_run_id, page_number);


--
-- Name: ix_ingestion_runs_processor_queue; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX ix_ingestion_runs_processor_queue ON rag.ingestion_runs USING btree (processor_available_at, received_at) WHERE ((review_decision = 'APPROVED'::text) AND (run_status = 'PROCESSING'::text) AND (processor_completed_at IS NULL));


--
-- Name: manual_processing_control_state_idx; Type: INDEX; Schema: rag; Owner: -
--

CREATE INDEX manual_processing_control_state_idx ON rag.manual_processing_control USING btree (state, updated_at);


--
-- Name: uq_document_files_one_primary_per_version; Type: INDEX; Schema: rag; Owner: -
--

CREATE UNIQUE INDEX uq_document_files_one_primary_per_version ON rag.document_files USING btree (document_version_id) WHERE (role = 'PRIMARY'::text);


--
-- Name: uq_document_versions_one_current_per_family; Type: INDEX; Schema: rag; Owner: -
--

CREATE UNIQUE INDEX uq_document_versions_one_current_per_family ON rag.document_versions USING btree (document_family_id) WHERE (status = 'CURRENT'::text);


--
-- Name: creators trg_creators_updated_at; Type: TRIGGER; Schema: rag; Owner: -
--

CREATE TRIGGER trg_creators_updated_at BEFORE UPDATE ON rag.creators FOR EACH ROW EXECUTE FUNCTION rag.touch_updated_at();


--
-- Name: document_families trg_document_families_updated_at; Type: TRIGGER; Schema: rag; Owner: -
--

CREATE TRIGGER trg_document_families_updated_at BEFORE UPDATE ON rag.document_families FOR EACH ROW EXECUTE FUNCTION rag.touch_updated_at();


--
-- Name: document_files trg_document_files_updated_at; Type: TRIGGER; Schema: rag; Owner: -
--

CREATE TRIGGER trg_document_files_updated_at BEFORE UPDATE ON rag.document_files FOR EACH ROW EXECUTE FUNCTION rag.touch_updated_at();


--
-- Name: document_versions trg_document_versions_updated_at; Type: TRIGGER; Schema: rag; Owner: -
--

CREATE TRIGGER trg_document_versions_updated_at BEFORE UPDATE ON rag.document_versions FOR EACH ROW EXECUTE FUNCTION rag.touch_updated_at();


--
-- Name: ai_usage_events ai_usage_events_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ai_usage_events
    ADD CONSTRAINT ai_usage_events_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: ai_usage_events ai_usage_events_processing_task_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ai_usage_events
    ADD CONSTRAINT ai_usage_events_processing_task_id_fkey FOREIGN KEY (processing_task_id) REFERENCES rag.processing_tasks(processing_task_id) ON DELETE RESTRICT;


--
-- Name: document_public_links document_public_links_document_file_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_public_links
    ADD CONSTRAINT document_public_links_document_file_id_fkey FOREIGN KEY (document_file_id) REFERENCES rag.document_files(document_file_id);


--
-- Name: evidence_units evidence_units_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.evidence_units
    ADD CONSTRAINT evidence_units_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: evidence_units evidence_units_pipeline_config_hash_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.evidence_units
    ADD CONSTRAINT evidence_units_pipeline_config_hash_fkey FOREIGN KEY (pipeline_config_hash) REFERENCES rag.pipeline_configurations(pipeline_config_hash) ON DELETE RESTRICT;


--
-- Name: extracted_tables extracted_tables_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.extracted_tables
    ADD CONSTRAINT extracted_tables_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: extracted_tables extracted_tables_page_extraction_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.extracted_tables
    ADD CONSTRAINT extracted_tables_page_extraction_id_fkey FOREIGN KEY (page_extraction_id) REFERENCES rag.page_extractions(page_extraction_id) ON DELETE RESTRICT;


--
-- Name: extracted_tables extracted_tables_pipeline_config_hash_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.extracted_tables
    ADD CONSTRAINT extracted_tables_pipeline_config_hash_fkey FOREIGN KEY (pipeline_config_hash) REFERENCES rag.pipeline_configurations(pipeline_config_hash) ON DELETE RESTRICT;


--
-- Name: chunk_embeddings fk_chunk_embeddings_chunk; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunk_embeddings
    ADD CONSTRAINT fk_chunk_embeddings_chunk FOREIGN KEY (chunk_id) REFERENCES rag.chunks(chunk_id) ON DELETE RESTRICT;


--
-- Name: chunk_visual_assets fk_chunk_visual_assets_chunk; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunk_visual_assets
    ADD CONSTRAINT fk_chunk_visual_assets_chunk FOREIGN KEY (ingestion_run_id, chunk_id) REFERENCES rag.chunks(ingestion_run_id, chunk_id) ON DELETE RESTRICT;


--
-- Name: chunk_visual_assets fk_chunk_visual_assets_visual; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunk_visual_assets
    ADD CONSTRAINT fk_chunk_visual_assets_visual FOREIGN KEY (ingestion_run_id, visual_asset_id) REFERENCES rag.visual_assets(ingestion_run_id, visual_asset_id) ON DELETE RESTRICT;


--
-- Name: chunks fk_chunks_run; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT fk_chunks_run FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: document_creators fk_document_creators_creator; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_creators
    ADD CONSTRAINT fk_document_creators_creator FOREIGN KEY (creator_id) REFERENCES rag.creators(creator_id) ON DELETE RESTRICT;


--
-- Name: document_creators fk_document_creators_version; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_creators
    ADD CONSTRAINT fk_document_creators_version FOREIGN KEY (document_version_id) REFERENCES rag.document_versions(document_version_id) ON DELETE RESTRICT;


--
-- Name: document_files fk_document_files_active_ingestion_run; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_files
    ADD CONSTRAINT fk_document_files_active_ingestion_run FOREIGN KEY (document_file_id, active_ingestion_run_id) REFERENCES rag.ingestion_runs(document_file_id, ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: document_files fk_document_files_version; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_files
    ADD CONSTRAINT fk_document_files_version FOREIGN KEY (document_version_id) REFERENCES rag.document_versions(document_version_id) ON DELETE RESTRICT;


--
-- Name: document_identifiers fk_document_identifiers_version; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_identifiers
    ADD CONSTRAINT fk_document_identifiers_version FOREIGN KEY (document_version_id) REFERENCES rag.document_versions(document_version_id) ON DELETE RESTRICT;


--
-- Name: document_versions fk_document_versions_family; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT fk_document_versions_family FOREIGN KEY (document_family_id) REFERENCES rag.document_families(document_family_id) ON DELETE RESTRICT;


--
-- Name: document_versions fk_document_versions_superseded_by; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT fk_document_versions_superseded_by FOREIGN KEY (superseded_by_version_id) REFERENCES rag.document_versions(document_version_id) ON DELETE RESTRICT;


--
-- Name: ingestion_runs fk_ingestion_runs_document_file; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ingestion_runs
    ADD CONSTRAINT fk_ingestion_runs_document_file FOREIGN KEY (document_file_id) REFERENCES rag.document_files(document_file_id) ON DELETE RESTRICT;


--
-- Name: ingestion_runs fk_ingestion_runs_matched_file; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ingestion_runs
    ADD CONSTRAINT fk_ingestion_runs_matched_file FOREIGN KEY (matched_existing_file_id) REFERENCES rag.document_files(document_file_id) ON DELETE RESTRICT;


--
-- Name: ingestion_runs fk_ingestion_runs_matched_version; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ingestion_runs
    ADD CONSTRAINT fk_ingestion_runs_matched_version FOREIGN KEY (matched_existing_version_id) REFERENCES rag.document_versions(document_version_id) ON DELETE RESTRICT;


--
-- Name: ingestion_runs fk_ingestion_runs_proposed_family; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ingestion_runs
    ADD CONSTRAINT fk_ingestion_runs_proposed_family FOREIGN KEY (proposed_family_id) REFERENCES rag.document_families(document_family_id) ON DELETE RESTRICT;


--
-- Name: ingestion_runs fk_ingestion_runs_resulting_file; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ingestion_runs
    ADD CONSTRAINT fk_ingestion_runs_resulting_file FOREIGN KEY (resulting_document_file_id) REFERENCES rag.document_files(document_file_id) ON DELETE RESTRICT;


--
-- Name: ingestion_runs fk_ingestion_runs_resulting_version; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.ingestion_runs
    ADD CONSTRAINT fk_ingestion_runs_resulting_version FOREIGN KEY (resulting_document_version_id) REFERENCES rag.document_versions(document_version_id) ON DELETE RESTRICT;


--
-- Name: visual_assets fk_visual_assets_run; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.visual_assets
    ADD CONSTRAINT fk_visual_assets_run FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: manual_processing_control manual_processing_control_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.manual_processing_control
    ADD CONSTRAINT manual_processing_control_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE CASCADE;


--
-- Name: openai_embeddings openai_embeddings_evidence_unit_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.openai_embeddings
    ADD CONSTRAINT openai_embeddings_evidence_unit_id_fkey FOREIGN KEY (evidence_unit_id) REFERENCES rag.evidence_units(evidence_unit_id) ON DELETE RESTRICT;


--
-- Name: openai_visual_assets openai_visual_assets_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.openai_visual_assets
    ADD CONSTRAINT openai_visual_assets_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: openai_visual_assets openai_visual_assets_page_extraction_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.openai_visual_assets
    ADD CONSTRAINT openai_visual_assets_page_extraction_id_fkey FOREIGN KEY (page_extraction_id) REFERENCES rag.page_extractions(page_extraction_id) ON DELETE RESTRICT;


--
-- Name: openai_visual_assets openai_visual_assets_pipeline_config_hash_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.openai_visual_assets
    ADD CONSTRAINT openai_visual_assets_pipeline_config_hash_fkey FOREIGN KEY (pipeline_config_hash) REFERENCES rag.pipeline_configurations(pipeline_config_hash) ON DELETE RESTRICT;


--
-- Name: page_extractions page_extractions_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.page_extractions
    ADD CONSTRAINT page_extractions_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: page_extractions page_extractions_pipeline_config_hash_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.page_extractions
    ADD CONSTRAINT page_extractions_pipeline_config_hash_fkey FOREIGN KEY (pipeline_config_hash) REFERENCES rag.pipeline_configurations(pipeline_config_hash) ON DELETE RESTRICT;


--
-- Name: page_visuals page_visuals_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.page_visuals
    ADD CONSTRAINT page_visuals_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: pilot_results pilot_results_pipeline_config_hash_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.pilot_results
    ADD CONSTRAINT pilot_results_pipeline_config_hash_fkey FOREIGN KEY (pipeline_config_hash) REFERENCES rag.pipeline_configurations(pipeline_config_hash) ON DELETE RESTRICT;


--
-- Name: processing_tasks processing_tasks_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.processing_tasks
    ADD CONSTRAINT processing_tasks_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES rag.ingestion_runs(ingestion_run_id) ON DELETE RESTRICT;


--
-- Name: processing_tasks processing_tasks_pipeline_config_hash_fkey; Type: FK CONSTRAINT; Schema: rag; Owner: -
--

ALTER TABLE ONLY rag.processing_tasks
    ADD CONSTRAINT processing_tasks_pipeline_config_hash_fkey FOREIGN KEY (pipeline_config_hash) REFERENCES rag.pipeline_configurations(pipeline_config_hash) ON DELETE RESTRICT;


--
-- PostgreSQL database dump complete
--

\unrestrict BJk6q4ZLnFVXcmTNUqC0bHUe32WVFJfmoM2Lg8zYUXTOK2grLcyRGocESn4kW8D
