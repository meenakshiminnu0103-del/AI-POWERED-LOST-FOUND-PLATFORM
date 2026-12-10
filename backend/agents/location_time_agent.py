"""Agent 3: Location and Time Matching Agent.
Evaluates campus/venue location proximity and temporal compatibility between lost & found reports.
"""
from datetime import datetime
from typing import Any

from backend.agents.state import MatchingWorkflowState, log_agent_execution, timed_step

# Campus zone graph for proximity inference
CAMPUS_ZONES: dict[str, str] = {
    "library": "academic_core",
    "college library": "academic_core",
    "central library": "academic_core",
    "lecture hall": "academic_core",
    "b-204": "academic_core",
    "science block": "science_wing",
    "chemistry lab": "science_wing",
    "cafeteria": "student_hub",
    "food court": "student_hub",
    "student union": "student_hub",
    "sports complex": "athletics_zone",
    "gym": "athletics_zone",
    "bleachers": "athletics_zone",
    "shuttle stop": "transit_gate",
    "main gate": "transit_gate",
    "parking": "transit_gate",
}


def _zone_for_location(loc: str) -> str:
    low = loc.lower()
    for key, zone in CAMPUS_ZONES.items():
        if key in low:
            return zone
    return "general"


def evaluate_location_proximity(loc_a: str, loc_b: str, inst_a: str, inst_b: str) -> float:
    a = loc_a.lower().strip()
    b = loc_b.lower().strip()
    if not a or not b:
        return 45.0
    if a == b:
        return 98.0
    if a in b or b in a:
        return 93.0

    words_a = set(w for w in a.replace(",", " ").split() if len(w) > 2)
    words_b = set(w for w in b.replace(",", " ").split() if len(w) > 2)
    overlap = words_a & words_b
    if overlap:
        return min(92.0, 74.0 + len(overlap) * 9.0)

    zone_a = _zone_for_location(a)
    zone_b = _zone_for_location(b)
    if zone_a != "general" and zone_a == zone_b:
        return 78.0

    if inst_a.lower().strip() == inst_b.lower().strip():
        return 58.0
    return 28.0


def evaluate_time_compatibility(lost_date: str, found_date: str) -> float:
    try:
        d_lost = datetime.strptime(lost_date[:10], "%Y-%m-%d").date()
        d_found = datetime.strptime(found_date[:10], "%Y-%m-%d").date()
        delta = (d_found - d_lost).days
        # Found slightly before lost report date (e.g. approximate date error) gets partial score
        if delta < -2:
            return 22.0
        if delta < 0:
            return 65.0
        if delta == 0:
            return 98.0
        if delta == 1:
            return 88.0
        if delta <= 3:
            return 76.0
        if delta <= 7:
            return 62.0
        if delta <= 14:
            return 45.0
        return 25.0
    except Exception:
        return 60.0


def run_location_time_node(state: MatchingWorkflowState) -> MatchingWorkflowState:
    t0 = timed_step()
    source = state["source_item"]
    is_lost = state["trigger_type"] == "lost"

    src_loc = source["lost_location"] if is_lost else source["found_location"]
    src_date = source["lost_date"] if is_lost else source["found_date"]
    src_inst = source.get("institution_or_event", "")

    scores: dict[str, dict[str, Any]] = {}
    for cand in state.get("candidates", []):
        cand_loc = cand["found_location"] if is_lost else cand["lost_location"]
        cand_date = cand["found_date"] if is_lost else cand["lost_date"]
        cand_inst = cand.get("institution_or_event", "")

        lost_d = src_date if is_lost else cand_date
        found_d = cand_date if is_lost else src_date

        loc_score = evaluate_location_proximity(src_loc, cand_loc, src_inst, cand_inst)
        time_score = evaluate_time_compatibility(lost_d, found_d)
        scores[cand["id"]] = {
            "location_score": round(loc_score, 2),
            "time_score": round(time_score, 2),
            "location_note": f"{src_loc} ↔ {cand_loc}",
        }

    duration_ms = int((timed_step() - t0) * 1000)
    log_agent_execution(
        workflow_run_id=state["workflow_run_id"],
        agent_name="location_time_agent",
        action="evaluate_spatiotemporal_compatibility",
        input_summary={"source_location": src_loc, "source_date": src_date, "candidates": len(scores)},
        output_summary={"evaluated_pairs": len(scores)},
        duration_ms=duration_ms,
    )
    return {**state, "location_time_scores": scores}
