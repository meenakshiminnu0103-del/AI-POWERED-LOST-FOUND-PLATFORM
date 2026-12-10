"""Agent 2: Description Analysis Agent.
Extracts semantic keywords, expands domain synonyms, generates text embeddings,
and computes semantic similarity across descriptions even when wording differs.
"""
import hashlib
import json
import math
import re
from typing import Any, Optional

from backend.agents.state import MatchingWorkflowState, log_agent_execution, timed_step
from backend.config import settings
from backend.models.database import db_session, new_uuid, now_iso, parse_json_field

STOPWORDS = {
    "the", "and", "with", "near", "from", "that", "this", "have", "been", "was",
    "were", "for", "into", "onto", "left", "around", "about", "some", "very",
    "item", "lost", "found", "reported", "inside", "outside", "there", "has",
}

SEMANTIC_SYNONYMS: dict[str, list[str]] = {
    "backpack": ["school", "bag", "rucksack", "knapsack", "daypack"],
    "school": ["backpack", "bag", "campus"],
    "bag": ["backpack", "school", "tote", "satchel"],
    "student": ["college", "university", "campus"],
    "college": ["student", "university", "campus"],
    "id": ["identification", "card", "badge", "pass"],
    "card": ["id", "identification", "badge"],
    "water": ["bottle", "flask", "thermos", "hydration"],
    "bottle": ["water", "flask", "thermos", "insulated"],
    "earbuds": ["earphones", "headphones", "airpods", "wireless", "audio", "case"],
    "airpods": ["earbuds", "earphones", "wireless", "case"],
    "case": ["cover", "pouch", "shell", "charging"],
    "notebook": ["book", "spiral", "notes", "journal", "register"],
    "mathematics": ["math", "calculus", "algebra", "notebook"],
    "math": ["mathematics", "calculus", "notebook"],
    "mobile": ["phone", "smartphone", "cellphone", "electronic", "device"],
    "phone": ["mobile", "smartphone", "electronic", "device"],
    "smartphone": ["mobile", "phone", "electronic", "device"],
    "electronic": ["device", "phone", "mobile", "gadget"],
    "device": ["electronic", "phone", "mobile", "gadget"],
    "keychain": ["keyring", "tag", "charm", "zipper"],
    "blue": ["cobalt", "navy", "azure"],
    "black": ["dark", "charcoal", "matte"],
}


def tokenize_semantic(text: str) -> tuple[list[str], list[str]]:
    raw_words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 1 and w not in STOPWORDS]
    base_keywords = list(dict.fromkeys(raw_words))
    expanded = list(base_keywords)
    for w in base_keywords:
        expanded.extend(SEMANTIC_SYNONYMS.get(w, []))
    return base_keywords, list(dict.fromkeys(expanded))


def _hash_embedding(tokens: list[str], dim: int = 64) -> list[float]:
    vec = [0.0] * dim
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        for i in range(dim):
            vec[i] += ((digest[i % len(digest)] / 255.0) - 0.5) * 2.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 5) for v in vec]


def _openai_embedding(text: str) -> Optional[list[float]]:
    if not settings.is_openai_configured:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        resp = client.embeddings.create(model=settings.OPENAI_EMBEDDING_MODEL, input=text[:3000])
        return resp.data[0].embedding
    except Exception:
        return None


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (na * nb)))


def build_text_profile(item: dict[str, Any], item_type: str) -> dict[str, Any]:
    source_text = " ".join(
        filter(
            None,
            [
                item.get("item_name"),
                item.get("category"),
                item.get("description"),
                item.get("colour"),
                item.get("brand"),
                item.get("distinguishing_features"),
            ],
        )
    )
    keywords, expanded = tokenize_semantic(source_text)
    live_vec = _openai_embedding(source_text)
    model_used = settings.OPENAI_EMBEDDING_MODEL if live_vec else "demo-semantic-synonym-v1"
    embedding = live_vec or _hash_embedding(expanded)

    col_name = "lost_item_id" if item_type == "lost" else "found_item_id"
    with db_session() as conn:
        existing = conn.execute(
            f"SELECT id FROM text_embeddings WHERE item_type = ? AND {col_name} = ?",
            (item_type, item["id"]),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE text_embeddings SET model_name = ?, source_text = ?, keywords_json = ?, embedding_json = ?, updated_at = ? WHERE id = ?",
                (model_used, source_text, json.dumps(keywords), json.dumps(embedding), now_iso(), existing["id"]),
            )
        else:
            conn.execute(
                f"INSERT INTO text_embeddings (id, item_type, {col_name}, model_name, source_text, keywords_json, embedding_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (new_uuid(), item_type, item["id"], model_used, source_text, json.dumps(keywords), json.dumps(embedding), now_iso(), now_iso()),
            )

    return {
        "source_text": source_text,
        "keywords": keywords,
        "expanded_tokens": expanded,
        "embedding": embedding,
        "model_used": model_used,
    }


def compute_description_similarity(
    source_profile: dict[str, Any], candidate_item: dict[str, Any], candidate_type: str
) -> tuple[float, list[str]]:
    cand_profile = build_text_profile(candidate_item, candidate_type)
    vec_sim = _cosine(source_profile["embedding"], cand_profile["embedding"])

    set_a = set(source_profile["expanded_tokens"])
    set_b = set(cand_profile["expanded_tokens"])
    shared = sorted(list(set_a & set_b))
    jaccard = len(shared) / max(1, len(set_a | set_b))

    # Boost score when semantic concepts overlap strongly
    raw_score = (vec_sim * 0.45 + min(1.0, jaccard * 2.1) * 0.55) * 100.0
    score = round(min(98.5, max(8.0, raw_score)), 2)
    return score, shared[:8]


def run_description_analysis_node(state: MatchingWorkflowState) -> MatchingWorkflowState:
    t0 = timed_step()
    source_item = state["source_item"]
    profile = build_text_profile(source_item, state["trigger_type"])
    duration_ms = int((timed_step() - t0) * 1000)

    log_agent_execution(
        workflow_run_id=state["workflow_run_id"],
        agent_name="description_analysis_agent",
        action="extract_semantic_embedding",
        input_summary={"item_id": source_item["id"], "text_length": len(profile["source_text"])},
        output_summary={"keywords": profile["keywords"][:10], "model": profile["model_used"]},
        duration_ms=duration_ms,
    )
    return {**state, "description_analysis": profile}
