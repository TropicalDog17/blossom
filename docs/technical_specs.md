# Technical Specification — Research Agent MVP (Self-Usage, Human-in-the-Loop)

## Objective

Develop a reproducible research agent that:

- Transforms raw queries into validated, citation-backed knowledge documents across multiple domains:
  - Historical and cultural analysis
  - Scientific concepts and theories
  - Philosophical ideas and debates
  - Social and political phenomena
  - Arts and humanities topics
- Stores outputs in a Git-backed knowledge base with vector embeddings
- Operates under test-driven constraints with measurable accuracy, latency, and coverage
- Embeds human oversight at critical stages to ensure reliability and prevent hallucination
- Adapts source selection and validation based on research context

---

## Architecture

### Components

1. **Knowledge Base (KB)**

   - Format: Markdown with YAML frontmatter
   - Fields:
     ```yaml
     title: string
     date: date
     tags: string[]
     domain: historical|scientific|philosophical|cultural|social
     topic_type: concept|theory|analysis|review
     sources:
       - url: string
         type: primary|secondary|tertiary
         publication_date: date
         authority_score: float
         peer_reviewed: boolean
     methodology:
       - approach: string
       - limitations: string[]
     last_validated: date
     validation_method: string
     ```
   - Directory: `/kb/topics/<slug>.md`
   - Versioning: Git commit per entry with hash reference
   - Freshness tracking: Automated checks for outdated technical content

2. **Vector Store**

   - Engine: Chroma (local).
   - Embeddings: `text-embedding-3-small` or equivalent.
   - Updated on each new KB entry.
   - Retrieval SLA: <1s.

3. **Framework**

   - Orchestration: LlamaIndex sequential pipeline.
   - Enforced schemas: Pydantic models for every stage output.
   - Human-in-the-loop: checkpoints on **Define**, **Discover**, **Validate**, **Synthesize**.

4. **Models**

   - Light models: GPT-4o-mini, Claude Haiku (fast/cheap tasks: discovery, claim extraction).
   - Heavy models: GPT-4o, Claude Sonnet (high-accuracy tasks: validation, synthesis).

5. **Source APIs & Integrations**
   - Academic Databases:
     - JSTOR API
     - Google Scholar
     - Research Gate
     - Web of Science
   - Digital Libraries:
     - Internet Archive
     - Project Gutenberg
     - Google Books API
     - HathiTrust Digital Library
   - Encyclopedia & Reference:
     - Wikipedia API
     - Britannica API
     - Stanford Encyclopedia of Philosophy
   - Archival Sources:
     - National Archives API
     - Digital Archive Repositories
     - University Special Collections
   - Reference Management:
     - Zotero/Mendeley integration
     - Citation formatting tools

---

## Data Flow

1. **Define**

   - Input: raw query.
   - Output: JSON
     ```json
     {
       "research_question": "...",
       "sub_questions": ["..."],
       "deliverable_type": "...",
       "success_criteria": "..."
     }
     ```
   - Human checkpoint: approve or refine structure.

2. **Discover**

   - Input: sub-questions.
   - Process:
     - Determine research context (technical, academic, community, general)
     - Query appropriate sources based on context
     - Collect ≥3 unique sources per sub-question (if available)
     - Validate source freshness (especially for technical content)
   - Output: array of metadata objects:
     ```json
     [
       {
         "title": "...",
         "link": "...",
         "snippet": "...",
         "source_type": "technical|academic|community|general",
         "freshness": "2024-03-21",
         "relevance_score": 0.95
       }
     ]
     ```
   - Human checkpoint:
     - Filter irrelevant/low-quality sources
     - Verify source type appropriateness
     - Check content freshness for technical topics

3. **Distill**

   - Input: source text.
   - Output claims:
     ```json
     { "claim": "...", "evidence": "...", "source": "..." }
     ```
   - Schema enforcement: each claim must map to direct evidence.

4. **Validate**

   - Process:
     - Cosine similarity ≥0.8 between claim and evidence.
     - LLM verifier for semantic alignment.
   - Output: `{claim, result: "Supported"|"Unsupported"}`
   - Human checkpoint: review borderline or unsupported claims.

5. **Synthesize**

   - Aggregate supported claims into Markdown.
   - Format: narrative with inline `[source: link]` citations.
   - Unsupported claims → appendix.
   - Human checkpoint: review before storage.

