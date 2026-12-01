# RAG Architecture

This documents the architecture for Foundry's "understand this repo" RAG feature — ingesting a codebase, retrieving relevant context, and generating grounded answers.

## Flow

```mermaid
flowchart TD
    A["1. Ingest repo<br/><i>Clone via GitHub API</i>"]
    B["2. AST-aware chunking<br/><i>tree-sitter, code boundaries</i>"]
    C1["3a. Embed chunks<br/><i>Dense vector embeddings</i>"]
    C2["3b. Build knowledge graph<br/><i>Entities & relationships</i>"]
    D1["4a. pgvector store<br/><i>Dense + BM25 index</i>"]
    D2["4b. Graph database<br/><i>Call graph & entity links</i>"]
    E["5. Hybrid retrieval<br/><i>Dense + BM25 + graph traversal</i>"]
    F["6. Re-rank<br/><i>Cross-encoder re-scoring</i>"]
    G["7. Assemble context<br/><i>Chunks + related graph nodes</i>"]
    H["8. Generate answer<br/><i>Citation-backed response</i>"]
    I["9. Eval harness<br/><i>Faithfulness & retrieval quality</i>"]

    A --> B
    B --> C1
    B --> C2
    C1 --> D1
    C2 --> D2
    D1 --> E
    D2 --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I -.tuning feedback.-> F
```

## Design rationale

**AST-aware chunking over fixed-size windows.** Splitting on function and class boundaries (via `tree-sitter`) keeps every chunk semantically complete — a retrieved chunk is a whole function, not an arbitrary slice of one. This directly improves retrieval precision, since the model is never reasoning over a fragment with missing context.

**pgvector over a standalone vector database.** Pinecone, Weaviate, and similar services earn their value at large scale with approximate-nearest-neighbor indexing. `pgvector` gets the same dense + hybrid search capability as a Postgres extension — no separate service, no extra API keys, and it consolidates onto infrastructure the rest of the system already needs for durable storage.

**Hybrid retrieval (dense + BM25) over dense-only.** Dense embeddings are strong for semantic similarity but weak on exact matches — a search for a specific function or variable name can lose to something merely "related" in meaning. Fusing dense retrieval with keyword (BM25) search catches both cases.

**Cross-encoder re-ranking as a second pass.** Initial retrieval (dense + BM25) is optimized for speed across the full index. A cross-encoder scores the query and each candidate chunk together rather than comparing independent embeddings, which is more accurate but too expensive to run over everything — so it re-scores only the top candidates from the first pass.

**Knowledge graph for entity and call relationships.** Some questions aren't answerable from any single chunk — "what calls this function" or "what depends on this class" require structural relationships, not just semantic similarity. A graph over entities and their relationships lets retrieval traverse those connections directly.

**Citation-backed generation.** Every answer is grounded only in retrieved context and cites its sources, rather than letting the model answer from general knowledge — this keeps answers traceable back to actual code.

**Evaluation harness with a feedback loop.** Retrieval and generation quality should be measured, not assumed. Scoring faithfulness (does the answer match the cited context) and retrieval quality (are the right chunks being surfaced) closes the loop back into re-ranker tuning.

## Production-Grade AML RAG Integration

### AML RAG Architecture

The AML-specific Retrieval-Augmented Generation (RAG) extension integrates tightly with the core RAG architecture to support advanced Anti-Money Laundering domain use cases. AML RAG leverages existing ingestion, chunking, and querying modules while introducing AML domain-aware processing for improved precision and recall.

- **Data Ingestion:** AML data ingestion extends `rag/rag_ingest.py` to accommodate AML-specific datasets, including transaction records, entity profiles, and alert logs.
- **AST-Aware Chunking:** Building on `rag/ast_chunker.py`, AML RAG applies domain-specific chunking strategies that consider AML document structures and transaction sequences.
- **Indexing:** AML data chunks are embedded and indexed in the existing `pgvector` store with hybrid dense + BM25 retrieval features.
- **Query Pipeline:** AML queries are served via enhanced agent modules (`qa_agent.py`, `agent.py`) that incorporate AML knowledge and reasoning steps.

The architecture preserves the fidelity and performance benefits of the existing system, while adding domain-specific adaptations for the AML use case.

### AML RAG Data Flow

```mermaid
flowchart TD
    AI["1. Ingest AML datasets<br/><i>Transaction, entity, alert logs</i>"]
    BI["2. AML domain chunking<br/><i>Domain-specific sequence-aware splitting</i>"]
    CI1["3a. Embed AML chunks<br/><i>Dense vector embeddings</i>"]
    CI2["3b. AML knowledge graph<br/><i>Entities & relations</i>"]
    DI1["4a. pgvector store<br/><i>Hybrid dense + BM25 index</i>"]
    DI2["4b. Graph database<br/><i>AML entity & transaction graph</i>"]
    EI["5. Hybrid retrieval<br/><i>Dense + BM25 + graph traversal</i>"]
    FI["6. Cross-encoder re-rank<br/><i>Query and AML chunk alignment</i>"]
    GI["7. Context assembly<br/><i>AML chunks and graph nodes</i>"]
    HI["8. AML answer generation<br/><i>Grounded, citation-backed response</i>"]
    II["9. Evaluation harness<br/><i>Measure faithfulness and retrieval</i>"]

    AI --> BI
    BI --> CI1
    BI --> CI2
    CI1 --> DI1
    CI2 --> DI2
    DI1 --> EI
    DI2 --> EI
    EI --> FI
    FI --> GI
    GI --> HI
    HI --> II
    II -.feedback loop.-> FI
```

### AML RAG Module Usage Instructions

- **Ingestion:** Use `rag/rag_ingest.py` with AML dataset parameters to populate the knowledge base.
- **Chunking:** Utilize `rag/ast_chunker.py` configured with AML chunking logic (via the function `chunk_aml_document`) for domain-aware segmentation.
- **Indexing:** Configure and manage the `pgvector` Postgres extension to index AML embeddings with dense and BM25 support.
- **Querying:** Extend or interface with agent modules (`qa_agent.py`, `agent.py`) to invoke AML RAG query pipelines using the `query_aml_document` function.
- **Testing:** Run enhanced unit and integration tests validating AML RAG components and end-to-end scenarios.
- **Configuration:** Manage AML-specific configuration flags to enable and tune AML RAG features without impacting core RAG workflows.

### Summary

This integration approach ensures scalable, maintainable, and secure deployment of AML-specific knowledge retrieval and generation capabilities within the existing RAG infrastructure, facilitating future AML domain enhancements while preserving overall system robustness.

## Suggested build order

1. **AST-aware chunking** — splits on function/class boundaries instead of raw character windows
2. **pgvector migration** — dense + BM25 hybrid index, also solves ephemeral-disk storage limitations
3. **Hybrid retrieval (dense + BM25)** — meaningful precision gain for exact identifier/name lookups that pure embeddings miss
4. **Re-ranking** — cross-encoder pass over top candidates from hybrid retrieval
5. **Eval harness** — measure faithfulness and retrieval quality before further tuning
6. **Knowledge graph** — entity and call-relationship graph, feeding retrieval and reasoning

