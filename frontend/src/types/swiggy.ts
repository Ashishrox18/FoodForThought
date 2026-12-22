export interface PickupPoint {
  id: string;
  campus_id: string;
  name: string;
  landmark: string;
  access_note: string;
}

export interface Campus {
  id: string;
  name: string;
  city: string;
  eligible_students: number;
  is_pilot_campus: boolean;
  pickup_points: PickupPoint[];
}

export interface MealWindow {
  id: string;
  label: string;
  meal_type: string;
  start_time: string;
  end_time: string;
}

export interface Restaurant {
  id: string;
  name: string;
  cuisine: string;
  rating: number;
  delivery_mins: number;
  distance_km: number;
  availability_status: string;
  avg_cost_for_one: number;
  veg_friendly: boolean;
  source_mode: string;
}

export interface MenuVariant {
  name: string;
  price_delta: number;
}

export interface MenuItem {
  id: string;
  restaurant_id: string;
  name: string;
  category: string;
  cuisine: string;
  meal_type: string;
  price_inr: number;
  is_veg: boolean;
  is_filling: boolean;
  in_stock: boolean;
  variants: MenuVariant[];
  tags: string[];
}

export interface CouponInfo {
  code: string;
  description: string;
  min_subtotal: number;
  discount_inr: number;
  is_simulated: boolean;
}

export interface DiscoveryResponse {
  mode: string;
  is_simulated: boolean;
  disclaimer: string;
  supported_mcp_tools: string[];
  restaurants: Restaurant[];
  menu_items: MenuItem[];
  coupons: CouponInfo[];
}

export interface Participant {
  id: string;
  circle_id: string;
  student_handle: string;
  display_name: string;
  dietary_pref: "veg" | "non_veg" | "any";
  budget_limit: number;
  cuisine_pref: string;
  confirmed_selection: boolean;
  joined_at: string;
}

export interface Selection {
  id: string;
  circle_id: string;
  participant_id: string;
  restaurant_id: string;
  menu_item_id: string;
  item_name: string;
  variant_name?: string | null;
  unit_price_inr: number;
  quantity: number;
}

export interface ParticipantBill {
  participant_id: string;
  display_name: string;
  items_subtotal_inr: number;
  share_taxes_inr: number;
  share_delivery_fee_inr: number;
  share_discount_inr: number;
  payable_inr: number;
  within_budget: boolean;
  budget_limit: number;
}

export interface CircleCartSummary {
  restaurant_id?: string | null;
  restaurant_name?: string | null;
  subtotal_inr: number;
  taxes_inr: number;
  delivery_fee_inr: number;
  discount_inr: number;
  total_payable_inr: number;
  coupon_code?: string | null;
  participant_bills: ParticipantBill[];
  cod_eligible: boolean;
}

export interface CircleDetail {
  id: string;
  circle_code: string;
  name: string;
  host_name: string;
  campus_id: string;
  pickup_point_id: string;
  meal_type: string;
  meal_date: string;
  meal_window: string;
  restaurant_id?: string | null;
  max_individual_budget: number;
  participant_limit: number;
  description: string;
  status: string;
  source_mode: string;
  invite_link: string;
  participants_count: number;
  participants_selected_count: number;
  average_individual_spend: number;
  target_progress_pct: number;
  participants: Participant[];
  selections: Selection[];
  cart: CircleCartSummary;
}

export interface CircleOrder {
  id: string;
  circle_id: string;
  restaurant_id: string;
  subtotal_inr: number;
  taxes_inr: number;
  delivery_fee_inr: number;
  discount_inr: number;
  total_payable_inr: number;
  coupon_code?: string | null;
  payment_method: string;
  tracking_status: string;
  is_simulated: boolean;
  confirmed_by: string;
  created_at: string;
}

export interface CreateCirclePayload {
  name: string;
  host_name: string;
  host_handle: string;
  campus_id: string;
  pickup_point_id: string;
  meal_type: "breakfast" | "lunch" | "snacks" | "dinner" | "late_night";
  meal_date: string;
  meal_window: string;
  restaurant_id?: string | null;
  max_individual_budget: number;
  participant_limit: number;
  description: string;
  host_dietary_pref: "veg" | "non_veg" | "any";
  host_cuisine_pref: string;
}

export interface JoinCirclePayload {
  student_handle: string;
  display_name: string;
  dietary_pref: "veg" | "non_veg" | "any";
  budget_limit: number;
  cuisine_pref: string;
}

export interface MLRecommendedItem {
  menu_item_id: string;
  restaurant_id: string;
  restaurant_name: string;
  name: string;
  cuisine: string;
  meal_type: string;
  price_inr: number;
  is_veg: boolean;
  is_filling: boolean;
  score: number;
  reasons: string[];
}

export interface CircleMateResponse {
  answer: string;
  intent: string;
  provider: string;
  is_fallback: boolean;
  extracted_constraints: Record<string, unknown>;
  recommendations: MLRecommendedItem[];
  circle_draft?: Record<string, unknown> | null;
  disclaimer: string;
}

export interface DemandForecastResponse {
  expected_participants: number;
  demand_category: "low" | "medium" | "high";
  is_preliminary: boolean;
  fallback_active: boolean;
  explanation: string;
  model_info: {
    model_version: string;
    training_rows?: number;
    validation_rows?: number;
    validation_method?: string;
    baseline_mae?: number | null;
    model_mae?: number | null;
    feature_importances?: Record<string, number>;
    data_note?: string;
  };
}

export interface GroupCompatibilityRestaurant {
  restaurant_id: string;
  restaurant_name: string;
  cuisine: string;
  compatibility_score: number;
  satisfied_members: number;
  total_members: number;
  blocking_reasons: string[];
  recommended_items_per_member: Record<string, { item_name: string; price_inr: number }>;
}

export interface InsightsPulseResponse {
  actual_metrics: {
    active_circles: number;
    total_participants: number;
    completed_orders: number;
    avg_group_size: number;
    avg_order_value_inr: number;
    repeat_participation_pct: number;
    restaurant_participation_count: number;
    meal_window_demand: { window: string; count: number }[];
    estimated_order_consolidation_pct: number;
  };
  pulse: {
    popular_meal_windows: { label: string; count: number }[];
    high_demand_cuisines: { label: string; count: number }[];
    veg_demand_pct: number;
    avg_budget_inr: number;
    underserved_windows: string[];
  };
  disclaimer: string;
}

export interface ResearchSubmissionPayload {
  campus_name: string;
  year_of_study: string;
  consent_given: boolean;
  contact_optional?: string;
  ordering_frequency: string;
  typical_budget_inr: number;
  individual_vs_group: string;
  main_frustration: string;
  interest_in_circles: string;
  preferred_incentive: string;
  preferred_meal_timing: string;
  pickup_vs_delivery: string;
  preferred_cuisine: string;
  willingness_shared_ordering: number;
}

export interface ResearchDashboard {
  total_responses: number;
  validation_status: string;
  budget_distribution: { label: string; count: number }[];
  group_ordering_frequency: { label: string; count: number }[];
  main_pain_points: { label: string; count: number }[];
  preferred_meal_windows: { label: string; count: number }[];
  preferred_pickup_methods: { label: string; count: number }[];
  circle_interest_breakdown: { label: string; count: number }[];
  avg_willingness_score: number | null;
}

export interface HealthResponse {
  status: string;
  database: string;
  mcp_mode: string;
  ai_mode: string;
  circles_count: number;
}
