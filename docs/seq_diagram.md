```mermaid
sequenceDiagram
participant User
participant CLI
participant DefineStage
participant DiscoverStage
participant LLM
participant SearchClient
participant KnowledgeBase
participant VectorStore

    User->>CLI: research query
    CLI->>CLI: load_config()
    CLI->>KnowledgeBase: initialize
    CLI->>VectorStore: initialize

    CLI->>DefineStage: process(query)
    DefineStage->>LLM: complete(query_template)
    LLM-->>DefineStage: structured_query
    DefineStage-->>CLI: structured_query

    alt user feedback needed
        CLI->>User: show structured query
        User->>CLI: provide feedback
        CLI->>DefineStage: refine(structured_query, feedback)
        DefineStage->>LLM: complete(refine_template)
        LLM-->>DefineStage: refined_query
        DefineStage-->>CLI: refined_query
    end

    CLI->>DiscoverStage: process(structured_query)
    DiscoverStage->>SearchClient: search(query)
    SearchClient-->>DiscoverStage: search_results

    loop for each result
        DiscoverStage->>DiscoverStage: fetch_source_metadata()
        DiscoverStage->>LLM: calculate_relevance()
        LLM-->>DiscoverStage: relevance_score
    end

    DiscoverStage->>DiscoverStage: deduplicate_sources()
    DiscoverStage->>DiscoverStage: rank_sources()
    DiscoverStage->>DiscoverStage: analyze_coverage()

    alt coverage gaps exist
        DiscoverStage->>SearchClient: fill_coverage_gaps()
        SearchClient-->>DiscoverStage: additional_sources
        DiscoverStage->>DiscoverStage: rank_sources()
    end

    DiscoverStage-->>CLI: sources_result
    CLI->>User: display results
```
