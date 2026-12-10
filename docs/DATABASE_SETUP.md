# FindIt Database Setup Guide (Supabase PostgreSQL)

## Overview
FindIt uses 15 PostgreSQL tables with UUID primary keys, foreign keys, `created_at`/`updated_at` triggers, indexes, `pgvector` embeddings, Row Level Security (RLS), and Supabase Storage.

## Tables Included
1. `institutions`
2. `profiles`
3. `lost_items`
4. `found_items`
5. `item_images`
6. `image_embeddings`
7. `text_embeddings`
8. `ai_matches`
9. `verification_questions` (protected server-side expected answers)
10. `verification_responses`
11. `recovery_requests`
12. `recovery_appointments`
13. `notifications` (Realtime enabled)
14. `agent_logs`
15. `admin_reviews`

## Steps to Deploy to Supabase
1. Create a new Supabase project at https://supabase.com.
2. Open the **SQL Editor** and run the migrations in order:
   - `supabase/migrations/001_initial_schema.sql`
   - `supabase/migrations/002_rls_and_storage.sql`
   - `supabase/migrations/003_seed_demo_data.sql`
3. Deploy the Edge Functions:
   ```bash
   supabase functions deploy ai-match-coordinator
   supabase functions deploy verify-ownership
   supabase functions deploy send-notification
   ```
4. Set `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` in `.env`, and set `SUPABASE_SERVICE_ROLE_KEY` + `OPENAI_API_KEY` in Supabase Project Secrets (never in frontend code).
