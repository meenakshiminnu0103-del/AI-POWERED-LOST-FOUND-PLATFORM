"""Agent 5: Ownership Verification Agent.
Generates private verification questions from protected item details, evaluates claimant responses,
flags inconsistencies, enforces attempt limits, and mandates admin confirmation for sensitive/uncertain claims.
"""
import json
import re
from typing import Any

from backend.agents.state import MatchingWorkflowState, log_agent_execution, timed_step
from backend.config import settings
from backend.models.database import db_session, new_uuid, now_iso

HIGH_VALUE_CATEGORIES = {"Mobile phones", "Laptops", "Watches", "Jewellery", "Wallets", "Identification cards"}


def _build_questions_for_pair(lost_item: dict[str, Any], found_item: dict[str, Any]) -> list[dict[str, str]]:
    """Construct 3 private questions using hidden details (never exposed publicly)."""
    private_source = (
        found_item.get("private_identifying_details")
        or lost_item.get("private_identifying_details")
        or found_item.get("distinguishing_features")
        or lost_item.get("distinguishing_features")
        or "standard campus item"
    )
    colour_expected = found_item.get("colour") or lost_item.get("colour") or "dark"
    brand_or_content = (
        found_item.get("brand")
        or lost_item.get("brand")
        or found_item.get("distinguishing_features")
        or "no visible brand"
    )
    loc_context = found_item.get("found_location") or lost_item.get("lost_location") or "campus"

    # Optional OpenAI question phrasing
    if settings.is_openai_configured:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            resp = client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Generate 3 concise ownership verification questions for a lost & found claimant. "
                            "Do NOT reveal the answer inside the question. Return JSON: "
                            "{questions: [{question_text, question_type, expected_answer_private}]}."
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "category": found_item.get("category"),
                                "colour": colour_expected,
                                "brand_or_feature": brand_or_content,
                                "private_detail": private_source,
                                "location": loc_context,
                            }
                        ),
                    },
                ],
                max_tokens=320,
            )
            parsed = json.loads(resp.choices[0].message.content or "{}")
            qs = parsed.get("questions", [])
            if len(qs) >= 2:
                return qs[:3]
        except Exception:
            pass

    return [
        {
            "question_text": "What specific hidden mark, sticker, serial ending, or interior detail is on this item that was NOT shown in the public listing?",
            "question_type": "hidden_feature",
            "expected_answer_private": str(private_source),
        },
        {
            "question_text": "What is the exact primary colour (and any secondary accent colour) of the item?",
            "question_type": "color_detail",
            "expected_answer_private": str(colour_expected),
        },
        {
            "question_text": f"What brand, accessory, or specific personal detail helps confirm this {found_item.get('category', 'item')} belongs to you?",
            "question_type": "characteristic",
            "expected_answer_private": str(brand_or_content),
        },
    ]


