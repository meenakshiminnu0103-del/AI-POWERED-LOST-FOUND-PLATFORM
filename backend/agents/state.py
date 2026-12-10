"""Shared state and structured logging for the LangGraph multi-agent workflow."""
import json
import time
from typing import Any, Optional, TypedDict

from backend.config import settings
from backend.models.database import db_session, new_uuid, now_iso


class MatchingWorkflowState(TypedDict, total=False):
    workflow_run_id: str
    trigger_type: str  # 'lost' or 'found'
    source_item: dict[str, Any]
    source_image: Optional[dict[str, Any]]
    candidates: list[dict[str, Any]]
    image_analysis: dict[str, Any]
    description_analysis: dict[str, Any]
    location_time_scores: dict[str, dict[str, Any]]
    ranked_matches: list[dict[str, Any]]
    persisted_matches: list[dict[str, Any]]
    verification_prepared_ids: list[str]
    notifications_sent: int
    execution_mode: str
    errors: list[str]


def log_agent_execution(
    workflow_run_id: str,
    agent_name: str,
    action: str,
    input_summary: dict[str, Any],
    output_summary: dict[str, Any],
    duration_ms: int,
    status: str = "success",
) -> None:
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO agent_logs (
              id, workflow_run_id, agent_name, action, input_summary,
              output_summary, execution_mode, duration_ms, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_uuid(),
                workflow_run_id,
                agent_name,
                action,
                json.dumps(input_summary),
                json.dumps(output_summary),
                settings.execution_mode,
                duration_ms,
                status,
                now_iso(),
                now_iso(),
            ),
        )


def timed_step():
    return time.perf_counter()
