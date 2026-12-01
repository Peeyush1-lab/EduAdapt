"""Duplicate detection: Sentence Transformers when installed, TF-IDF-style cosine fallback otherwise."""
import math
import re
from collections import Counter
from typing import List, Optional, Tuple

from config import settings

_model = None
_model_failed = False


def _get_model():
    global _model, _model_failed
    if _model is None and not _model_failed:
        try:
            from sentence_transformers import SentenceTransformer

            _model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception:  # noqa: BLE001 - package missing or model download unavailable
            _model_failed = True
    return _model


def _bow(text: str) -> Counter:
    return Counter(re.findall(r"[a-z0-9]+", text.lower()))


def _cosine_bow(a: Counter, b: Counter) -> float:
    dot = sum(a[k] * b.get(k, 0) for k in a)
    na, nb = math.sqrt(sum(v * v for v in a.values())), math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def similarities(text: str, others: List[str]) -> List[float]:
    if not others:
        return []
    model = _get_model()
    if model is not None:
        from sentence_transformers import util

        emb = model.encode([text] + others, convert_to_tensor=True)
        return util.cos_sim(emb[0], emb[1:])[0].tolist()
    base = _bow(text)
    return [_cosine_bow(base, _bow(o)) for o in others]


def find_duplicate(text: str, existing: List[Tuple[int, str]]) -> Optional[Tuple[int, float]]:
    """Return (question_id, similarity) of the closest existing question above the threshold."""
    if not existing:
        return None
    sims = similarities(text, [t for _, t in existing])
    best = max(range(len(sims)), key=lambda i: sims[i])
    if sims[best] >= settings.DUPLICATE_THRESHOLD:
        return existing[best][0], round(float(sims[best]), 3)
    return None
