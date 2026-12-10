-- ============================================================
-- FindIt: Smart AI-Powered Lost & Found Platform
-- Migration 001: Core 15 PostgreSQL Tables, Indexes & Triggers
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Helper trigger for automatic updated_at timestamps
CREATE OR REPLACE FUNCTION public.handle_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 1. institutions
CREATE TABLE IF NOT EXISTS public.institutions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  code TEXT UNIQUE NOT NULL,
  type TEXT NOT NULL DEFAULT 'university' CHECK (type IN ('university', 'college', 'public_space', 'office', 'mall', 'event')),
  address TEXT,
  city TEXT,
  contact_email TEXT,
  collection_desk_location TEXT,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. profiles
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  full_name TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  phone TEXT,
  role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin', 'staff')),
  institution_id UUID REFERENCES public.institutions(id) ON DELETE SET NULL,
  department TEXT,
  student_or_staff_id_masked TEXT,
  avatar_url TEXT,
  notification_preferences JSONB NOT NULL DEFAULT '{"email": true, "in_app": true, "strong_match_only": false}'::jsonb,
  is_suspended BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. lost_items
CREATE TABLE IF NOT EXISTS public.lost_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  report_code TEXT UNIQUE NOT NULL,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  institution_id UUID REFERENCES public.institutions(id) ON DELETE SET NULL,
  item_name TEXT NOT NULL,
  category TEXT NOT NULL CHECK (category IN (
    'Identification cards', 'Mobile phones', 'Laptops', 'Wallets', 'Bags',
    'Books', 'Watches', 'Jewellery', 'Electronic devices', 'Clothing',
    'Personal accessories', 'Other'
  )),
  description TEXT NOT NULL,
  lost_date DATE NOT NULL,
  approximate_time TEXT,
  lost_location TEXT NOT NULL,
  institution_or_event TEXT NOT NULL,
  colour TEXT,
  brand TEXT,
  distinguishing_features TEXT,
  private_identifying_details TEXT, -- Protected, never returned in public views
  additional_details TEXT,
  contact_preference TEXT NOT NULL DEFAULT 'in_app' CHECK (contact_preference IN ('in_app', 'email', 'phone')),
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'matched', 'verification_pending', 'recovered', 'closed', 'removed')),
  is_demo BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. found_items
CREATE TABLE IF NOT EXISTS public.found_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  report_code TEXT UNIQUE NOT NULL,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  institution_id UUID REFERENCES public.institutions(id) ON DELETE SET NULL,
  item_name TEXT NOT NULL,
  category TEXT NOT NULL CHECK (category IN (
    'Identification cards', 'Mobile phones', 'Laptops', 'Wallets', 'Bags',
    'Books', 'Watches', 'Jewellery', 'Electronic devices', 'Clothing',
    'Personal accessories', 'Other'
  )),
  description TEXT NOT NULL,
  found_date DATE NOT NULL,
  approximate_time TEXT,
  found_location TEXT NOT NULL,
  institution_or_event TEXT NOT NULL,
  colour TEXT,
  brand TEXT,
  distinguishing_features TEXT,
  private_identifying_details TEXT, -- Hidden details used ONLY for verification questions
  current_item_status TEXT NOT NULL DEFAULT 'held_by_finder' CHECK (current_item_status IN ('held_by_finder', 'submitted_to_desk', 'in_security_custody', 'returned')),
  handover_location TEXT,
  status TEXT NOT NULL DEFAULT 'available' CHECK (status IN ('available', 'matched', 'verification_pending', 'recovered', 'closed', 'removed')),
  is_demo BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. item_images
CREATE TABLE IF NOT EXISTS public.item_images (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  item_type TEXT NOT NULL CHECK (item_type IN ('lost', 'found')),
  lost_item_id UUID REFERENCES public.lost_items(id) ON DELETE CASCADE,
  found_item_id UUID REFERENCES public.found_items(id) ON DELETE CASCADE,
  storage_path TEXT NOT NULL,
  public_url TEXT,
  mime_type TEXT NOT NULL,
  file_size_bytes INTEGER NOT NULL CHECK (file_size_bytes > 0 AND file_size_bytes <= 10485760),
  ai_visual_tags JSONB DEFAULT '[]'::jsonb,
  ai_dominant_colors JSONB DEFAULT '[]'::jsonb,
  ai_detected_brand TEXT,
  ai_summary TEXT,
  is_sensitive BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_item_image_ref CHECK (
    (item_type = 'lost' AND lost_item_id IS NOT NULL AND found_item_id IS NULL) OR
    (item_type = 'found' AND found_item_id IS NOT NULL AND lost_item_id IS NULL)
  )
);

