"""End-to-end backend tests covering auth, reporting, LangGraph 6-agent matching, privacy, verification, and recovery."""
import os
import tempfile
from pathlib import Path

# Point test DB to an isolated temp file before importing app
_tmp_dir = tempfile.mkdtemp()
os.environ["DATABASE_PATH"] = str(Path(_tmp_dir) / "test_findit.db")

from fastapi.testclient import TestClient  # noqa: E402
from backend.main import app  # noqa: E402


def test_full_campus_workflow():
    with TestClient(app) as client:
        # 1. Health & demo mode status
        health = client.get("/api/health").json()
        assert health["status"] == "healthy"
        assert health["execution_mode"] == "demo_simulated"

        # 2. Login as student & admin
        student_login = client.post("/api/auth/login", json={"email": "student@northbridge.edu", "password": "Demo@1234"})
        assert student_login.status_code == 200
        student_token = student_login.json()["access_token"]
        student_hdr = {"Authorization": f"Bearer {student_token}"}

        admin_login = client.post("/api/auth/login", json={"email": "admin@northbridge.edu", "password": "Demo@1234"})
        assert admin_login.status_code == 200
        admin_token = admin_login.json()["access_token"]
        admin_hdr = {"Authorization": f"Bearer {admin_token}"}

        # 3. Verify seeded demo matches (Black backpack <-> Black school bag)
        matches_resp = client.get("/api/matches", headers=student_hdr)
        assert matches_resp.status_code == 200
        matches = matches_resp.json()["matches"]
        assert len(matches) >= 5
        backpack_match = next(
            (m for m in matches if m["lost_item"]["item_name"] == "Black backpack" and m["found_item"]["item_name"] == "Black school bag"),
            None,
        )
        assert backpack_match is not None
        assert backpack_match["overall_score"] >= 70.0

        # 4. Privacy check: public browse must NOT expose private_identifying_details of another user's found item
        browse = client.get("/api/items/browse?report_type=found", headers=student_hdr).json()
        for item in browse["items"]:
            assert "private_identifying_details" not in item

        # 5. Verification questions must NOT expose expected_answer_private
        match_id = backpack_match["id"]
        q_resp = client.get(f"/api/verification/{match_id}/questions", headers=student_hdr)
        assert q_resp.status_code == 200
        questions = q_resp.json()["questions"]
        assert len(questions) == 3
        for q in questions:
            assert "expected_answer_private" not in q

        # 6. Submit verification answers -> flagged or passed, always requires admin review
        answers = [
            {"question_id": questions[0]["id"], "answer_text": "Silver pen and bus pass ending 44 in outer pocket"},
            {"question_id": questions[1]["id"], "answer_text": "Black"},
            {"question_id": questions[2]["id"], "answer_text": "Wildcraft with small blue keychain"},
        ]
        submit_resp = client.post(f"/api/verification/{match_id}/submit", json={"answers": answers}, headers=student_hdr)
        assert submit_resp.status_code == 200
        vr_data = submit_resp.json()
        assert vr_data["requires_admin_review"] is True
        assert vr_data["ai_evaluation_score"] >= 65.0

        # 7. Admin approves verification
        dec_resp = client.post(
            f"/api/admin/verifications/{vr_data['response_id']}/decision",
            json={"decision": "approved", "reason": "Claimant correctly identified silver pen and bus pass 44."},
            headers=admin_hdr,
        )
        assert dec_resp.status_code == 200
        assert dec_resp.json()["recovery_status"] == "Ownership Verified"

        # 8. Claimant schedules collection appointment
        rec_id = vr_data["recovery_request_id"]
        sched_resp = client.post(
            f"/api/recovery/{rec_id}/schedule",
            json={
                "scheduled_date": "2026-12-11",
                "scheduled_time_slot": "02:00 PM - 02:30 PM",
                "collection_location": "Student Union Ground Floor Security Desk",
            },
            headers=student_hdr,
        )
        assert sched_resp.status_code == 200
        assert sched_resp.json()["status"] == "Collection Scheduled"

        # 9. Admin confirms item handover -> Recovered
        handover = client.post(f"/api/recovery/{rec_id}/confirm-handover", headers=admin_hdr)
        assert handover.status_code == 200
        assert handover.json()["status"] == "Recovered"

        # 10. Report a brand new lost item & verify 6-agent coordinator runs & logs
        new_lost = client.post(
            "/api/items/lost",
            json={
                "item_name": "Navy Leather Wallet",
                "category": "Wallets",
                "description": "Slim navy leather bifold wallet lost near Main Cafeteria.",
                "lost_date": "2026-12-10",
                "approximate_time": "12:15 PM",
                "lost_location": "Main Cafeteria",
                "institution_or_event": "Northbridge University Campus",
                "colour": "Navy",
                "brand": "Fossil",
                "distinguishing_features": "Gold embossed initials",
                "private_identifying_details": "Contains green metro card and gym pass",
            },
            headers=student_hdr,
        )
        assert new_lost.status_code == 201
        assert "workflow_run_id" in new_lost.json()["ai_workflow"]

        logs_resp = client.get("/api/admin/agent-logs", headers=admin_hdr).json()
        assert len(logs_resp["logs"]) >= 7

        # 11. Analytics & CSV export
        analytics = client.get("/api/admin/analytics", headers=admin_hdr).json()
        assert analytics["summary"]["recovered_items"] >= 2
        csv_resp = client.get("/api/admin/analytics/export", headers=admin_hdr)
        assert csv_resp.status_code == 200
        assert "Category,Lost Reports,Found Reports,Total" in csv_resp.text
