-- ============================================================
-- FindIt: Migration 002 - Row Level Security (RLS) & Storage
-- ============================================================

-- Enable RLS on all 15 tables
ALTER TABLE public.institutions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lost_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.found_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.item_images ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.image_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.text_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_matches ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.verification_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.verification_responses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recovery_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recovery_appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.admin_reviews ENABLE ROW LEVEL SECURITY;

-- Role helper functions
CREATE OR REPLACE FUNCTION public.is_admin()
RETURNS BOOLEAN AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.profiles WHERE id = auth.uid() AND role = 'admin'
  );
$$ LANGUAGE sql SECURITY DEFINER STABLE;

CREATE OR REPLACE FUNCTION public.is_staff_or_admin()
RETURNS BOOLEAN AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.profiles WHERE id = auth.uid() AND role IN ('admin', 'staff')
  );
$$ LANGUAGE sql SECURITY DEFINER STABLE;

-- Public-safe views that strip private_identifying_details and contact PII
CREATE OR REPLACE VIEW public.public_lost_items_view AS
SELECT
  id, report_code, institution_id, item_name, category, description,
  lost_date, approximate_time, lost_location, institution_or_event,
  colour, brand, distinguishing_features, status, is_demo, created_at
FROM public.lost_items
WHERE status <> 'removed';

CREATE OR REPLACE VIEW public.public_found_items_view AS
SELECT
  id, report_code, institution_id, item_name, category, description,
  found_date, approximate_time, found_location, institution_or_event,
  colour, brand, distinguishing_features, current_item_status,
  handover_location, status, is_demo, created_at
FROM public.found_items
WHERE status <> 'removed';

-- Profiles policies
CREATE POLICY "Users read own profile" ON public.profiles
  FOR SELECT USING (id = auth.uid() OR public.is_staff_or_admin());
CREATE POLICY "Users update own profile" ON public.profiles
  FOR UPDATE USING (id = auth.uid());
CREATE POLICY "Admins manage profiles" ON public.profiles
  FOR ALL USING (public.is_admin());

-- Institutions policies
CREATE POLICY "Anyone authenticated reads institutions" ON public.institutions
  FOR SELECT USING (auth.role() = 'authenticated');
CREATE POLICY "Admins manage institutions" ON public.institutions
  FOR ALL USING (public.is_admin());

-- Lost items policies
CREATE POLICY "Read lost items" ON public.lost_items
  FOR SELECT USING (status <> 'removed' OR user_id = auth.uid() OR public.is_staff_or_admin());
CREATE POLICY "Insert own lost items" ON public.lost_items
  FOR INSERT WITH CHECK (user_id = auth.uid());
CREATE POLICY "Update own or admin lost items" ON public.lost_items
  FOR UPDATE USING (user_id = auth.uid() OR public.is_staff_or_admin());

-- Found items policies
CREATE POLICY "Read found items" ON public.found_items
  FOR SELECT USING (status <> 'removed' OR user_id = auth.uid() OR public.is_staff_or_admin());
CREATE POLICY "Insert own found items" ON public.found_items
  FOR INSERT WITH CHECK (user_id = auth.uid());
CREATE POLICY "Update own or staff found items" ON public.found_items
  FOR UPDATE USING (user_id = auth.uid() OR public.is_staff_or_admin());

-- AI matches policies
CREATE POLICY "Users read matches involving their items" ON public.ai_matches
  FOR SELECT USING (
    public.is_staff_or_admin()
    OR EXISTS (SELECT 1 FROM public.lost_items li WHERE li.id = lost_item_id AND li.user_id = auth.uid())
    OR EXISTS (SELECT 1 FROM public.found_items fi WHERE fi.id = found_item_id AND fi.user_id = auth.uid())
  );

-- Verification questions: NEVER expose expected_answer_private directly to regular users;
-- Edge Functions with service_role read expected_answer_private and return question_text only.
CREATE POLICY "Staff/admin manage verification questions" ON public.verification_questions
  FOR ALL USING (public.is_staff_or_admin());

-- Verification responses
CREATE POLICY "Claimant or staff read verification responses" ON public.verification_responses
  FOR SELECT USING (claimant_user_id = auth.uid() OR public.is_staff_or_admin());
CREATE POLICY "Claimant inserts verification response" ON public.verification_responses
  FOR INSERT WITH CHECK (claimant_user_id = auth.uid());

-- Recovery requests & appointments
CREATE POLICY "Participant or staff read recovery requests" ON public.recovery_requests
  FOR SELECT USING (claimant_user_id = auth.uid() OR public.is_staff_or_admin());
CREATE POLICY "Claimant inserts recovery request" ON public.recovery_requests
  FOR INSERT WITH CHECK (claimant_user_id = auth.uid());
CREATE POLICY "Staff/admin update recovery requests" ON public.recovery_requests
  FOR UPDATE USING (public.is_staff_or_admin());

CREATE POLICY "Participant or staff read appointments" ON public.recovery_appointments
  FOR SELECT USING (
    public.is_staff_or_admin()
    OR EXISTS (SELECT 1 FROM public.recovery_requests rr WHERE rr.id = recovery_request_id AND rr.claimant_user_id = auth.uid())
  );

-- Notifications (Realtime enabled)
CREATE POLICY "Users read own notifications" ON public.notifications
  FOR SELECT USING (user_id = auth.uid());
CREATE POLICY "Users update own notifications" ON public.notifications
  FOR UPDATE USING (user_id = auth.uid());

-- Agent logs & admin reviews: staff/admin only
CREATE POLICY "Staff/admin read agent logs" ON public.agent_logs
  FOR SELECT USING (public.is_staff_or_admin());
CREATE POLICY "Admin manage reviews" ON public.admin_reviews
  FOR ALL USING (public.is_staff_or_admin());

-- Enable Realtime on notifications & recovery_requests
ALTER PUBLICATION supabase_realtime ADD TABLE public.notifications;
ALTER PUBLICATION supabase_realtime ADD TABLE public.recovery_requests;
ALTER PUBLICATION supabase_realtime ADD TABLE public.ai_matches;

-- Storage bucket for item images (5MB limit, JPEG/PNG/WEBP only)
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'item-images',
  'item-images',
  false,
  5242880,
  ARRAY['image/jpeg', 'image/png', 'image/webp']
)
ON CONFLICT (id) DO NOTHING;

CREATE POLICY "Authenticated upload item images" ON storage.objects
  FOR INSERT WITH CHECK (bucket_id = 'item-images' AND auth.role() = 'authenticated');
CREATE POLICY "Authenticated read non-sensitive item images" ON storage.objects
  FOR SELECT USING (bucket_id = 'item-images' AND auth.role() = 'authenticated');