-- 6. image_embeddings
CREATE TABLE IF NOT EXISTS public.image_embeddings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  image_id UUID NOT NULL REFERENCES public.item_images(id) ON DELETE CASCADE,
  model_name TEXT NOT NULL DEFAULT 'clip-vit-or-vision-summary',
  embedding vector(1536),
  feature_vector JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. text_embeddings
CREATE TABLE IF NOT EXISTS public.text_embeddings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  item_type TEXT NOT NULL CHECK (item_type IN ('lost', 'found')),
  lost_item_id UUID REFERENCES public.lost_items(id) ON DELETE CASCADE,
  found_item_id UUID REFERENCES public.found_items(id) ON DELETE CASCADE,
  model_name TEXT NOT NULL DEFAULT 'text-embedding-3-small',
  source_text TEXT NOT NULL,
  keywords JSONB DEFAULT '[]'::jsonb,
  embedding vector(1536),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. ai_matches
CREATE TABLE IF NOT EXISTS public.ai_matches (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  lost_item_id UUID NOT NULL REFERENCES public.lost_items(id) ON DELETE CASCADE,
  found_item_id UUID NOT NULL REFERENCES public.found_items(id) ON DELETE CASCADE,
  overall_score NUMERIC(5,2) NOT NULL CHECK (overall_score >= 0 AND overall_score <= 100),
  confidence_band TEXT NOT NULL CHECK (confidence_band IN ('very_strong', 'strong', 'possible', 'low_priority')),
  image_similarity_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  description_similarity_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  category_compatibility_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  location_proximity_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  time_compatibility_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  matching_characteristics JSONB NOT NULL DEFAULT '[]'::jsonb,
  reasoning_summary TEXT NOT NULL,
  weights_used JSONB NOT NULL DEFAULT '{}'::jsonb,
  status TEXT NOT NULL DEFAULT 'suggested' CHECK (status IN ('suggested', 'verification_requested', 'verified', 'rejected', 'expired')),
  is_demo BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(lost_item_id, found_item_id)
);

