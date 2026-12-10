"""Agent 1: Image Analysis Agent.
Extracts visual characteristics, colors, brands, and computes image similarity.
Uses OpenAI Vision when OPENAI_API_KEY is configured; otherwise runs clearly labelled Demo Mode analysis.
"""
import base64
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Optional

from backend.agents.state import MatchingWorkflowState, log_agent_execution, timed_step
from backend.config import settings
from backend.models.database import db_session, new_uuid, now_iso, parse_json_field


def _cosine_sim(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def _deterministic_visual_vector(tokens: list[str], dim: int = 32) -> list[float]:
    vec = [0.0] * dim
    for tok in tokens:
        digest = hashlib.sha256(tok.lower().encode("utf-8")).digest()
        for i in range(dim):
            vec[i] += ((digest[i % len(digest)] / 255.0) - 0.5) * 2.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 5) for v in vec]


def _openai_vision_extract(image_path: Path, mime_type: str, item: dict[str, Any]) -> Optional[dict[str, Any]]:
    if not settings.is_openai_configured or not image_path.exists() or mime_type == "image/svg+xml":
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        b64_data = base64.b64encode(image_path.read_bytes()).decode("ascii")
        resp = client.chat.completions.create(
            model=settings.OPENAI_VISION_MODEL,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are FindIt's Image Analysis Agent. Extract visible attributes as JSON with keys: "
                        "visual_tags (list of strings), dominant_colors (list of strings), "
                        "detected_brand (string or null), summary (concise 1-sentence visual description)."
                    ),
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Reported category: {item.get('category')}. Title: {item.get('item_name')}"},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_data}"}},
                    ],
                },
            ],
            max_tokens=250,
        )
        return json.loads(resp.choices[0].message.content or "{}")
    except Exception:
        return None


def analyze_item_image(item: dict[str, Any], image_row: Optional[dict[str, Any]]) -> dict[str, Any]:
    """Analyze item image (live Vision API if available, else Demo Mode structured extraction)."""
    tokens: list[str] = []
    for field in ("category", "item_name", "colour", "brand", "distinguishing_features"):
        val = (item.get(field) or "").strip()
        if val:
            tokens.extend([w.lower().strip(".,!?") for w in val.split() if len(w) > 2])

    # Normalize common visual synonyms so "backpack" and "school bag" share visual descriptors
    synonym_map = {
        "backpack": ["bag", "pack", "straps"],
        "school": ["backpack", "bag"],
        "bag": ["backpack", "pack", "straps"],
        "bottle": ["cylinder", "flask", "container"],
        "earbuds": ["wireless", "case", "audio"],
        "airpods": ["earbuds", "wireless", "case"],
        "phone": ["smartphone", "screen", "device", "mobile"],
        "smartphone": ["phone", "screen", "device", "mobile"],
        "electronic": ["device", "gadget", "screen"],
        "id": ["card", "badge", "lanyard"],
        "card": ["id", "badge"],
        "notebook": ["book", "spiral", "pages"],
    }
    expanded = list(tokens)
    for tok in tokens:
        expanded.extend(synonym_map.get(tok, []))

    vision_result = None
    if image_row and image_row.get("storage_path"):
        img_file = settings.BASE_DIR / "backend" / image_row["storage_path"] if hasattr(settings, "BASE_DIR") else (settings.UPLOAD_DIR.parent / image_row["storage_path"])
        vision_result = _openai_vision_extract(img_file, image_row.get("mime_type", "image/png"), item)

    if vision_result:
        tags = vision_result.get("visual_tags", []) or list(dict.fromkeys(expanded))[:10]
        colors = vision_result.get("dominant_colors", []) or ([item["colour"]] if item.get("colour") else [])
        brand = vision_result.get("detected_brand") or item.get("brand")
        summary = vision_result.get("summary") or f"Vision analysis: {', '.join(tags[:5])}"
        mode_note = "live_openai"
    else:
        tags = list(dict.fromkeys(expanded))[:12]
        colors = [c.strip().lower() for c in (item.get("colour") or "").split(",") if c.strip()]
        brand = item.get("brand")
        summary = (
            f"[Demo Mode Visual Extraction] Detected {item.get('category', 'item')} attributes: "
            f"colours={colors or ['unspecified']}, tags={tags[:6]}"
        )
        mode_note = "demo_simulated"

    embedding = _deterministic_visual_vector(tags + colors + ([brand.lower()] if brand else []))

    if image_row and image_row.get("id"):
        with db_session() as conn:
            conn.execute(
                """
                UPDATE item_images
                SET ai_visual_tags = ?, ai_dominant_colors = ?, ai_detected_brand = ?, ai_summary = ?, updated_at = ?
                WHERE id = ?
                """,
                (json.dumps(tags), json.dumps(colors), brand, summary, now_iso(), image_row["id"]),
            )
            existing_emb = conn.execute("SELECT id FROM image_embeddings WHERE image_id = ?", (image_row["id"],)).fetchone()
            if existing_emb:
                conn.execute(
                    "UPDATE image_embeddings SET embedding_json = ?, model_name = ?, updated_at = ? WHERE id = ?",
                    (json.dumps(embedding), f"vision-{mode_note}", now_iso(), existing_emb["id"]),
                )
            else:
                conn.execute(
                    "INSERT INTO image_embeddings (id, image_id, model_name, embedding_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (new_uuid(), image_row["id"], f"vision-{mode_note}", json.dumps(embedding), now_iso(), now_iso()),
                )

    return {
        "visual_tags": tags,
        "dominant_colors": colors,
        "detected_brand": brand,
        "summary": summary,
        "embedding": embedding,
        "mode": mode_note,
    }


