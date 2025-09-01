"""
Typed cross-relevance functions with proper type hints.
"""
from typing import Dict, Any, List, Optional, Callable, Union, Protocol


# Protocol for LLM client
class LLMClient(Protocol):
    def complete(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """Complete a chat completion request."""
        ...


# Type alias for embedding function
EmbeddingFunction = Callable[[str], List[float]]

# Type aliases for cleaner signatures
Source = Dict[str, Any]
Query = Dict[str, Any]
Sources = List[Source]


"""
Typed cross-relevance functions with proper type hints.
"""
from typing import Dict, Any, List, Optional, Callable, Union, Protocol


# Protocol for LLM client
class LLMClient(Protocol):
    def complete(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """Complete a chat completion request."""
        ...


# Type alias for embedding function
EmbeddingFunction = Callable[[str], List[float]]

# Type aliases for cleaner signatures
Source = Dict[str, Any]
Query = Dict[str, Any]
Sources = List[Source]


import re


def fast_keyword_cross_relevance(sources: Sources, query: Query) -> None:
    """Fast cross-question relevance using keyword matching.
    
    Args:
        sources: List of source dictionaries to update in-place
        query: Query dictionary containing sub_questions list
    """
    # Normalize and extract keywords for each sub-question
    question_keywords: List[set[str]] = []
    for question in query["sub_questions"]:
        # Simple normalization: lowercase, remove punctuation, filter length
        normalized = re.sub(r'[^\w\s]', ' ', question.lower())
        keywords = set(word for word in normalized.split() if len(word) > 3)
        question_keywords.append(keywords)
    
    for source in sources:
        # Normalize source title and content
        title = source.get("title", "")
        content = source.get("content", "")
        source_text = f"{title} {content}".lower()
        source_text = re.sub(r'[^\w\s]', ' ', source_text)
        source_words = set(word for word in source_text.split() if len(word) > 3)
        
        for idx, keywords in enumerate(question_keywords):
            if idx not in source.get("sub_questions", []):
                overlap = len(source_words & keywords)
                if overlap >= 2:  # At least 2 matching keywords
                    if "sub_questions" not in source:
                        source["sub_questions"] = []
                    source["sub_questions"].append(idx)
    
    for source in sources:
        if "sub_questions" in source:
            source["sub_questions"].sort()


def llm_cross_relevance(
    sources: Sources, 
    query: Query, 
    llm_client: LLMClient
) -> None:
    """LLM-based cross-question relevance.
    
    Args:
        sources: List of source dictionaries to update in-place
        query: Query dictionary containing research_question and sub_questions
        llm_client: LLM client that implements the complete method
    """
    for source in sources:
        prompt = f"""Which sub-questions does this source address?
        
Research: {query['research_question']}
Questions: {', '.join([f"{i}: {q}" for i, q in enumerate(query['sub_questions'])])}
Source: {source['title']} - {source.get('content', '')[:200]}

Answer with question numbers only (e.g., "0,2,3"):"""
        
        try:
            response = llm_client.complete([{"role": "user", "content": prompt}])
            if isinstance(response, dict) and "choices" in response:
                result = response["choices"][0]["message"]["content"].strip()
                indices = [int(x.strip()) for x in result.split(",") if x.strip().isdigit()]
                source["sub_questions"] = sorted(list(set(indices)))
        except Exception as e:
            print(f"LLM cross-relevance failed: {e}")


def semantic_cross_relevance(
    sources: Sources, 
    query: Query, 
    embedding_func: Optional[EmbeddingFunction] = None,
    similarity_threshold: float = 0.7
) -> None:
    """Semantic similarity-based cross-relevance.
    
    Args:
        sources: List of source dictionaries to update in-place
        query: Query dictionary containing sub_questions list
        embedding_func: Function that takes text and returns embedding vector
        similarity_threshold: Minimum similarity score to consider relevant
    """
    if not embedding_func:
        # Fallback to keyword method
        fast_keyword_cross_relevance(sources, query)
        return
    
    # Get embeddings for questions
    question_embeddings: List[List[float]] = [
        embedding_func(q) for q in query["sub_questions"]
    ]
    
    for source in sources:
        source_text = f"{source['title']} {source.get('content', '')}"
        source_embedding = embedding_func(source_text)
        
        # Calculate similarity with each question
        for idx, q_embedding in enumerate(question_embeddings):
            if idx not in source["sub_questions"]:
                # Cosine similarity (simplified - assumes normalized vectors)
                similarity = sum(a * b for a, b in zip(source_embedding, q_embedding))
                if similarity > similarity_threshold:
                    source["sub_questions"].append(idx)
    
    for source in sources:
        source["sub_questions"].sort()