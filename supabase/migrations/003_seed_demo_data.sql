-- ============================================================
-- FindIt: Migration 003 - College Campus Seed Demo Data
-- Clearly labelled demo records for campus demonstration
-- ============================================================

INSERT INTO public.institutions (id, name, code, type, address, city, contact_email, collection_desk_location)
VALUES
  ('11111111-1111-1111-1111-111111111111', 'Northbridge University Campus', 'NBU-MAIN', 'university', '450 University Ave', 'Bengaluru', 'lostandfound@northbridge.edu', 'Student Union Building, Ground Floor Security Desk'),
  ('22222222-2222-2222-2222-222222222222', 'Metro Central Mall & Transit Hub', 'MCM-01', 'mall', '120 MG Road', 'Bengaluru', 'helpdesk@metrocentral.com', 'Concierge Desk B, Level 1')
ON CONFLICT (code) DO NOTHING;