def compute_image_similarity(source_analysis: dict[str, Any], candidate_item: dict[str, Any], candidate_image: Optional[dict[str, Any]]) -> float:
    cand_analysis = None
    if candidate_image and candidate_image.get("id"):
        with db_session() as conn:
            emb_row = conn.execute(
                "SELECT embedding_json FROM image_embeddings WHERE image_id = ?",
                (candidate_image["id"],),
            ).fetchone()
        if emb_row:
            cand_tags = parse_json_field(candidate_image.get("ai_visual_tags"), [])
            cand_colors = parse_json_field(candidate_image.get("ai_dominant_colors"), [])
            cand_vec = parse_json_field(emb_row["embedding_json"], [])
            cand_analysis = {"visual_tags": cand_tags, "dominant_colors": cand_colors, "embedding": cand_vec}

    if not cand_analysis:
        cand_analysis = analyze_item_image(candidate_item, candidate_image)

    vec_sim = _cosine_sim(source_analysis.get("embedding", []), cand_analysis.get("embedding", []))
    tags_a = set(source_analysis.get("visual_tags", []))
    tags_b = set(cand_analysis.get("visual_tags", []))
    tag_overlap = len(tags_a & tags_b) / max(1, len(tags_a | tags_b))
    colors_a = set(c.lower() for c in source_analysis.get("dominant_colors", []))
    colors_b = set(c.lower() for c in cand_analysis.get("dominant_colors", []))
    color_bonus = 0.25 if (colors_a and colors_b and (colors_a & colors_b)) else 0.0

    score = (vec_sim * 0.45 + tag_overlap * 0.40 + color_bonus) * 100.0
    if not source_analysis.get("embedding") and not cand_analysis.get("embedding"):
        return 50.0
    return round(min(99.0, max(12.0, score * 1.15)), 2)


def run_image_analysis_node(state: MatchingWorkflowState) -> MatchingWorkflowState:
    t0 = timed_step()
    source_item = state["source_item"]
    source_image = state.get("source_image")
    analysis = analyze_item_image(source_item, source_image)

    duration_ms = int((timed_step() - t0) * 1000)
    log_agent_execution(
        workflow_run_id=state["workflow_run_id"],
        agent_name="image_analysis_agent",
        action="extract_visual_features",
        input_summary={"item_id": source_item["id"], "has_image": bool(source_image)},
        output_summary={
            "visual_tags": analysis["visual_tags"][:8],
            "dominant_colors": analysis["dominant_colors"],
            "detected_brand": analysis["detected_brand"],
        },
        duration_ms=duration_ms,
    )
    return {**state, "image_analysis": analysis}