-- 9. verification_questions (Private - NEVER expose expected_answer_hash/keywords publicly)
CREATE TABLE IF NOT EXISTS public.verification_questions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  match_id UUID NOT NULL REFERENCES public.ai_matches(id) ON DELETE CASCADE,
  question_order INTEGER NOT NULL DEFAULT 1,
  question_text TEXT NOT NULL,
  question_type TEXT NOT NULL DEFAULT 'characteristic' CHECK (question_type IN ('characteristic', 'color_detail', 'hidden_feature', 'contents', 'location_context')),
  expected_answer_private TEXT NOT NULL, -- Stored server-side ONLY
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. verification_responses
CREATE TABLE IF NOT EXISTS public.verification_responses (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  match_id UUID NOT NULL REFERENCES public.ai_matches(id) ON DELETE CASCADE,
  claimant_user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  attempt_number INTEGER NOT NULL DEFAULT 1 CHECK (attempt_number >= 1 AND attempt_number <= 3),
  answers JSONB NOT NULL, -- [{question_id, answer_text}]
  ai_evaluation_score NUMERIC(5,2),
  ai_evaluation_notes TEXT,
  consistency_flags JSONB DEFAULT '[]'::jsonb,
  requires_admin_review BOOLEAN NOT NULL DEFAULT TRUE,
  status TEXT NOT NULL DEFAULT 'pending_review' CHECK (status IN ('pending_review', 'ai_passed_awaiting_admin', 'flagged', 'approved', 'rejected')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. recovery_requests
CREATE TABLE IF NOT EXISTS public.recovery_requests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  match_id UUID NOT NULL REFERENCES public.ai_matches(id) ON DELETE CASCADE,
  claimant_user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  lost_item_id UUID NOT NULL REFERENCES public.lost_items(id) ON DELETE CASCADE,
  found_item_id UUID NOT NULL REFERENCES public.found_items(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'Match Found' CHECK (status IN (
    'Match Found', 'Verification Pending', 'Under Review',
    'Ownership Verified', 'Collection Scheduled', 'Recovered', 'Rejected'
  )),
  verification_attempts INTEGER NOT NULL DEFAULT 0,
  notes TEXT,
  reviewed_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
  recovered_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 12. recovery_appointments
CREATE TABLE IF NOT EXISTS public.recovery_appointments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  recovery_request_id UUID NOT NULL REFERENCES public.recovery_requests(id) ON DELETE CASCADE,
  scheduled_date DATE NOT NULL,
  scheduled_time_slot TEXT NOT NULL,
  collection_location TEXT NOT NULL,
  coordinator_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
  handover_code TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'rescheduled', 'completed', 'cancelled')),
  handover_confirmed_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
  handover_confirmed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 13. notifications
CREATE TABLE IF NOT EXISTS public.notifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  type TEXT NOT NULL CHECK (type IN (
    'new_potential_match', 'strong_match_identified', 'ownership_verification_requested',
    'verification_completed', 'recovery_request_approved', 'recovery_appointment_scheduled',
    'item_recovered', 'new_admin_message'
  )),
  title TEXT NOT NULL,
  message TEXT NOT NULL,
  related_entity_type TEXT,
  related_entity_id UUID,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 14. agent_logs
CREATE TABLE IF NOT EXISTS public.agent_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workflow_run_id UUID NOT NULL,
  agent_name TEXT NOT NULL CHECK (agent_name IN (
    'coordinator', 'image_analysis_agent', 'description_analysis_agent',
    'location_time_agent', 'item_matching_agent', 'ownership_verification_agent',
    'notification_recovery_agent'
  )),
  action TEXT NOT NULL,
  input_summary JSONB DEFAULT '{}'::jsonb,
  output_summary JSONB DEFAULT '{}'::jsonb,
  execution_mode TEXT NOT NULL DEFAULT 'demo_simulated' CHECK (execution_mode IN ('live_openai', 'demo_simulated')),
  duration_ms INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'success' CHECK (status IN ('started', 'success', 'warning', 'error')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 15. admin_reviews
CREATE TABLE IF NOT EXISTS public.admin_reviews (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  entity_type TEXT NOT NULL CHECK (entity_type IN ('verification_response', 'recovery_request', 'lost_item', 'found_item', 'dispute')),
  entity_id UUID NOT NULL,
  reviewer_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  decision TEXT NOT NULL CHECK (decision IN ('approved', 'rejected', 'escalated', 'removed', 'needs_info')),
  reason TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for fast querying
CREATE INDEX IF NOT EXISTS idx_lost_items_user ON public.lost_items(user_id);
CREATE INDEX IF NOT EXISTS idx_lost_items_category_status ON public.lost_items(category, status);
CREATE INDEX IF NOT EXISTS idx_lost_items_date ON public.lost_items(lost_date DESC);
CREATE INDEX IF NOT EXISTS idx_found_items_user ON public.found_items(user_id);
CREATE INDEX IF NOT EXISTS idx_found_items_category_status ON public.found_items(category, status);
CREATE INDEX IF NOT EXISTS idx_found_items_date ON public.found_items(found_date DESC);
CREATE INDEX IF NOT EXISTS idx_ai_matches_lost ON public.ai_matches(lost_item_id, overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_ai_matches_found ON public.ai_matches(found_item_id, overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON public.notifications(user_id, is_read, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_recovery_requests_claimant ON public.recovery_requests(claimant_user_id, status);
CREATE INDEX IF NOT EXISTS idx_agent_logs_workflow ON public.agent_logs(workflow_run_id, created_at ASC);

-- Attach updated_at triggers to all 15 tables
DO $$
DECLARE
  t TEXT;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'institutions', 'profiles', 'lost_items', 'found_items', 'item_images',
    'image_embeddings', 'text_embeddings', 'ai_matches', 'verification_questions',
    'verification_responses', 'recovery_requests', 'recovery_appointments',
    'notifications', 'agent_logs', 'admin_reviews'
  ]
  LOOP
    EXECUTE format('DROP TRIGGER IF EXISTS trg_%I_updated_at ON public.%I;', t, t);
    EXECUTE format('CREATE TRIGGER trg_%I_updated_at BEFORE UPDATE ON public.%I FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();', t, t);
  END LOOP;
END $$;
