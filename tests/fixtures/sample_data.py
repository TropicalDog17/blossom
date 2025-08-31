"""Sample test data for various test cases."""

SAMPLE_KB_DOCUMENT = """---
title: Test Document
date: 2024-03-20
tags: [test, sample]
sources: 
  - https://example.com/test
reliability: high
---

# Test Document

This is a sample document for testing the KB functionality.

## Section 1

Sample content for testing.

## Section 2

More sample content."""

SAMPLE_QUERY = {
    "research_question": "What is the impact of AI on healthcare?",
    "sub_questions": [
        "How is AI used in medical diagnosis?",
        "What are the ethical concerns of AI in healthcare?",
        "How does AI improve patient care efficiency?"
    ],
    "deliverable_type": "comprehensive_report",
    "success_criteria": "Cover all sub-questions with at least 3 reliable sources each"
}

SAMPLE_VECTOR = {
    "text": "AI has revolutionized medical diagnosis through advanced image recognition",
    "metadata": {
        "source": "https://example.com/ai-healthcare",
        "date": "2024-03-20",
        "reliability": "high"
    },
    "embedding": [0.1, 0.2, 0.3, 0.4, 0.5]  # Simplified embedding for testing
}
