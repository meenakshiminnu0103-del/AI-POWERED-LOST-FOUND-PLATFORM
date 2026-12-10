"""College campus demo data seeder for Northbridge University."""
import json
from datetime import datetime, timezone

from backend.agents.notification_agent import create_notification
from backend.agents.ownership_agent import ensure_verification_questions
from backend.models.database import db_session, new_uuid, now_iso
from backend.services.auth_service import hash_password
from backend.services.storage_service import ensure_demo_images
from backend.workflows.coordinator import run_matching_coordinator


def seed_demo_data_if_empty(force_reset: bool = False) -> dict[str, int]:
    """Seed realistic campus demo users, lost/found items, AI matches, and recovery example."""
    demo_urls = ensure_demo_images()

    with db_session() as conn:
        existing_users = conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
        if existing_users > 0 and not force_reset:
            return {"seeded": 0}

        if force_reset:
            for tbl in [
                "admin_reviews", "agent_logs", "notifications", "recovery_appointments",
                "recovery_requests", "verification_responses", "verification_questions",
                "ai_matches", "text_embeddings", "image_embeddings", "item_images",
                "found_items", "lost_items", "profiles", "institutions",
            ]:
                conn.execute(f"DELETE FROM {tbl}")

        now = now_iso()
        inst_id = "11111111-1111-1111-1111-111111111111"
        conn.execute(
            """
            INSERT INTO institutions (id, name, code, type, address, city, contact_email, collection_desk_location, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (
                inst_id,
                "Northbridge University Campus",
                "NBU-MAIN",
                "university",
                "450 University Ave",
                "Bengaluru",
                "lostandfound@northbridge.edu",
                "Student Union Building, Ground Floor Security Desk",
                now,
                now,
            ),
        )

        # Demo accounts (Password for all demo accounts: Demo@1234)
        demo_pw = hash_password("Demo@1234")
        users = [
            ("u-student-01", "Aarav Sharma", "student@northbridge.edu", "+91-98001-11223", "user", "Computer Science", "****8421"),
            ("u-finder-01", "Maya Patel", "finder@northbridge.edu", "+91-98002-44556", "user", "Electrical Engineering", "****3190"),
            ("u-staff-01", "Priya Nair", "staff@northbridge.edu", "+91-98003-77889", "staff", "Campus Security Desk", "STF-**14"),
            ("u-admin-01", "Dr. Vikram Rao", "admin@northbridge.edu", "+91-98004-99001", "admin", "Student Affairs Admin", "ADM-**01"),
        ]
        for uid, name, email, phone, role, dept, masked_id in users:
            conn.execute(
                """
                INSERT INTO profiles (
                  id, full_name, email, password_hash, phone, role, institution_id,
                  department, student_or_staff_id_masked, is_suspended, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (uid, name, email, demo_pw, phone, role, inst_id, dept, masked_id, now, now),
            )

        # 6 Demo LOST Items
        lost_items = [
            (
                "lost-01", "FND-L-2026-101", "u-student-01", "Black backpack", "Bags",
                "Matte black nylon backpack with padded laptop compartment and a small blue keychain attached to the side zipper.",
                "2026-12-10", "10:30 AM", "College library", "Northbridge University Campus",
                "Black", "Wildcraft", "Small blue keychain attached on right zipper",
                "Inside front pocket has a silver pen and a torn bus pass ending 44",
                "demo/lost-backpack.svg", "open",
            ),
            (
                "lost-02", "FND-L-2026-102", "u-student-01", "Student ID card", "Identification cards",
                "University student identification card on a purple neck lanyard, dropped near Science Block stairs.",
                "2026-12-09", "02:15 PM", "Science Block", "Northbridge University Campus",
                "White, Purple", "Northbridge Univ", "Purple woven lanyard with metal clasp",
                "Card holder last 4 digits 8421, Department Computer Science",
                "demo/lost-id-card.svg", "open",
            ),
            (
                "lost-03", "FND-L-2026-103", "u-student-01", "Blue water bottle", "Personal accessories",
                "Insulated cobalt blue stainless steel water bottle left by the indoor court bleachers.",
                "2026-12-09", "05:45 PM", "Sports Complex", "Northbridge University Campus",
                "Blue", "HydroFlask", "White geometric mountain sticker near the base",
                "Initials AS written with silver marker on the bottom",
                "demo/lost-bottle.svg", "open",
            ),
            (
                "lost-04", "FND-L-2026-104", "u-student-01", "Wireless earbuds", "Electronic devices",
                "White wireless earbuds inside a charging case covered by a purple silicone protective sleeve.",
                "2026-12-08", "01:10 PM", "Main Cafeteria", "Northbridge University Campus",
                "White, Purple", "SoundCore", "Purple silicone sleeve with tiny scratch on lid",
                "Bluetooth pairing name Aarav-Buds, right earbud tip is medium black",
                "demo/lost-earbuds.svg", "open",
            ),
            (
                "lost-05", "FND-L-2026-105", "u-student-01", "Mathematics notebook", "Books",
                "Indigo spiral-bound grid notebook containing handwritten Calculus III lecture notes and formula sheets.",
                "2026-12-07", "11:45 AM", "Lecture Hall B-204", "Northbridge University Campus",
                "Indigo", "Classmate", "Spiral binding with MATH 301 label on cover",
                "Page 1 has red ink index tab and Dr. Mehta office hours note",
                "demo/lost-notebook.svg", "recovered",
            ),
            (
                "lost-06", "FND-L-2026-106", "u-student-01", "Mobile phone", "Mobile phones",
                "Midnight navy 6.1-inch smartphone in a clear bumper case, screen locked with mountain wallpaper.",
                "2026-12-10", "09:15 AM", "Campus Shuttle Stop", "Northbridge University Campus",
                "Navy", "Pixel", "Clear bumper case with a tiny star sticker inside back cover",
                "Lock screen displays mountain sunrise and emergency contact Maya",
                "demo/lost-phone.svg", "open",
            ),
        ]

        for (
            lid, code, uid, name, cat, desc, ldate, ltime, lloc, inst_name,
            col, brand, feat, priv, img_key, status_val
        ) in lost_items:
            conn.execute(
                """
                INSERT INTO lost_items (
                  id, report_code, user_id, institution_id, item_name, category, description,
                  lost_date, approximate_time, lost_location, institution_or_event,
                  colour, brand, distinguishing_features, private_identifying_details,
                  contact_preference, status, is_demo, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'in_app', ?, 1, ?, ?)
                """,
                (lid, code, uid, inst_id, name, cat, desc, ldate, ltime, lloc, inst_name, col, brand, feat, priv, status_val, now, now),
            )
            conn.execute(
                """
                INSERT INTO item_images (
                  id, item_type, lost_item_id, storage_path, public_url, mime_type,
                  file_size_bytes, is_sensitive, created_at, updated_at
                ) VALUES (?, 'lost', ?, ?, ?, 'image/svg+xml', 2048, ?, ?, ?)
                """,
                (new_uuid(), lid, f"uploads/{img_key}", f"/uploads/{img_key}", 1 if cat == "Identification cards" else 0, now, now),
            )

        # 6 Demo FOUND Items
        found_items = [
            (
                "found-01", "FND-F-2026-201", "u-finder-01", "Black school bag", "Bags",
                "Black backpack / school bag found resting near the front study tables. Has a blue keychain attached.",
                "2026-12-10", "11:20 AM", "Near college library", "Northbridge University Campus",
                "Black", "Wildcraft", "Blue keychain attached to side zip",
                "Silver pen and bus pass ending 44 found in outer pocket",
                "submitted_to_desk", "Student Union Ground Floor Security Desk",
                "demo/found-bag.svg", "available",
            ),
            (
                "found-02", "FND-F-2026-202", "u-finder-01", "College ID card", "Identification cards",
                "Found a university student ID card attached to a purple lanyard by the Science Block ground stairwell.",
                "2026-12-09", "03:00 PM", "Science Block Stairwell", "Northbridge University Campus",
                "White, Purple", "Northbridge Univ", "Purple lanyard attached",
                "Ending digits 8421, Computer Science department",
                "in_security_custody", "Campus Security Office Room 102",
                "demo/found-id-card.svg", "available",
            ),
            (
                "found-03", "FND-F-2026-203", "u-finder-01", "Blue bottle", "Personal accessories",
                "Found a blue insulated metal water bottle left under row C of the basketball court bleachers.",
                "2026-12-09", "06:30 PM", "Sports Complex Bleachers", "Northbridge University Campus",
                "Blue", "HydroFlask", "White mountain sticker on the lower side",
                "Silver marker initials AS on the base",
                "held_by_finder", "Sports Complex Reception Desk",
                "demo/found-bottle.svg", "available",
            ),
            (
                "found-04", "FND-F-2026-204", "u-finder-01", "Earbuds case", "Electronic devices",
                "Wireless earbuds inside a white charging case wrapped in a purple silicone cover, left on table 7.",
                "2026-12-08", "02:00 PM", "Main Cafeteria Table 7", "Northbridge University Campus",
                "White, Purple", "SoundCore", "Purple protective sleeve, green LED blinks",
                "Right earbud has black tip; case lid has minor scuff",
                "submitted_to_desk", "Student Union Ground Floor Security Desk",
                "demo/found-earbuds.svg", "available",
            ),
            (
                "found-05", "FND-F-2026-205", "u-staff-01", "Notebook", "Books",
                "Indigo spiral notebook with Calculus III notes handed in after morning lecture.",
                "2026-12-07", "12:30 PM", "Lecture Hall B-204", "Northbridge University Campus",
                "Indigo", "Classmate", "MATH 301 cover label and spiral binding",
                "Red ink tab on page 1 noting Dr. Mehta office hours",
                "returned", "Student Union Ground Floor Security Desk",
                "demo/found-notebook.svg", "recovered",
            ),
            (
                "found-06", "FND-F-2026-206", "u-staff-01", "Electronic device", "Electronic devices",
                "Dark navy smartphone in a clear protective case turned in by campus shuttle driver.",
                "2026-12-10", "10:05 AM", "Campus Shuttle Stop Gate 2", "Northbridge University Campus",
                "Navy", "Pixel", "Clear case with small star sticker visible inside back",
                "Mountain sunrise lock screen wallpaper",
                "in_security_custody", "Campus Security Office Room 102",
                "demo/found-phone.svg", "available",
            ),
        ]

        for (
            fid, code, uid, name, cat, desc, fdate, ftime, floc, inst_name,
            col, brand, feat, priv, cur_stat, hloc, img_key, status_val
        ) in found_items:
            conn.execute(
                """
                INSERT INTO found_items (
                  id, report_code, user_id, institution_id, item_name, category, description,
                  found_date, approximate_time, found_location, institution_or_event,
                  colour, brand, distinguishing_features, private_identifying_details,
                  current_item_status, handover_location, status, is_demo, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (fid, code, uid, inst_id, name, cat, desc, fdate, ftime, floc, inst_name, col, brand, feat, priv, cur_stat, hloc, status_val, now, now),
            )
            conn.execute(
                """
                INSERT INTO item_images (
                  id, item_type, found_item_id, storage_path, public_url, mime_type,
                  file_size_bytes, is_sensitive, created_at, updated_at
                ) VALUES (?, 'found', ?, ?, ?, 'image/svg+xml', 2048, ?, ?, ?)
                """,
                (new_uuid(), fid, f"uploads/{img_key}", f"/uploads/{img_key}", 1 if cat == "Identification cards" else 0, now, now),
            )

        # Completed Recovered Demo Case (lost-05 <-> found-05) so Dashboard & Analytics show a full cycle
        rec_match_id = "match-demo-recovered-05"
        conn.execute(
            """
            INSERT INTO ai_matches (
              id, lost_item_id, found_item_id, overall_score, confidence_band,
              image_similarity_score, description_similarity_score,
              category_compatibility_score, location_proximity_score, time_compatibility_score,
              matching_characteristics, reasoning_summary, weights_used, execution_mode,
              status, is_demo, created_at, updated_at
            ) VALUES (?, 'lost-05', 'found-05', 94.5, 'very_strong', 92.0, 95.0, 100.0, 98.0, 98.0,
              ?, '[Demo Mode AI] Verified match between Mathematics notebook and Lecture Hall B-204 Notebook.', ?, 'demo_simulated',
              'verified', 1, ?, ?)
            """,
            (
                rec_match_id,
                json.dumps(["notebook", "indigo", "spiral", "calculus", "Lecture Hall B-204"]),
                json.dumps({"image": 0.25, "description": 0.35, "category": 0.15, "location": 0.15, "time": 0.1}),
                now,
                now,
            ),
        )
        rec_req_id = "rec-demo-05"
        conn.execute(
            """
            INSERT INTO recovery_requests (
              id, match_id, claimant_user_id, lost_item_id, found_item_id,
              status, verification_attempts, notes, reviewed_by, recovered_at, created_at, updated_at
            ) VALUES (?, ?, 'u-student-01', 'lost-05', 'found-05', 'Recovered', 1,
              'Ownership verified via page 1 red ink tab note; handed over at Student Union Desk.',
              'u-staff-01', ?, ?, ?)
            """,
            (rec_req_id, rec_match_id, now, now, now),
        )
        conn.execute(
            """
            INSERT INTO recovery_appointments (
              id, recovery_request_id, scheduled_date, scheduled_time_slot, collection_location,
              coordinator_id, handover_code, status, handover_confirmed_by, handover_confirmed_at, created_at, updated_at
            ) VALUES (?, ?, '2026-12-08', '03:00 PM - 03:30 PM', 'Student Union Ground Floor Security Desk',
              'u-staff-01', 'NBU-4920', 'completed', 'u-staff-01', ?, ?, ?)
            """,
            (new_uuid(), rec_req_id, now, now, now),
        )

    # Trigger the real 6-agent LangGraph coordinator for active demo lost items
    for lid in ["lost-01", "lost-02", "lost-03", "lost-04", "lost-06"]:
        run_matching_coordinator("lost", lid)

    # Ensure verification questions exist for the recovered example too
    ensure_verification_questions("match-demo-recovered-05")
    create_notification(
        user_id="u-student-01",
        notif_type="item_recovered",
        title="Item Recovered: Mathematics notebook",
        message="Handover confirmed at Student Union Security Desk (Code NBU-4920). Record archived.",
        related_entity_type="recovery_request",
        related_entity_id="rec-demo-05",
    )
    create_notification(
        user_id="u-admin-01",
        notif_type="new_admin_message",
        title="Campus Demo Environment Ready",
        message="Northbridge University sample lost & found items and AI matches are active for review.",
        related_entity_type="system",
        related_entity_id=None,
    )

    return {"seeded": 1, "lost_items": 6, "found_items": 6}
