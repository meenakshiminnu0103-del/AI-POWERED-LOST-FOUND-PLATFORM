export type UserRole = "user" | "staff" | "admin";

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  phone?: string;
  role: UserRole;
  institution_id?: string;
  department?: string;
  student_or_staff_id_masked?: string;
  avatar_url?: string;
  notification_preferences: {
    email: boolean;
    in_app: boolean;
    strong_match_only: boolean;
  };
  is_suspended: boolean;
  created_at: string;
}

export interface ItemImage {
  id: string;
  public_url: string;
  mime_type: string;
  ai_visual_tags: string[];
  ai_dominant_colors: string[];
  ai_detected_brand?: string;
  ai_summary?: string;
  is_sensitive: boolean;
}

export interface LostOrFoundItem {
  id: string;
  report_code: string;
  report_type: "lost" | "found";
  user_id: string;
  item_name: string;
  category: string;
  description: string;
  lost_date?: string;
  found_date?: string;
  event_date?: string;
  approximate_time?: string;
  lost_location?: string;
  found_location?: string;
  location?: string;
  institution_or_event: string;
  colour?: string;
  brand?: string;
  distinguishing_features?: string;
  private_identifying_details?: string;
  current_item_status?: string;
  handover_location?: string;
  status: string;
  is_demo: number | boolean;
  primary_image_url?: string | null;
  images?: ItemImage[];
  created_at: string;
}

export interface AIMatch {
  id: string;
  overall_score: number;
  confidence_band: "very_strong" | "strong" | "possible" | "low_priority";
  image_similarity_score: number;
  description_similarity_score: number;
  category_compatibility_score: number;
  location_proximity_score: number;
  time_compatibility_score: number;
  matching_characteristics: string[];
  reasoning_summary: string;
  weights_used: Record<string, number>;
  execution_mode: "live_openai" | "demo_simulated";
  status: string;
  is_demo: boolean;
  created_at: string;
  lost_item: LostOrFoundItem;
  found_item: LostOrFoundItem;
  recovery_request?: {
    id: string;
    status: string;
    verification_attempts: number;
  } | null;
}

export interface VerificationQuestion {
  id: string;
  match_id: string;
  question_order: number;
  question_text: string;
  question_type: string;
}

export interface RecoveryAppointment {
  id: string;
  recovery_request_id: string;
  scheduled_date: string;
  scheduled_time_slot: string;
  collection_location: string;
  handover_code: string;
  status: string;
  handover_confirmed_at?: string;
}

export interface RecoveryRequestItem {
  id: string;
  match_id: string;
  claimant_user_id: string;
  claimant_name: string;
  lost_item_id: string;
  found_item_id: string;
  lost_item_name: string;
  found_item_name: string;
  lost_code: string;
  found_code: string;
  handover_location?: string;
  status: string;
  verification_attempts: number;
  notes?: string;
  recovered_at?: string;
  updated_at: string;
  appointments: RecoveryAppointment[];
}

export interface AppNotification {
  id: string;
  user_id: string;
  type: string;
  title: string;
  message: string;
  related_entity_type?: string;
  related_entity_id?: string;
  is_read: boolean;
  created_at: string;
}

export interface AgentLogEntry {
  id: string;
  workflow_run_id: string;
  agent_name: string;
  action: string;
  input_summary: Record<string, unknown>;
  output_summary: Record<string, unknown>;
  execution_mode: string;
  duration_ms: number;
  status: string;
  created_at: string;
}
