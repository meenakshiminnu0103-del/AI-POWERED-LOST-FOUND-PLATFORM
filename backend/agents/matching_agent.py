"""Agent 4: Item Matching Agent.
Combines visual similarity, semantic description similarity, category compatibility,
location proximity, and temporal alignment with configurable weights.
Note: Confidence scores are prioritisation estimates and NEVER proof of ownership.
"""
import json
from typing import Any

from backend.agents.description_agent import compute_description_similarity
from backend.agents.image_agent import compute_image_similarity
from backend.agents.state import MatchingWorkflowState, log_agent_execution, timed_step
from backend.config import settings
from backend.models.database import db_session, new_uuid, now_iso

RELATED_CATEGORIES: dict[str, set[str]] = {
    "Mobile phones": {"Electronic devices"},
    "Electronic devices": {"Mobile phones", "Laptops", "Watches"},
    "Laptops": {"Electronic devices"},
    "Bags": {"Personal accessories"},
    "Personal accessories": {"Bags", "Wallets", "Watches", "Jewellery"},
    "Wallets": {"Personal accessories"},
    "Books": {"Other"},
}


def compute_category_compatibility(cat_a: str, cat_b: str) -> float:
    if cat_a == cat_b:
        return 100.0
    if cat_b in RELATED_CATEGORIES.get(cat_a, set()) or cat_a in RELATED_CATEGORIES.get(cat_b, set()):
        return 78.0
    return 22.0


def confidence_band_for_score(score: float) -> str:
    if score >= 90:
        return "very_strong"
    if score >= 75:
        return "strong"
    if score >= 50:
        return "possible"
    return "low_priority"