6. **Store**
   - Save Markdown in `/kb/topics/<slug>.md`.
   - Commit to Git (`git add/commit/push`).
   - Extract text → generate embeddings → update Chroma index.
   - Verify new doc retrievable <1s.

## Workflow Control

### Execution Modes

The system operates in two modes:

1. **Autonomous Mode**

   - Agent runs the full Define → Discover → Distill → Validate → Synthesize → Store pipeline.
   - Suitable for low-risk queries (e.g., fact retrieval, literature summaries).
   - Human-in-the-loop checkpoints are bypassed unless errors or threshold failures occur.

2. **Supervised Mode**
   - Default mode for research tasks with novelty or impact.
   - Pipeline pauses at predefined checkpoints awaiting human approval.

---

### Human-in-the-Loop Checkpoints

1. **Define Stage**

   - Pause after structuring query into JSON.
   - Present `research_question` + `sub_questions`.
   - Human options: **approve**, **edit**, or **reject/terminate**.

2. **Discover Stage**

   - Present list of candidate sources with metadata (title, link, snippet).
   - Human options: **approve all**, **deselect**, **add manual sources**.

3. **Validate Stage**

   - Show borderline claims (cosine similarity 0.75–0.8 or conflicting verdicts).
   - Human options: **mark Supported**, **mark Unsupported**, **defer to appendix**.

4. **Synthesize Stage**
   - Present draft Markdown with citations.
   - Human options: **approve**, **edit inline**, **reject synthesis and retry**.

---

### Control Interfaces

- **CLI Mode**
  - Prompts at checkpoints (`[y/n/edit]` style).
  - Inline editing for JSON or Markdown via text editor (default: `$EDITOR`).
- **Web Dashboard (optional)**

  - Simple Flask/FastAPI front-end.
  - Approvals, edits, and rejections handled via form interface.
  - Audit log stored in `/logs`.

- **Git Workflow**
  - Each completed synthesis committed as a new branch (`topic/<slug>`).
  - Human merges into `main` after review.
  - Failed pipelines remain as draft branches with logs.

---

### Failure & Recovery

- **Stage Failure**

  - On schema violation, system retries up to `N` times.
  - If still failing, pauses for human intervention.

- **Partial Pipeline**

  - If Define/Discover complete but later stages fail, intermediate artifacts stored under `/tmp/<slug>`.
  - Human can restart pipeline from any stage.

- **Threshold Enforcement**
  - If evaluation metrics (coverage, precision) fall below thresholds, pipeline pauses for manual review regardless of mode.

---

### Audit & Traceability

- All human decisions logged with timestamp, stage, and action.
- Logs stored in `/logs/<date>.jsonl`.
- Each KB entry linked to its approval trail in Git commit message:

---

## Evaluation Framework

### Metrics

- **Coverage**: ≥80% of sub-questions have ≥3 distinct sources.
- **Distillation Accuracy**: ≥90% of claims correctly paired with evidence.
- **Validation Precision**: ≥95% correct classification of Supported/Unsupported.
- **Synthesis Integrity**: 100% of claims in final Markdown cited.
- **Retrieval Latency**: <1s for KB search.
- **Human Audit Compliance**: 100% of checkpoints reviewed.

### Testing (TDD)

- **Unit tests**: each stage enforces schema compliance.
- **Integration tests**: end-to-end pipeline produces Markdown with citations.
- **Regression tests**: previously solved queries must remain reproducible after updates.

---

## Directory Layout

```yaml
/research-agent
/kb
/topics
2025-09-01-bittensor-consensus.md
index.md
/tests
test_define.py
test_discover.py
test_distill.py
test_validate.py
test_synthesize.py
test_store.py
/src
define.py
discover.py
distill.py
validate.py
synthesize.py
store.py
config.yaml
```

## Execution Pipeline

1. `define.py` → structured query.
2. `discover.py` → retrieve sources.
3. `distill.py` → extract claims.
4. `validate.py` → classify claims.
5. `synthesize.py` → compile Markdown.
6. `store.py` → save + commit + index.
7. Human checkpoints interleaved as defined.
8. LlamaIndex orchestrates steps.

---

## Future Extensions

- PDF ingestion (papers, reports).
- Citation graph across notes.
- Automatic reliability scoring (per-source trust).
- Multi-agent branching workflows (LangChain).
