# Research Agent Architecture

## System Overview

The Research Agent is a human-in-the-loop system designed to transform raw queries into validated, citation-backed knowledge documents. It specializes in conceptual research across various domains including historical, scientific, philosophical, and cultural topics. The system employs a multi-stage pipeline with AI assistance and human oversight checkpoints to ensure comprehensive and accurate knowledge synthesis.

```mermaid
flowchart TB
    subgraph User["User Interface"]
        CLI["CLI Interface"]
        Web["Web Dashboard<br/>(Optional)"]
    end

    subgraph Pipeline["Research Pipeline"]
        Define["1. Define<br/>Query Structure"]
        Discover["2. Discover<br/>Source Collection"]
        Distill["3. Distill<br/>Claim Extraction"]
        Validate["4. Validate<br/>Claim Verification"]
        Synthesize["5. Synthesize<br/>Content Generation"]
        Store["6. Store<br/>Knowledge Base"]
    end

    subgraph Models["AI Models"]
        LightModels["Light Models<br/>GPT-4o-mini/Claude Haiku<br/>(Discovery/Claims)"]
        HeavyModels["Heavy Models<br/>GPT-4o/Claude Sonnet<br/>(Validation/Synthesis)"]
    end

    subgraph Storage["Storage Layer"]
        KB["Knowledge Base<br/>/kb/topics/*.md"]
        VectorStore["Vector Store<br/>(Chroma)"]
        Git["Git Version Control"]
    end

    subgraph External["External Sources"]
        Academic["Academic Sources<br/>(Papers/Journals)"]
        Books["Digital Libraries<br/>(Books/Publications)"]
        Encyclopedic["Encyclopedic Sources<br/>(Wikipedia/Britannica)"]
        Archives["Historical Archives<br/>(Primary Sources)"]
    end

    User --> Pipeline
    Pipeline --> Models
    Pipeline --> Storage
    Pipeline --> External

    Define --> Discover
    Discover --> Distill
    Distill --> Validate
    Validate --> Synthesize
    Synthesize --> Store

    Store --> KB
    Store --> VectorStore
    Store --> Git

    classDef checkpoint fill:#f9f,stroke:#333,stroke-width:2px
    class Define,Discover,Validate,Synthesize checkpoint
```

## Core Components

### 1. Knowledge Base (KB)

- **Format**: Markdown with YAML frontmatter
- **Location**: `/kb/topics/<slug>.md`
- **Metadata Fields**:
  - title
  - date
  - tags
  - sources
  - reliability
- **Versioning**: Git-backed with commit hash references

### 2. Vector Store

- **Engine**: Chroma (local instance)
- **Embeddings**: text-embedding-3-small
- **Performance**: <1s retrieval SLA
- **Updates**: Automatic with new KB entries

### 3. Framework

- **Orchestration**: LlamaIndex sequential pipeline
- **Schema Validation**: Pydantic models for all stage outputs
- **Execution Modes**:
  - Autonomous (for low-risk queries)
  - Supervised (default for research tasks)
- **Human Checkpoints**: Define, Discover, Validate, Synthesize stages

### 4. AI Models

- **Light Models** (fast/cheap tasks):
  - GPT-4o-mini
  - Claude Haiku
  - Use cases: discovery, claim extraction
- **Heavy Models** (high-accuracy tasks):
  - GPT-4o
  - Claude Sonnet
  - Use cases: validation, synthesis

## Pipeline Stages

### 1. Define Stage

- **Input**: Raw query
- **Output**: Structured JSON with:
  ```json
  {
    "research_question": "...",
    "sub_questions": ["..."],
    "deliverable_type": "...",
    "success_criteria": "..."
  }
  ```
- **Checkpoint**: Human approval/refinement

### 2. Discover Stage

- **Process**: Query diverse knowledge sources based on type:
  - Primary sources: Original documents, historical records, archival materials
  - Secondary sources: Academic journals, books, expert analyses
  - Tertiary sources: Encyclopedias, textbooks, review articles, bibliographies
- **Requirements**:
  - ≥3 unique sources per sub-question
  - Source type matching query context
  - Freshness check for technical content
- **Output**: Source metadata array with relevance scoring
- **Checkpoint**: Source quality and relevance review

### 3. Distill Stage

- **Input**: Source text
- **Output**: Structured claims with evidence
- **Validation**: Direct evidence mapping required
- **Schema**:
  ```json
  {
    "claim": "...",
    "evidence": "...",
    "source": "..."
  }
  ```

### 4. Validate Stage

- **Validation Methods**:
  1. Cosine similarity (≥0.8 threshold)
  2. LLM semantic verification
- **Output**: Supported/Unsupported classification
- **Checkpoint**: Review borderline cases

### 5. Synthesize Stage

- **Format**: Markdown with inline citations
- **Citations**: `[source: link]` format
- **Structure**:
  - Main content: Supported claims
  - Appendix: Unsupported claims
- **Checkpoint**: Final review

### 6. Store Stage

- **Actions**:
  1. Save to KB
  2. Git commit/push
  3. Update vector embeddings
  4. Verify retrieval performance

## Control Interfaces

### CLI Mode

- Checkpoint prompts: `[y/n/edit]`
- Text editor integration via `$EDITOR`
- Command-line feedback

### Web Dashboard (Optional)

- Flask/FastAPI frontend
- Form-based interface
- Audit logging to `/logs`

### Git Workflow

- Branch per topic: `topic/<slug>`
- Human merge to `main`
- Failed pipeline preservation

## Evaluation Framework

### Key Metrics

- Coverage: ≥80% sub-questions with ≥3 sources
- Distillation Accuracy: ≥90%
- Validation Precision: ≥95%
- Synthesis Integrity: 100% citation coverage
- Retrieval Latency: <1s
- Checkpoint Compliance: 100%

### Testing Strategy

- Unit tests: per-stage schema validation
- Integration tests: end-to-end pipeline
- Regression tests: reproducibility checks
