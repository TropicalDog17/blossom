# Blossom MVP TODOs – Next Steps

## Test script

- [ ] Fix test script to activate the correct virtual environment (`venv/bin/activate` instead of `.venv/bin/activate`).
- [ ] Acceptance: Test script should run end-to-end and produce a document for a typical query, or provide a clear, actionable warning if not.
- [ ] Add a check in the script to fail fast and warn if the virtual environment is missing or not activated.

```bash
bash tests/scripts/run_research_test.sh
```

## Known Issues

- Test script fails to activate virtual environment due to incorrect path (`.venv` vs `venv`).
- Pipeline fails to extract claims from sources when content is missing (e.g., PDFs or non-HTML sources).
- No document is produced if no claims are extracted; user only sees a warning.

## 1. Improve Source Discovery

- [ ] Increase the number of sources per sub-question in the config (e.g., set `min_sources_per_question` to 3+).
- [ ] Add fallback logic to relax filtering if not enough sources are found.
- [ ] Consider using more search providers or less strict domain/type filtering for MVP.

## 2. Relax Claim Extraction & Validation

- [x] Lower confidence and relevance thresholds for claim extraction and validation in the config for MVP.
  - Pipeline now uses similarity_threshold=0.5 and confidence_threshold=0.5 for more permissive claim validation.
  - [2024-06-09] CLI run: Pipeline proceeds, but still no claims extracted for the test query. Error message is clear if this happens.
- [ ] Allow synthesis to proceed if at least one claim is extracted, even if not all sub-questions are covered.
- [ ] Add user feedback/warnings if no claims are extracted or validated.

## 3. Robustness & User Experience

- [ ] Add CLI warnings or prompts if coverage is low or no claims are found, suggesting query refinement or config adjustment.
- [ ] Ensure the pipeline can produce a document even with partial results (e.g., partial synthesis, appendix for missing claims).

## 4. Testing & Edge Cases

- [ ] Add unit and integration tests for edge cases:
  - No sources found
  - No claims extracted
  - Only partial coverage
  - Synthesis with minimal claims
- [ ] Add at least one end-to-end test that ensures a document is produced for a typical query.

## 5. Documentation

- [ ] Update user documentation to explain:
  - How to adjust config for more permissive MVP runs
  - How to interpret CLI output and errors
  - How to troubleshoot low coverage or missing claims

## 6. Embedding Generation (Optional for MVP)

- [ ] Replace the placeholder embedding in `StoreStage` with a real embedding using the embedding model in `VectorStore`.

## 7. Demo MVP Test Result [2024-06-09 16:04 UTC]

- [x] Ran the end-to-end pipeline after relaxing thresholds and increasing source count.
- [x] The pipeline now finds more sources per sub-question, but claim extraction failed due to missing 'content' in the discovered sources (likely because the sources are PDFs or have non-standard structure).
- [x] No claims were extracted, so no document was produced. The pipeline now gives a clear error message if this happens.
- [ ] Next: Improve content extraction from sources (especially PDFs or non-HTML) for a more robust demo.
  - [ ] Review and improve PDF extraction logic in `scraper.py` (handle edge cases, extract metadata if possible)
  - [ ] Add support for other non-HTML formats (e.g., DOCX, TXT)
  - [ ] Add fallback logic and user warnings if extraction fails or is partial
  - [ ] Add/expand tests for PDF and non-HTML extraction
  - [ ] Update pipeline to robustly handle sources with improved extraction

---

**Tip:** For MVP, prioritize making the pipeline robust to imperfect data and ensuring it always produces a usable output, even if partial.
