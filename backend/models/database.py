"""SQLite persistence layer mirroring the 15-table Supabase PostgreSQL schema."""
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Generator

from backend.config import settings


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_uuid() -> str:
    return str(uuid.uuid4())


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(settings.DATABASE_PATH), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    return conn


@contextmanager
def db_session() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS institutions (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  code TEXT UNIQUE NOT NULL,
  type TEXT NOT NULL DEFAULT 'university',
  address TEXT,
  city TEXT,
  contact_email TEXT,
  collection_desk_location TEXT,
  is_active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profiles (
  id TEXT PRIMARY KEY,
  full_name TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  phone TEXT,
  role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin', 'staff')),
  institution_id TEXT REFERENCES institutions(id) ON DELETE SET NULL,
  department TEXT,
  student_or_staff_id_masked TEXT,
  avatar_url TEXT,
  notification_preferences TEXT NOT NULL DEFAULT '{"email": true, "in_app": true, "strong_match_only": false}',
  is_suspended INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lost_items (
  id TEXT PRIMARY KEY,
  report_code TEXT UNIQUE NOT NULL,
  user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  institution_id TEXT REFERENCES institutions(id) ON DELETE SET NULL,
  item_name TEXT NOT NULL,
  category TEXT NOT NULL,
  description TEXT NOT NULL,
  lost_date TEXT NOT NULL,
  approximate_time TEXT,
  lost_location TEXT NOT NULL,
  institution_or_event TEXT NOT NULL,
  colour TEXT,
  brand TEXT,
  distinguishing_features TEXT,
  private_identifying_details TEXT,
  additional_details TEXT,
  contact_preference TEXT NOT NULL DEFAULT 'in_app',
  status TEXT NOT NULL DEFAULT 'open',
  is_demo INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS found_items (
  id TEXT PRIMARY KEY,
  report_code TEXT UNIQUE NOT NULL,
  user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  institution_id TEXT REFERENCES institutions(id) ON DELETE SET NULL,
  item_name TEXT NOT NULL,
  category TEXT NOT NULL,
  description TEXT NOT NULL,
  found_date TEXT NOT NULL,
  approximate_time TEXT,
  found_location TEXT NOT NULL,
  institution_or_event TEXT NOT NULL,
  colour TEXT,
  brand TEXT,
  distinguishing_features TEXT,
  private_identifying_details TEXT,
  current_item_status TEXT NOT NULL DEFAULT 'held_by_finder',
  handover_location TEXT,
  status TEXT NOT NULL DEFAULT 'available',
  is_demo INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS item_images (
  id TEXT PRIMARY KEY,
  item_type TEXT NOT NULL CHECK (item_type IN ('lost', 'found')),
  lost_item_id TEXT REFERENCES lost_items(id) ON DELETE CASCADE,
  found_item_id TEXT REFERENCES found_items(id) ON DELETE CASCADE,
  storage_path TEXT NOT NULL,
  public_url TEXT,
  mime_type TEXT NOT NULL,
  file_size_bytes INTEGER NOT NULL,
  ai_visual_tags TEXT DEFAULT '[]',
  ai_dominant_colors TEXT DEFAULT '[]',
  ai_detected_brand TEXT,
  ai_summary TEXT,
  is_sensitive INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS image_embeddings (
  id TEXT PRIMARY KEY,
  image_id TEXT NOT NULL REFERENCES item_images(id) ON DELETE CASCADE,
  model_name TEXT NOT NULL,
  embedding_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS text_embeddings (
  id TEXT PRIMARY KEY,
  item_type TEXT NOT NULL CHECK (item_type IN ('lost', 'found')),
  lost_item_id TEXT REFERENCES lost_items(id) ON DELETE CASCADE,
  found_item_id TEXT REFERENCES found_items(id) ON DELETE CASCADE,
  model_name TEXT NOT NULL,
  source_text TEXT NOT NULL,
  keywords_json TEXT DEFAULT '[]',
  embedding_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_matches (
  id TEXT PRIMARY KEY,
  lost_item_id TEXT NOT NULL REFERENCES lost_items(id) ON DELETE CASCADE,
  found_item_id TEXT NOT NULL REFERENCES found_items(id) ON DELETE CASCADE,
  overall_score REAL NOT NULL,
  confidence_band TEXT NOT NULL,
  image_similarity_score REAL NOT NULL DEFAULT 0,
  description_similarity_score REAL NOT NULL DEFAULT 0,
  category_compatibility_score REAL NOT NULL DEFAULT 0,
  location_proximity_score REAL NOT NULL DEFAULT 0,
  time_compatibility_score REAL NOT NULL DEFAULT 0,
  matching_characteristics TEXT NOT NULL DEFAULT '[]',
  reasoning_summary TEXT NOT NULL,
  weights_used TEXT NOT NULL DEFAULT '{}',
  execution_mode TEXT NOT NULL DEFAULT 'demo_simulated',
  status TEXT NOT NULL DEFAULT 'suggested',
  is_demo INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE(lost_item_id, found_item_id)
);

CREATE TABLE IF NOT EXISTS verification_questions (
  id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES ai_matches(id) ON DELETE CASCADE,
  question_order INTEGER NOT NULL DEFAULT 1,
  question_text TEXT NOT NULL,
  question_type TEXT NOT NULL DEFAULT 'characteristic',
  expected_answer_private TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS verification_responses (
  id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES ai_matches(id) ON DELETE CASCADE,
  claimant_user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  attempt_number INTEGER NOT NULL DEFAULT 1,
  answers_json TEXT NOT NULL,
  ai_evaluation_score REAL,
  ai_evaluation_notes TEXT,
  consistency_flags TEXT DEFAULT '[]',
  requires_admin_review INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'pending_review',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recovery_requests (
  id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES ai_matches(id) ON DELETE CASCADE,
  claimant_user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  lost_item_id TEXT NOT NULL REFERENCES lost_items(id) ON DELETE CASCADE,
  found_item_id TEXT NOT NULL REFERENCES found_items(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'Match Found',
  verification_attempts INTEGER NOT NULL DEFAULT 0,
  notes TEXT,
  reviewed_by TEXT REFERENCES profiles(id) ON DELETE SET NULL,
  recovered_at TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recovery_appointments (
  id TEXT PRIMARY KEY,
  recovery_request_id TEXT NOT NULL REFERENCES recovery_requests(id) ON DELETE CASCADE,
  scheduled_date TEXT NOT NULL,
  scheduled_time_slot TEXT NOT NULL,
  collection_location TEXT NOT NULL,
  coordinator_id TEXT REFERENCES profiles(id) ON DELETE SET NULL,
  handover_code TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'scheduled',
  handover_confirmed_by TEXT REFERENCES profiles(id) ON DELETE SET NULL,
  handover_confirmed_at TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notifications (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  type TEXT NOT NULL,
  title TEXT NOT NULL,
  message TEXT NOT NULL,
  related_entity_type TEXT,
  related_entity_id TEXT,
  is_read INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_logs (
  id TEXT PRIMARY KEY,
  workflow_run_id TEXT NOT NULL,
  agent_name TEXT NOT NULL,
  action TEXT NOT NULL,
  input_summary TEXT DEFAULT '{}',
  output_summary TEXT DEFAULT '{}',
  execution_mode TEXT NOT NULL DEFAULT 'demo_simulated',
  duration_ms INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'success',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_reviews (
  id TEXT PRIMARY KEY,
  entity_type TEXT NOT NULL,
  entity_id TEXT NOT NULL,
  reviewer_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  decision TEXT NOT NULL,
  reason TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
"""


def init_db() -> None:
    with db_session() as conn:
        conn.executescript(SCHEMA_SQL)


def parse_json_field(val: Any, default: Any) -> Any:
    if val is None:
        return default
    if isinstance(val, (dict, list)):
        return val
    try:
        return json.loads(val)
    except Exception:
        return default
