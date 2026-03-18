"""Cross-encoder reranker — scores (query, document) pairs for true relevance."""

import logging

from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)

# Load model once at import time (~22MB, runs on CPU)
_model = None


def _get_model() -> CrossEncoder:
    global _model
    if _model is None:
        logger.info("Loading cross-encoder model (first request only)...")
        _model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2", device="cpu")
        logger.info("Cross-encoder model loaded.")
    return _model


def rerank(question: str, candidates: list[dict], top_n: int = 5) -> list[dict]:
    """Rerank candidates using cross-encoder relevance scoring.

    Each candidate must have 'question' and 'answer' keys.
    Returns candidates sorted by cross-encoder score (descending), with
    'ce_score' and 'ce_rank' added to each.
    """
    if not candidates:
        return candidates

    model = _get_model()

    # Build (query, passage) pairs — combine QA question + answer as the passage
    pairs = [
        (question, f"{c['question']} {c['answer']}")
        for c in candidates
    ]

    # Score all pairs in one batch (~50-100ms for 5-20 pairs on CPU)
    scores = model.predict(pairs, show_progress_bar=False)

    # Attach scores and sort
    for i, c in enumerate(candidates):
        c["ce_score"] = float(scores[i])
        c["ce_rank_original"] = i + 1  # rank before reranking

    reranked = sorted(candidates, key=lambda x: x["ce_score"], reverse=True)

    for i, c in enumerate(reranked):
        c["ce_rank"] = i + 1

    return reranked[:top_n]
