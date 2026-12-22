import type {
  Campus,
  CircleDetail,
  CircleMateResponse,
  CircleOrder,
  CreateCirclePayload,
  DemandForecastResponse,
  DiscoveryResponse,
  GroupCompatibilityRestaurant,
  HealthResponse,
  InsightsPulseResponse,
  JoinCirclePayload,
  MealWindow,
  MLRecommendedItem,
  ResearchDashboard,
  ResearchSubmissionPayload,
} from "../types/swiggy";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = "API_ERROR") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
    ...options,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let code = "HTTP_ERROR";
    try {
      const errBody = (await res.json()) as {
        detail?: string | { msg?: string }[];
        error?: { message?: string; code?: string };
      };
      if (errBody.error?.message) {
        message = errBody.error.message;
        code = errBody.error.code ?? code;
      } else if (typeof errBody.detail === "string") {
        message = errBody.detail;
      } else if (Array.isArray(errBody.detail) && errBody.detail[0]?.msg) {
        message = errBody.detail[0].msg;
      }
    } catch {
      // keep default error text
    }
    throw new ApiError(message, res.status, code);
  }

  return (await res.json()) as T;
}

export const api = {
  getHealth: () => request<HealthResponse>("/health"),
  getCampuses: () => request<Campus[]>("/campuses"),
  getMealWindows: () => request<MealWindow[]>("/meal-windows"),
  getDiscovery: (params?: {
    cuisine?: string;
    max_budget?: number;
    query?: string;
    veg_only?: boolean;
  }) => {
    const search = new URLSearchParams();
    if (params?.cuisine && params.cuisine !== "All") search.set("cuisine", params.cuisine);
    if (params?.max_budget) search.set("max_budget", String(params.max_budget));
    if (params?.query) search.set("query", params.query);
    if (params?.veg_only) search.set("veg_only", "true");
    const qs = search.toString();
    return request<DiscoveryResponse>(`/discovery${qs ? `?${qs}` : ""}`);
  },
  getCircles: (campusId?: string) =>
    request<CircleDetail[]>(`/circles${campusId ? `?campus_id=${encodeURIComponent(campusId)}` : ""}`),
  getCircle: (circleRef: string, couponCode?: string) =>
    request<CircleDetail>(
      `/circles/${encodeURIComponent(circleRef)}${
        couponCode ? `?coupon_code=${encodeURIComponent(couponCode)}` : ""
      }`
    ),
  createCircle: (payload: CreateCirclePayload) =>
    request<CircleDetail>("/circles", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  joinCircle: (circleRef: string, payload: JoinCirclePayload) =>
    request<CircleDetail>(`/circles/${encodeURIComponent(circleRef)}/join`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  addSelection: (
    circleRef: string,
    payload: { participant_id: string; menu_item_id: string; variant_name?: string; quantity: number }
  ) =>
    request<CircleDetail>(`/circles/${encodeURIComponent(circleRef)}/selections`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  removeSelection: (circleRef: string, selectionId: string) =>
    request<CircleDetail>(
      `/circles/${encodeURIComponent(circleRef)}/selections/${encodeURIComponent(selectionId)}`,
      { method: "DELETE" }
    ),
  checkoutCircle: (
    circleRef: string,
    payload: { confirmed_by: string; explicit_confirmation: boolean; coupon_code?: string; payment_method: "UPI" | "COD" }
  ) =>
    request<CircleOrder>(`/circles/${encodeURIComponent(circleRef)}/checkout`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getCircleOrder: (circleRef: string) =>
    request<CircleOrder | null>(`/circles/${encodeURIComponent(circleRef)}/order`),
  askCircleMate: (payload: { message: string; circle_code?: string; campus_id?: string }) =>
    request<CircleMateResponse>("/copilot/circlemate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getDemandForecast: (params: {
    day_of_week: number;
    meal_type: string;
    campus_id: string;
    has_campus_event: boolean;
  }) => {
    const q = new URLSearchParams({
      day_of_week: String(params.day_of_week),
      meal_type: params.meal_type,
      campus_id: params.campus_id,
      has_campus_event: String(params.has_campus_event),
    });
    return request<DemandForecastResponse>(`/ml/demand-forecast?${q.toString()}`);
  },
  getMlRecommendations: (params: {
    max_budget: number;
    dietary_pref: string;
    cuisine?: string;
    meal_type?: string;
  }) => {
    const q = new URLSearchParams({
      max_budget: String(params.max_budget),
      dietary_pref: params.dietary_pref,
    });
    if (params.cuisine && params.cuisine !== "All") q.set("cuisine", params.cuisine);
    if (params.meal_type) q.set("meal_type", params.meal_type);
    return request<{ items: MLRecommendedItem[] }>(`/ml/recommendations?${q.toString()}`);
  },
  getGroupCompatibility: (circleRef: string) =>
    request<{ circle_code: string; restaurants: GroupCompatibilityRestaurant[] }>(
      `/ml/group-compatibility/${encodeURIComponent(circleRef)}`
    ),
  getInsightsPulse: () => request<InsightsPulseResponse>("/insights/pulse"),
  submitResearch: (payload: ResearchSubmissionPayload) =>
    request<{ id: string; status: string }>("/research/responses", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  importResearchCsv: (csvText: string) =>
    request<{ imported_count: number }>("/research/import-csv", {
      method: "POST",
      body: JSON.stringify({ csv_text: csvText }),
    }),
  getResearchDashboard: () => request<ResearchDashboard>("/research/dashboard"),
};