def ensure_verification_questions(match_id: str) -> list[dict[str, Any]]:
    with db_session() as conn:
        existing = conn.execute(
            "SELECT id, match_id, question_order, question_text, question_type FROM verification_questions WHERE match_id = ? ORDER BY question_order ASC",
            (match_id,),
        ).fetchall()
        if existing:
            return [dict(r) for r in existing]

        match_row = conn.execute("SELECT * FROM ai_matches WHERE id = ?", (match_id,)).fetchone()
        if not match_row:
            return []
        lost_item = dict(conn.execute("SELECT * FROM lost_items WHERE id = ?", (match_row["lost_item_id"],)).fetchone())
        found_item = dict(conn.execute("SELECT * FROM found_items WHERE id = ?", (match_row["found_item_id"],)).fetchone())

        generated = _build_questions_for_pair(lost_item, found_item)
        now = now_iso()
        public_qs: list[dict[str, Any]] = []
        for idx, q in enumerate(generated, start=1):
            qid = new_uuid()
            conn.execute(
                """
                INSERT INTO verification_questions (
                  id, match_id, question_order, question_text, question_type, expected_answer_private, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    qid,
                    match_id,
                    idx,
                    q["question_text"],
                    q.get("question_type", "characteristic"),
                    q["expected_answer_private"],
                    now,
                    now,
                ),
            )
            public_qs.append(
                {
                    "id": qid,
                    "match_id": match_id,
                    "question_order": idx,
                    "question_text": q["question_text"],
                    "question_type": q.get("question_type", "characteristic"),
                }
            )
        return public_qs


def evaluate_verification_submission(
    match_id: str, claimant_user_id: str, submitted_answers: list[dict[str, str]]
) -> dict[str, Any]:
    t0 = timed_step()
    workflow_run_id = new_uuid()

    with db_session() as conn:
        match_row = conn.execute("SELECT * FROM ai_matches WHERE id = ?", (match_id,)).fetchone()
        if not match_row:
            raise ValueError("Match not found")
        found_item = dict(conn.execute("SELECT * FROM found_items WHERE id = ?", (match_row["found_item_id"],)).fetchone())
        lost_item = dict(conn.execute("SELECT * FROM lost_items WHERE id = ?", (match_row["lost_item_id"],)).fetchone())

        prior = conn.execute(
            "SELECT COUNT(*) FROM verification_responses WHERE match_id = ? AND claimant_user_id = ?",
            (match_id, claimant_user_id),
        ).fetchone()[0]
        attempt_number = prior + 1
        if attempt_number > 3:
            raise PermissionError("Maximum verification attempts (3) reached. Case escalated to administrator review.")

        questions = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM verification_questions WHERE match_id = ? ORDER BY question_order ASC",
                (match_id,),
            ).fetchall()
        ]
        if not questions:
            questions_pub = ensure_verification_questions(match_id)
            questions = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM verification_questions WHERE match_id = ? ORDER BY question_order ASC",
                    (match_id,),
                ).fetchall()
            ]

        ans_map = {a["question_id"]: a["answer_text"] for a in submitted_answers}
        per_q_scores: list[float] = []
        flags: list[str] = []

        for q in questions:
            user_ans = (ans_map.get(q["id"]) or "").lower().strip()
            expected = q["expected_answer_private"].lower().strip()
            expected_tokens = [t for t in re.findall(r"[a-z0-9]+", expected) if len(t) > 2]
            user_tokens = set(re.findall(r"[a-z0-9]+", user_ans))

            if not user_ans or len(user_ans) < 2:
                per_q_scores.append(0.0)
                flags.append(f"Q{q['question_order']}: Empty or insufficient response")
                continue

            if expected in user_ans or user_ans in expected:
                per_q_scores.append(100.0)
                continue

            if expected_tokens:
                hits = sum(1 for tok in expected_tokens if tok in user_tokens or tok in user_ans)
                ratio = hits / len(expected_tokens)
                q_score = min(100.0, round(ratio * 115.0, 1))
            else:
                q_score = 65.0

            per_q_scores.append(q_score)
            if q_score < 45.0:
                flags.append(f"Q{q['question_order']}: Answer inconsistent with private item record")

        avg_score = round(sum(per_q_scores) / max(1, len(per_q_scores)), 2)
        is_high_value = found_item.get("category") in HIGH_VALUE_CATEGORIES
        requires_admin = True  # Never auto-release purely on AI score
        if avg_score >= 65.0 and not flags:
            resp_status = "ai_passed_awaiting_admin"
            notes = (
                f"AI Verification Agent score: {avg_score}%. Claimant answers align with protected details. "
                + ("High-value category requires mandatory staff/admin sign-off." if is_high_value else "Awaiting final staff confirmation.")
            )
            recovery_status = "Under Review"
        else:
            resp_status = "flagged"
            notes = (
                f"AI Verification Agent score: {avg_score}%. Inconsistencies detected; flagged for manual administrator review."
            )
            recovery_status = "Under Review"

        now = now_iso()
        resp_id = new_uuid()
        conn.execute(
            """
            INSERT INTO verification_responses (
              id, match_id, claimant_user_id, attempt_number, answers_json,
              ai_evaluation_score, ai_evaluation_notes, consistency_flags,
              requires_admin_review, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                resp_id,
                match_id,
                claimant_user_id,
                attempt_number,
                json.dumps(submitted_answers),
                avg_score,
                notes,
                json.dumps(flags),
                1 if requires_admin else 0,
                resp_status,
                now,
                now,
            ),
        )

        # Upsert recovery_request
        rec = conn.execute(
            "SELECT id FROM recovery_requests WHERE match_id = ? AND claimant_user_id = ?",
            (match_id, claimant_user_id),
        ).fetchone()
        if rec:
            recovery_id = rec["id"]
            conn.execute(
                "UPDATE recovery_requests SET status = ?, verification_attempts = ?, notes = ?, updated_at = ? WHERE id = ?",
                (recovery_status, attempt_number, notes, now, recovery_id),
            )
        else:
            recovery_id = new_uuid()
            conn.execute(
                """
                INSERT INTO recovery_requests (
                  id, match_id, claimant_user_id, lost_item_id, found_item_id,
                  status, verification_attempts, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recovery_id,
                    match_id,
                    claimant_user_id,
                    lost_item["id"],
                    found_item["id"],
                    recovery_status,
                    attempt_number,
                    notes,
                    now,
                    now,
                ),
            )

        conn.execute(
            "UPDATE ai_matches SET status = 'verification_requested', updated_at = ? WHERE id = ?",
            (now, match_id),
        )

    duration_ms = int((timed_step() - t0) * 1000)
    log_agent_execution(
        workflow_run_id=workflow_run_id,
        agent_name="ownership_verification_agent",
        action="evaluate_claimant_responses",
        input_summary={"match_id": match_id, "attempt": attempt_number},
        output_summary={"score": avg_score, "status": resp_status, "flags": flags},
        duration_ms=duration_ms,
        status="warning" if flags else "success",
    )

    return {
        "response_id": resp_id,
        "recovery_request_id": recovery_id,
        "attempt_number": attempt_number,
        "attempts_remaining": 3 - attempt_number,
        "ai_evaluation_score": avg_score,
        "ai_evaluation_notes": notes,
        "consistency_flags": flags,
        "requires_admin_review": requires_admin,
        "status": resp_status,
    }


def run_ownership_prep_node(state: MatchingWorkflowState) -> MatchingWorkflowState:
    t0 = timed_step()
    prepared: list[str] = []
    for m in state.get("persisted_matches", [])[:5]:
        if m["overall_score"] >= 50.0:
            ensure_verification_questions(m["id"])
            prepared.append(m["id"])

    duration_ms = int((timed_step() - t0) * 1000)
    log_agent_execution(
        workflow_run_id=state["workflow_run_id"],
        agent_name="ownership_verification_agent",
        action="prepare_private_verification_questions",
        input_summary={"matches_considered": len(state.get("persisted_matches", []))},
        output_summary={"questions_prepared_for_matches": len(prepared)},
        duration_ms=duration_ms,
    )
    return {**state, "verification_prepared_ids": prepared}
