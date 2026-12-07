export interface UserProfile {
  college_name: string;
  phone_number?: string | null;
  hostel_or_area?: string | null;
  avatar_url?: string | null;
  bio?: string | null;
  monthly_budget: string | number;
  notify_order_updates: boolean;
  notify_group_invites: boolean;
  notify_budget_alerts: boolean;
}

export interface UserPreference {
  dietary_type: "veg" | "non_veg" | "eggetarian" | "vegan";
  spice_level: "mild" | "medium" | "spicy";
  favorite_cuisines: string[];
  favorite_categories: string[];
  allergies: string[];
  disliked_ingredients: string[];
  favorite_restaurant_ids: string[];
  preferred_budget_per_meal: string | number;
}

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: "student" | "group_admin" | "platform_admin";
  is_active: boolean;
  profile?: UserProfile | null;
  preference?: UserPreference | null;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Restaurant {
  id: string;
  name: string;
  slug: string;
  description: string;
  cuisine_type: string;
  rating: string | number;
  rating_count: number;
  delivery_time_mins: number;
  delivery_fee: string | number;
  min_order_amount: string | number;
  tax_rate: string | number;
  discount_percent: string | number;
  discount_cap: string | number;
  min_discount_order: string | number;
  is_veg_only: boolean;
  is_open: boolean;
  is_sample_data: boolean;
  image_url: string;
  address_text: string;
}

export interface MenuItem {
  id: string;
  restaurant_id: string;
  category_id: string;
  name: string;
  description: string;
  price: string | number;
  original_price?: string | number | null;
  dietary_type: string;
  is_veg: boolean;
  spice_level: string;
  allergens: string[];
  tags: string[];
  calories?: number | null;
  is_available: boolean;
  is_bestseller: boolean;
  rating: string | number;
  image_url: string;
  prep_time_mins: number;
}

export interface MenuCategory {
  id: string;
  name: string;
  description?: string | null;
  display_order: number;
  items: MenuItem[];
}

export interface RestaurantDetail extends Restaurant {
  categories: MenuCategory[];
  menu_items: MenuItem[];
}

export interface GroupMember {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  role: string;
  dietary_type: string;
  allergies: string[];
  individual_budget?: string | number | null;
  dietary_note?: string | null;
  status: string;
  member_subtotal: string | number;
  joined_at: string;
}

export interface GroupSummary {
  id: string;
  name: string;
  description?: string | null;
  creator_id: string;
  restaurant_id?: string | null;
  restaurant_name?: string | null;
  max_members: number;
  member_count: number;
  total_budget: string | number;
  individual_budget_limit?: string | number | null;
  delivery_location: string;
  order_deadline?: string | null;
  status: "open" | "locked" | "ordered" | "cancelled";
  is_locked: boolean;
  invitation_code: string;
  split_method: "equal" | "proportional";
  cart_subtotal: string | number;
  remaining_budget: string | number;
  created_at: string;
}

export interface GroupDetail extends GroupSummary {
  invite_url: string;
  qr_code_data_url: string;
  members: GroupMember[];
}

export interface CartItem {
  id: string;
  cart_id: string;
  group_id: string;
  user_id: string;
  user_name: string;
  menu_item_id: string;
  item_name: string;
  restaurant_id: string;
  restaurant_name: string;
  is_veg: boolean;
  quantity: number;
  unit_price: string | number;
  line_total: string | number;
  special_instructions?: string | null;
  image_url?: string | null;
}

export interface MemberCartSummary {
  user_id: string;
  user_name: string;
  item_count: number;
  subtotal: string | number;
  individual_budget_limit?: string | number | null;
  over_individual_budget: boolean;
  items: CartItem[];
}

export interface GroupCart {
  cart_id: string;
  group_id: string;
  group_name: string;
  restaurant_id?: string | null;
  restaurant_name?: string | null;
  status: string;
  is_locked: boolean;
  total_budget: string | number;
  items_subtotal: string | number;
  estimated_discount: string | number;
  estimated_delivery_fee: string | number;
  estimated_tax: string | number;
  estimated_total: string | number;
  remaining_budget: string | number;
  over_group_budget: boolean;
  total_items_count: number;
  items: CartItem[];
  member_carts: MemberCartSummary[];
}

export interface AllocatedItem {
  member_id: string;
  member_name: string;
  dietary_type: string;
  menu_item_id: string;
  item_name: string;
  is_veg: boolean;
  unit_price: string | number;
  quantity: number;
  shared_charge_share: string | number;
  total_member_payable: string | number;
  match_reason: string;
}

export interface OptimizationPlan {
  recommendation_id?: string | null;
  mode: "cheapest" | "best_match" | "balanced";
  feasible: boolean;
  restaurant_id?: string | null;
  restaurant_name?: string | null;
  total_budget: string | number;
  items_subtotal: string | number;
  discount_amount: string | number;
  delivery_fee: string | number;
  tax_amount: string | number;
  shared_charges: string | number;
  total_cost: string | number;
  remaining_budget: string | number;
  estimated_savings: string | number;
  reason: string;
  allocations: AllocatedItem[];
  alternatives: string[];
}

export interface PaymentAllocation {
  id: string;
  order_id: string;
  user_id: string;
  user_name?: string | null;
  payment_id?: string | null;
  item_subtotal: string | number;
  discount_share: string | number;
  delivery_share: string | number;
  tax_share: string | number;
  extra_charges: string | number;
  final_amount: string | number;
  status: string;
}

export interface OrderEvent {
  id: string;
  status: string;
  title: string;
  description: string;
  created_at: string;
}

export interface OrderItem {
  id: string;
  user_id: string;
  user_name?: string | null;
  item_name: string;
  restaurant_name: string;
  is_veg: boolean;
  quantity: number;
  unit_price: string | number;
  total_price: string | number;
  special_instructions?: string | null;
}

export interface Order {
  id: string;
  order_number: string;
  group_id: string;
  group_name?: string | null;
  restaurant_id?: string | null;
  restaurant_name?: string | null;
  created_by: string;
  delivery_location: string;
  split_method: string;
  items_subtotal: string | number;
  discount_amount: string | number;
  delivery_fee: string | number;
  tax_amount: string | number;
  total_amount: string | number;
  status: string;
  estimated_delivery_mins: number;
  is_simulated: boolean;
  created_at: string;
  items: OrderItem[];
  events: OrderEvent[];
  allocations: PaymentAllocation[];
}
