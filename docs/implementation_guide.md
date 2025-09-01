# Blossom Research Agent - Implementation Guide

## Project Structure

```
/blossom
├── docs/                    # Documentation
├── src/                     # Source code
│   ├── core/               # Core components
│   │   ├── kb.py          # Knowledge base operations
│   │   ├── vector_store.py # Vector store management
│   │   └── models.py      # Pydantic models
│   ├── pipeline/           # Pipeline stages
│   │   ├── define.py      # Query definition
│   │   ├── discover.py    # Source discovery
│   │   ├── distill.py     # Content distillation
│   │   ├── validate.py    # Validation logic
│   │   ├── synthesize.py  # Content synthesis
│   │   └── store.py       # Storage operations
│   ├── integrations/       # External APIs
│   │   ├── academic.py    # Academic database clients
│   │   ├── libraries.py   # Digital library clients
│   │   └── archives.py    # Archive access
│   └── utils/             # Shared utilities
├── tests/                  # Test suite
├── kb/                     # Knowledge base
│   └── topics/            # Research topics
├── config/                 # Configuration
└── scripts/               # Utility scripts
```

## MVP Implementation Plan

### Phase 1: Core Infrastructure

1. **Knowledge Base Setup**

   - Implementation: `src/core/kb.py`
   - Features:
     - YAML frontmatter parsing
     - Git integration
     - Markdown processing
     - File management operations

2. **Vector Store Implementation**

   - Implementation: `src/core/vector_store.py`
   - Features:
     - Chroma DB initialization
     - Embedding generation
     - Query interface
     - Index management

3. **Data Models**

   - Implementation: `src/core/models.py`

   ```python
   class ResearchQuery(BaseModel):
       question: str
       sub_questions: List[str]
       domain: ResearchDomain
       topic_type: TopicType

   class Source(BaseModel):
       url: str
       type: SourceType
       publication_date: datetime
       authority_score: float
       peer_reviewed: bool

   class KnowledgeDocument(BaseModel):
       title: str
       content: str
       sources: List[Source]
       methodology: Dict[str, Any]
       validation_info: ValidationInfo
   ```

### Phase 2: Pipeline Stages

1. **Define Stage**

   - Implementation: `src/pipeline/define.py`
   - Features:
     - Query analysis
     - Sub-question generation
     - Research scope definition
     - Human checkpoint integration

2. **Discover Stage**

   - Implementation: `src/pipeline/discover.py`
   - Features:
     - Source type selection
     - Multi-source querying
     - Result aggregation
     - Source metadata extraction

3. **Distill Stage**

   - Implementation: `src/pipeline/distill.py`
   - Features:
     - Content extraction
     - Claim identification
     - Evidence mapping
     - Schema validation

4. **Validate Stage**

   - Implementation: `src/pipeline/validate.py`
   - Features:
     - Semantic similarity checking
     - Claim verification
     - Source credibility assessment
     - Human review interface

5. **Synthesize Stage**

   - Implementation: `src/pipeline/synthesize.py`
   - Features:
     - Content organization
     - Citation formatting
     - Markdown generation
     - Quality checks

6. **Store Stage**
   - Implementation: `src/pipeline/store.py`
   - Features:
     - KB entry creation
     - Git operations
     - Vector store updates
     - Validation logging

### Phase 3: External Integrations

1. **Academic Sources**

   - Implementation: `src/integrations/academic.py`
   - Integrations:
     - JSTOR API client
     - Google Scholar scraper
     - Research Gate API
     - Web of Science integration

2. **Digital Libraries**

   - Implementation: `src/integrations/libraries.py`
   - Integrations:
     - Internet Archive API
     - Project Gutenberg access
     - Google Books API
     - HathiTrust API

3. **Reference Sources**
   - Implementation: `src/integrations/archives.py`
   - Integrations:
     - Wikipedia API
     - Britannica API
     - Stanford Encyclopedia
     - National Archives

## Testing Strategy

1. **Unit Tests**

   ```python
   # tests/test_kb.py
   def test_frontmatter_parsing():
       # Test YAML frontmatter extraction

   def test_git_operations():
       # Test KB versioning

   # tests/test_pipeline.py
   def test_query_definition():
       # Test query structuring

   def test_source_discovery():
       # Test source retrieval
   ```

2. **Integration Tests**

   - End-to-end pipeline execution
   - Cross-component interaction
   - API integration verification

3. **Validation Tests**
   - Source quality metrics
   - Content accuracy checks
   - Performance benchmarks

## Configuration

1. **API Keys**

```yaml
# config/api_keys.yaml
jstor:
  api_key: ${JSTOR_API_KEY}
google_books:
  api_key: ${GOOGLE_BOOKS_API_KEY}
```

2. **Pipeline Settings**

```yaml
# config/pipeline.yaml
stages:
  discover:
    min_sources: 3
    timeout: 30
    trusted_domains:
      - "wikipedia.org"
      - "britannica.com"
      - "arxiv.org"
      - "nature.com"
    relevant_keywords:
      - "introduction"
      - "review"
      - "analysis"
      - "case study"
      - "overview"
  validate:
    similarity_threshold: 0.8
```

**trusted_domains**: List of domains considered authoritative for the current research topic. Used to generate site-specific search queries and filter results.

**relevant_keywords**: List of keywords relevant to the research topic. Used to generate keyword-specific search queries and filter results for relevance.

## Development Workflow

1. **Setup Environment**

   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Run Tests**

   ```bash
   pytest tests/
   ```

3. **Local Development**
   ```bash
   python -m src.main --query "research question"
   ```

## MVP Success Criteria

1. **Functional Requirements**

   - Successfully process research queries
   - Generate validated knowledge documents
   - Store and retrieve from KB
   - Human checkpoint integration

2. **Performance Metrics**

   - Query processing < 5 minutes
   - Source retrieval < 30 seconds
   - KB search < 1 second
   - Validation accuracy > 95%

3. **Quality Checks**
   - Source diversity
   - Citation accuracy
   - Content completeness
   - Human oversight compliance