def run_item_matching_node(state: MatchingWorkflowState) -> MatchingWorkflowState:
    t0 = timed_step()
    source_item = state["source_item"]
    is_lost = state["trigger_type"] == "lost"
    cand_type = "found" if is_lost else "lost"
    weights = settings.MATCH_WEIGHTS

    ranked: list[dict[str, Any]] = []
    persisted: list[dict[str, Any]] = []

    # Fetch candidate images up-front so sub-agents never nest SQLite write transactions
    cand_images: dict[str, Any] = {}
    with db_session() as conn:
        img_col = "found_item_id" if cand_type == "found" else "lost_item_id"
        for cand in state.get("candidates", []):
            cand_img_row = conn.execute(
                f"SELECT * FROM item_images WHERE item_type = ? AND {img_col} = ? LIMIT 1",
                (cand_type, cand["id"]),
            ).fetchone()
            cand_images[cand["id"]] = dict(cand_img_row) if cand_img_row else None

    computed_rows: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for cand in state.get("candidates", []):
        cand_image = cand_images.get(cand["id"])
        img_score = compute_image_similarity(state["image_analysis"], cand, cand_image)
        desc_score, shared_concepts = compute_description_similarity(
            state["description_analysis"], cand, cand_type
        )
        cat_score = compute_category_compatibility(source_item["category"], cand["category"])
        lt = state["location_time_scores"].get(cand["id"], {"location_score": 50.0, "time_score": 60.0})
        loc_score = lt["location_score"]
        time_score = lt["time_score"]

        bonus = 0.0
        if source_item.get("colour") and cand.get("colour"):
            if source_item["colour"].lower().strip() in cand["colour"].lower() or cand["colour"].lower().strip() in source_item["colour"].lower():
                bonus += 4.5
        if source_item.get("brand") and cand.get("brand"):
            if source_item["brand"].lower().strip() == cand["brand"].lower().strip():
                bonus += 4.5

        overall = (
            img_score * weights["image"]
            + desc_score * weights["description"]
            + cat_score * weights["category"]
            + loc_score * weights["location"]
            + time_score * weights["time"]
            + bonus
        )
        overall = round(min(99.0, max(5.0, overall)), 2)
        if overall < 45.0:
            continue

        band = confidence_band_for_score(overall)
        characteristics = list(dict.fromkeys(shared_concepts))[:6]
        if source_item.get("colour") and cand.get("colour") and source_item["colour"].lower() in cand["colour"].lower():
            characteristics.append(f"Matching colour ({cand['colour']})")
        if cat_score >= 78:
            characteristics.append(f"Compatible category ({cand['category']})")

        mode_prefix = "[Demo Mode AI]" if settings.execution_mode == "demo_simulated" else "[OpenAI Multi-Agent]"
        reasoning = (
            f"{mode_prefix} Overall prioritisation score {overall}% ({band.replace('_', ' ')}). "
            f"Signals — Visual: {img_score}%, Description: {desc_score}%, Category: {cat_score}%, "
            f"Location: {loc_score}%, Time: {time_score}%. "
            f"Note: Score is a prioritisation estimate only and does not prove ownership."
        )

        lost_id = source_item["id"] if is_lost else cand["id"]
        found_id = cand["id"] if is_lost else source_item["id"]
        computed_rows.append(
            (
                cand,
                {
                    "lost_id": lost_id,
                    "found_id": found_id,
                    "overall": overall,
                    "band": band,
                    "img_score": img_score,
                    "desc_score": desc_score,
                    "cat_score": cat_score,
                    "loc_score": loc_score,
                    "time_score": time_score,
                    "characteristics": characteristics,
                    "reasoning": reasoning,
                },
            )
        )

    with db_session() as conn:
        for cand, row_data in computed_rows:
            lost_id = row_data["lost_id"]
            found_id = row_data["found_id"]
            overall = row_data["overall"]
            band = row_data["band"]
            img_score = row_data["img_score"]
            desc_score = row_data["desc_score"]
            cat_score = row_data["cat_score"]
            loc_score = row_data["loc_score"]
            time_score = row_data["time_score"]
            characteristics = row_data["characteristics"]
            reasoning = row_data["reasoning"]

            existing = conn.execute(
                "SELECT id, status FROM ai_matches WHERE lost_item_id = ? AND found_item_id = ?",
                (lost_id, found_id),
            ).fetchone()

            now = now_iso()
            if existing:
                match_id = existing["id"]
                conn.execute(
                    """
                    UPDATE ai_matches SET
                      overall_score = ?, confidence_band = ?, image_similarity_score = ?,
                      description_similarity_score = ?, category_compatibility_score = ?,
                      location_proximity_score = ?, time_compatibility_score = ?,
                      matching_characteristics = ?, reasoning_summary = ?, weights_used = ?,
                      execution_mode = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        overall, band, img_score, desc_score, cat_score, loc_score, time_score,
                        json.dumps(characteristics), reasoning, json.dumps(weights),
                        settings.execution_mode, now, match_id,
                    ),
                )
            else:
                match_id = new_uuid()
                conn.execute(
                    """
                    INSERT INTO ai_matches (
                      id, lost_item_id, found_item_id, overall_score, confidence_band,
                      image_similarity_score, description_similarity_score,
                      category_compatibility_score, location_proximity_score, time_compatibility_score,
                      matching_characteristics, reasoning_summary, weights_used, execution_mode,
                      status, is_demo, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'suggested', ?, ?, ?)
                    """,
                    (
                        match_id, lost_id, found_id, overall, band,
                        img_score, desc_score, cat_score, loc_score, time_score,
                        json.dumps(characteristics), reasoning, json.dumps(weights),
                        settings.execution_mode,
                        1 if (source_item.get("is_demo") or cand.get("is_demo")) else 0,
                        now, now,
                    ),
                )

            match_record = {
                "id": match_id,
                "lost_item_id": lost_id,
                "found_item_id": found_id,
                "overall_score": overall,
                "confidence_band": band,
                "image_similarity_score": img_score,
                "description_similarity_score": desc_score,
                "category_compatibility_score": cat_score,
                "location_proximity_score": loc_score,
                "time_compatibility_score": time_score,
                "matching_characteristics": characteristics,
                "reasoning_summary": reasoning,
                "candidate_id": cand["id"],
            }
            ranked.append(match_record)
            persisted.append(match_record)

    ranked.sort(key=lambda m: m["overall_score"], reverse=True)
    duration_ms = int((timed_step() - t0) * 1000)

    log_agent_execution(
        workflow_run_id=state["workflow_run_id"],
        agent_name="item_matching_agent",
        action="score_and_rank_matches",
        input_summary={"candidates_evaluated": len(state.get("candidates", [])), "weights": weights},
        output_summary={
            "matches_above_threshold": len(ranked),
            "top_score": ranked[0]["overall_score"] if ranked else 0,
        },
        duration_ms=duration_ms,
    )
    return {**state, "ranked_matches": ranked, "persisted_matches": persisted}
