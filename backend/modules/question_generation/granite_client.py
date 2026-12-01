"""IBM Granite integration via direct HTTP (httpx) - no LangChain/LangGraph.

Flow: prompt -> Granite -> parse JSON -> validate with Pydantic -> return valid questions.
A deterministic offline generator is used when GRANITE_MOCK is on (no API key) so the
whole pipeline can be demoed and tested without network access.
"""
import json
import random
import re
import time
from typing import List, Optional

import httpx
from pydantic import BaseModel, Field, ValidationError, field_validator

from config import settings
from shared.utilities.errors import AppError

_token_cache = {"token": None, "expires": 0.0}


class GeneratedQuestion(BaseModel):
    question: str = Field(min_length=10)
    options: List[str]
    correct_index: int
    explanation: str = ""
    difficulty: str = "medium"

    @field_validator("options")
    @classmethod
    def four_distinct_options(cls, v):
        v = [o.strip() for o in v]
        if len(v) != 4 or any(not o for o in v):
            raise ValueError("exactly 4 non-empty options required")
        if len({o.lower() for o in v}) != 4:
            raise ValueError("options must be distinct")
        return v

    @field_validator("difficulty")
    @classmethod
    def valid_difficulty(cls, v):
        return v if v in ("easy", "medium", "hard") else "medium"

    def model_post_init(self, _):
        if not 0 <= self.correct_index <= 3:
            raise ValueError("correct_index must be between 0 and 3")


DIFFICULTY_GUIDE = {
    "easy": "recall of basic facts and definitions stated directly in the text",
    "medium": "understanding and application of concepts, requiring comprehension of the text",
    "hard": "analysis and inference, with plausible distractors that need careful reasoning",
}


def build_prompt(context: str, n: int, difficulty: str, topic: Optional[str]) -> str:
    topic_line = f"Focus on the topic: {topic}.\n" if topic else ""
    return (
        "You are an expert exam writer. Using ONLY the study material below, write "
        f"{n} multiple-choice questions of {difficulty} difficulty ({DIFFICULTY_GUIDE[difficulty]}).\n"
        f"{topic_line}"
        "Rules: each question has exactly 4 distinct options, exactly one correct; include a short explanation.\n"
        "Respond with ONLY a JSON array, no prose, in this format:\n"
        '[{"question": "...", "options": ["A","B","C","D"], "correct_index": 0, '
        '"explanation": "...", "difficulty": "' + difficulty + '"}]\n\n'
        f"STUDY MATERIAL:\n\"\"\"\n{context}\n\"\"\"\n\nJSON:"
    )


def _get_iam_token() -> str:
    if _token_cache["token"] and time.time() < _token_cache["expires"] - 60:
        return _token_cache["token"]
    resp = httpx.post(
        settings.GRANITE_IAM_URL,
        data={"grant_type": "urn:ibm:params:oauth:grant-type:apikey", "apikey": settings.GRANITE_API_KEY},
        headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30,
    )
    resp.raise_for_status()
    body = resp.json()
    _token_cache.update(token=body["access_token"], expires=time.time() + int(body.get("expires_in", 3600)))
    return _token_cache["token"]


def call_granite(prompt: str) -> str:
    payload = {
        "model_id": settings.GRANITE_MODEL_ID,
        "project_id": settings.GRANITE_PROJECT_ID,
        "input": prompt,
        "parameters": {"decoding_method": "greedy", "max_new_tokens": 1800, "min_new_tokens": 50,
                       "repetition_penalty": 1.05},
    }
    try:
        resp = httpx.post(
            settings.GRANITE_API_URL, json=payload, timeout=120,
            headers={"Authorization": f"Bearer {_get_iam_token()}", "Accept": "application/json"},
        )
        resp.raise_for_status()
        return resp.json()["results"][0]["generated_text"]
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise AppError(502, "AI_SERVICE_ERROR", f"IBM Granite request failed: {exc}")


def parse_questions(raw: str) -> List[GeneratedQuestion]:
    """Extract the JSON array from model output and validate each item; invalid items are dropped."""
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if not match:
        raise AppError(502, "INVALID_AI_RESPONSE", "AI response did not contain a JSON array")
    try:
        items = json.loads(match.group(0))
    except json.JSONDecodeError:
        raise AppError(502, "INVALID_AI_RESPONSE", "AI response contained invalid JSON")
    valid = []
    for item in items if isinstance(items, list) else []:
        try:
            valid.append(GeneratedQuestion(**item))
        except (ValidationError, TypeError, ValueError):
            continue
    if not valid:
        raise AppError(502, "INVALID_AI_RESPONSE", "AI response contained no valid questions")
    return valid


# ---------------- offline generator ----------------
def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if 40 <= len(s.strip()) <= 300]


def mock_generate(context: str, n: int, difficulty: str, seed: int = 7) -> List[GeneratedQuestion]:
    """Cloze-style MCQs built from the source text. Deterministic; used offline/in tests."""
    rng = random.Random(seed)
    sents = _sentences(context)
    rng.shuffle(sents)
    words_pool = list({w for s in sents for w in re.findall(r"[A-Za-z]{5,}", s)})
    out: List[GeneratedQuestion] = []
    for s in sents:
        candidates = [w for w in re.findall(r"[A-Za-z]{6,}", s)]
        if not candidates or len(words_pool) < 8:
            continue
        answer = max(candidates, key=len) if difficulty != "easy" else candidates[0]
        distractors = rng.sample([w for w in words_pool if w.lower() != answer.lower()], 3)
        options = distractors + [answer]
        rng.shuffle(options)
        out.append(GeneratedQuestion(
            question="Which word best completes the statement: " + s.replace(answer, "_____", 1),
            options=options, correct_index=options.index(answer),
            explanation=f'The source text states: "{s}"', difficulty=difficulty,
        ))
        if len(out) >= n:
            break
    if not out:
        raise AppError(422, "INSUFFICIENT_CONTENT", "Not enough text to generate questions from")
    return out


def generate_questions(context: str, n: int, difficulty: str, topic: Optional[str] = None) -> List[GeneratedQuestion]:
    if settings.GRANITE_MOCK:
        return mock_generate(context, n, difficulty)
    return parse_questions(call_granite(build_prompt(context, n, difficulty, topic)))[:n]
