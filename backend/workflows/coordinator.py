"""Central AI Coordinator built with LangGraph StateGraph.
Connects all six specialised AI agents in a structured multi-agent pipeline:
  1. Image Analysis Agent
  2. Description Analysis Agent
  3. Location & Time Matching Agent
  4. Item Matching Agent
  5. Ownership Verification Agent
  6. Notification & Recovery Agent
"""
from typing import Any

from langgraph.graph import END, START, StateGraph

from backend.agents.description_agent import run_description_analysis_node
from backend.agents.image_agent import run_image_analysis_node
from backend.agents.location_time_agent import run_location_time_node
from backend.agents.matching_agent import run_item_matching_node
from backend.agents.notification_agent import run_notification_dispatch_node
from backend.agents.ownership_agent import run_ownership_prep_node
from backend.agents.state import MatchingWorkflowState, log_agent_execution, timed_step
from backend.config import settings
from backend.models.database import db_session, new_uuid


def _build_coordinator_graph():
    graph = StateGraph(MatchingWorkflowState)
    graph.add_node("image_analysis", run_image_analysis_node)
    graph.add_node("description_analysis", run_description_analysis_node)
    graph.add_node("location_time_analysis", run_location_time_node)
    graph.add_node("item_matching", run_item_matching_node)
    graph.add_node("ownership_prep", run_ownership_prep_node)
    graph.add_node("notification_dispatch", run_notification_dispatch_node)

    graph.add_edge(START, "image_analysis")
    graph.add_edge("image_analysis", "description_analysis")
    graph.add_edge("description_analysis", "location_time_analysis")
    graph.add_edge("location_time_analysis", "item_matching")
    graph.add_edge("item_matching", "ownership_prep")
    graph.add_edge("ownership_prep", "notification_dispatch")
    graph.add_edge("notification_dispatch", END)
    return graph.compile()


COORDINATOR_APP = _build_coordinator_graph()


def run_matching_coordinator(trigger_type: str, item_id: str) -> dict[str, Any]:
    """Trigger the 6-agent LangGraph coordinator for a newly submitted lost or found item."""
    t0 = timed_step()
    workflow_run_id = new_uuid()
    is_lost = trigger_type == "lost"

    with db_session() as conn:
        src_table = "lost_items" if is_lost else "found_items"
        opp_table = "found_items" if is_lost else "lost_items"
        img_col = "lost_item_id" if is_lost else "found_item_id"

        src_row = conn.execute(f"SELECT * FROM {src_table} WHERE id = ?", (item_id,)).fetchone()
        if not src_row:
            raise ValueError(f"{src_table} record {item_id} not found")
        source_item = dict(src_row)

        img_row = conn.execute(
            f"SELECT * FROM item_images WHERE item_type = ? AND {img_col} = ? LIMIT 1",
            (trigger_type, item_id),
        ).fetchone()
        source_image = dict(img_row) if img_row else None

        cand_rows = conn.execute(
            f"SELECT * FROM {opp_table} WHERE status NOT IN ('removed', 'recovered', 'closed')"
        ).fetchall()
        candidates = [dict(r) for r in cand_rows]

    log_agent_execution(
        workflow_run_id=workflow_run_id,
        agent_name="coordinator",
        action="orchestrate_matching_pipeline",
        input_summary={"trigger_type": trigger_type, "item_id": item_id, "candidate_pool": len(candidates)},
        output_summary={"execution_mode": settings.execution_mode},
        duration_ms=0,
        status="started",
    )

    initial_state: MatchingWorkflowState = {
        "workflow_run_id": workflow_run_id,
        "trigger_type": trigger_type,
        "source_item": source_item,
        "source_image": source_image,
        "candidates": candidates,
        "execution_mode": settings.execution_mode,
        "errors": [],
    }

    final_state = COORDINATOR_APP.invoke(initial_state)
    total_ms = int((timed_step() - t0) * 1000)

    log_agent_execution(
        workflow_run_id=workflow_run_id,
        agent_name="coordinator",
        action="pipeline_completed",
        input_summary={"trigger_type": trigger_type, "item_id": item_id},
        output_summary={
            "matches_found": len(final_state.get("persisted_matches", [])),
            "verifications_prepared": len(final_state.get("verification_prepared_ids", [])),
            "notifications_sent": final_state.get("notifications_sent", 0),
        },
        duration_ms=total_ms,
        status="success",
    )

    return {
        "workflow_run_id": workflow_run_id,
        "execution_mode": settings.execution_mode,
        "matches": final_state.get("ranked_matches", []),
        "verification_prepared_ids": final_state.get("verification_prepared_ids", []),
        "notifications_sent": final_state.get("notifications_sent", 0),
        "duration_ms": total_ms,
    }
