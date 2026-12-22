import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  MapPin,
  Plus,
  QrCode,
  ShieldCheck,
  ShoppingBag,
  Trash2,
  Truck,
  Users,
  UtensilsCrossed,
} from "lucide-react";
import { api } from "../api/client";
import type {
  Campus,
  CircleDetail,
  CircleOrder,
  CouponInfo,
  GroupCompatibilityRestaurant,
  MealWindow,
  MenuItem,
  Restaurant,
} from "../types/swiggy";

interface CircleWorkspacePageProps {
  campus: Campus | undefined;
  mealWindows: MealWindow[];
  circles: CircleDetail[];
  selectedCircleCode: string | null;
  initialMode: "create" | "view";
  circleDraft: Record<string, unknown> | null;
  onSelectCircle: (code: string) => void;
  onCircleCreatedOrUpdated: (circle: CircleDetail) => void;
}

/** Deterministic SVG QR-like visual matrix from a circle code (no external CDN needed). */
const CircleQrVisual: React.FC<{ code: string }> = ({ code }) => {
  const cells: boolean[] = [];
  for (let i = 0; i < 49; i++) {
    const ch = code.charCodeAt(i % code.length) || 65;
    cells.push(((ch * (i + 7)) % 5) < 2);
  }
  return (
    <svg
      width="84"
      height="84"
      viewBox="0 0 7 7"
      role="img"
      aria-label={`QR code for circle ${code}`}
      className="rounded-lg border border-slate-200 bg-white p-1.5 shrink-0"
    >
      {cells.map((filled, idx) => {
        const x = idx % 7;
        const y = Math.floor(idx / 7);
        const isCorner = (x < 2 && y < 2) || (x > 4 && y < 2) || (x < 2 && y > 4);
        return (
          <rect
            key={idx}
            x={x}
            y={y}
            width={0.9}
            height={0.9}
            rx={0.15}
            fill={isCorner || filled ? "#0F172A" : "#F1F5F9"}
          />
        );
      })}
    </svg>
  );
};

export const CircleWorkspacePage: React.FC<CircleWorkspacePageProps> = ({
  campus,
  mealWindows,
  circles,
  selectedCircleCode,
  initialMode,
  circleDraft,
  onSelectCircle,
  onCircleCreatedOrUpdated,
}) => {
  const [mode, setMode] = useState<"create" | "view">(initialMode);
  const [circle, setCircle] = useState<CircleDetail | null>(null);
  const [order, setOrder] = useState<CircleOrder | null>(null);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [menuItems, setMenuItems] = useState<MenuItem[]>([]);
  const [coupons, setCoupons] = useState<CouponInfo[]>([]);
  const [compat, setCompat] = useState<GroupCompatibilityRestaurant[]>([]);
  const [activeParticipantId, setActiveParticipantId] = useState<string>("");
  const [couponInput, setCouponInput] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Create form state
  const [createName, setCreateName] = useState("1 PM Hostel Lunch Circle");
  const [hostName, setHostName] = useState("Aarav");
  const [hostHandle, setHostHandle] = useState("aarav_campus");
  const [pickupId, setPickupId] = useState(campus?.pickup_points[0]?.id ?? "");
  const [mealType, setMealType] = useState<"breakfast" | "lunch" | "snacks" | "dinner" | "late_night">("lunch");
  const [mealWindow, setMealWindow] = useState("1:00 PM Lunch Break (12:45 - 1:30 PM)");
  const [maxBudget, setMaxBudget] = useState(160);
  const [participantLimit, setParticipantLimit] = useState(8);
  const [hostDietary, setHostDietary] = useState<"veg" | "non_veg" | "any">("any");
  const [description, setDescription] = useState("Sharing lunch delivery to hostel gate.");

  // Join form state
  const [joinName, setJoinName] = useState("");
  const [joinHandle, setJoinHandle] = useState("");
  const [joinDietary, setJoinDietary] = useState<"veg" | "non_veg" | "any">("veg");
  const [joinBudget, setJoinBudget] = useState(150);

  // Checkout state
  const [confirmCheck, setConfirmCheck] = useState(false);
  const [paymentMethod, setPaymentMethod] = useState<"UPI" | "COD">("UPI");
  const [confirmedBy, setConfirmedBy] = useState("Host");
  const [roadmapStep, setRoadmapStep] = useState(0);

  useEffect(() => {
    setMode(initialMode);
  }, [initialMode]);

  useEffect(() => {
    if (campus?.pickup_points[0]?.id) {
      setPickupId(campus.pickup_points[0].id);
    }
  }, [campus]);

  useEffect(() => {
    if (circleDraft) {
      setMode("create");
      if (typeof circleDraft.name === "string") setCreateName(circleDraft.name);
      if (typeof circleDraft.max_individual_budget === "number") {
        setMaxBudget(circleDraft.max_individual_budget);
      }
      if (typeof circleDraft.participant_limit === "number") {
        setParticipantLimit(circleDraft.participant_limit);
      }
      if (
        circleDraft.meal_type === "breakfast" ||
        circleDraft.meal_type === "lunch" ||
        circleDraft.meal_type === "snacks" ||
        circleDraft.meal_type === "dinner" ||
        circleDraft.meal_type === "late_night"
      ) {
        setMealType(circleDraft.meal_type);
      }
    }
  }, [circleDraft]);

  const loadWorkspaceData = async (code: string, appliedCoupon?: string) => {
    setError(null);
    try {
      const [detail, disc, compRes, existingOrder] = await Promise.all([
        api.getCircle(code, appliedCoupon),
        api.getDiscovery(),
        api.getGroupCompatibility(code),
        api.getCircleOrder(code),
      ]);
      setCircle(detail);
      setRestaurants(disc.restaurants);
      setMenuItems(disc.menu_items);
      setCoupons(disc.coupons);
      setCompat(compRes.restaurants);
      setOrder(existingOrder);
      if (detail.participants.length > 0) {
        setActiveParticipantId((prev) =>
          detail.participants.some((p) => p.id === prev) ? prev : detail.participants[0].id
        );
        setConfirmedBy(detail.host_name);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load circle");
    }
  };

  useEffect(() => {
    if (mode === "view" && selectedCircleCode) {
      void loadWorkspaceData(selectedCircleCode, couponInput || undefined);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, selectedCircleCode]);

  const handleCreateCircle = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!campus) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.createCircle({
        name: createName,
        host_name: hostName,
        host_handle: hostHandle,
        campus_id: campus.id,
        pickup_point_id: pickupId || campus.pickup_points[0]?.id || "pp-iitb-h16",
        meal_type: mealType,
        meal_date: new Date().toISOString().slice(0, 10),
        meal_window: mealWindow,
        max_individual_budget: maxBudget,
        participant_limit: participantLimit,
        description,
        host_dietary_pref: hostDietary,
        host_cuisine_pref: "Any",
      });
      onCircleCreatedOrUpdated(created);
      onSelectCircle(created.circle_code);
      setMode("view");
      setNotice(`Created circle ${created.circle_code}! Share the invite code below.`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not create circle");
    } finally {
      setBusy(false);
    }
  };

  const handleJoin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!circle) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await api.joinCircle(circle.circle_code, {
        display_name: joinName.trim(),
        student_handle: joinHandle.trim().toLowerCase().replace(/\s+/g, "_"),
        dietary_pref: joinDietary,
        budget_limit: joinBudget,
        cuisine_pref: "Any",
      });
      setCircle(updated);
      onCircleCreatedOrUpdated(updated);
      setJoinName("");
      setJoinHandle("");
      setNotice("Joined circle successfully!");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not join circle");
    } finally {
      setBusy(false);
    }
  };

  const handleAddItem = async (itemId: string) => {
    if (!circle || !activeParticipantId) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await api.addSelection(circle.circle_code, {
        participant_id: activeParticipantId,
        menu_item_id: itemId,
        quantity: 1,
      });
      setCircle(updated);
      onCircleCreatedOrUpdated(updated);
      setNotice("Added dish to shared circle cart.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not add item");
    } finally {
      setBusy(false);
    }
  };

  const handleRemoveSelection = async (selId: string) => {
    if (!circle) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await api.removeSelection(circle.circle_code, selId);
      setCircle(updated);
      onCircleCreatedOrUpdated(updated);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not remove item");
    } finally {
      setBusy(false);
    }
  };

  const handleCheckout = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!circle) return;
    setBusy(true);
    setError(null);
    try {
      const placed = await api.checkoutCircle(circle.circle_code, {
        confirmed_by: confirmedBy,
        explicit_confirmation: confirmCheck,
        coupon_code: couponInput || undefined,
        payment_method: paymentMethod,
      });
      setOrder(placed);
      await loadWorkspaceData(circle.circle_code, couponInput || undefined);
      setNotice("Simulated circle order confirmed!");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Checkout failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white rounded-2xl border border-slate-200 p-4">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setMode("view")}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold ${
              mode === "view"
                ? "bg-[#FC8019] text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            Circle Cart &amp; Checkout
          </button>
          <button
            type="button"
            onClick={() => setMode("create")}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold ${
              mode === "create"
                ? "bg-[#FC8019] text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            + Create New Circle
          </button>
        </div>

        {mode === "view" && circles.length > 0 && (
          <div className="flex items-center gap-2">
            <label htmlFor="workspace-circle-select" className="text-xs font-medium text-slate-600">
              Active Circle:
            </label>
            <select
              id="workspace-circle-select"
              value={selectedCircleCode ?? ""}
              onChange={(e) => onSelectCircle(e.target.value)}
              className="text-xs rounded-lg border border-slate-200 px-2.5 py-1.5 font-semibold text-slate-800"
            >
              {circles.map((c) => (
                <option key={c.id} value={c.circle_code}>
                  {c.circle_code} — {c.name}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {error && (
        <div className="flex items-center gap-2 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="flex items-center gap-2 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* CREATE CIRCLE VIEW (Screen B) */}
      {mode === "create" && (
        <form
          onSubmit={handleCreateCircle}
          className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 space-y-5 max-w-3xl"
        >
          <div>
            <h1 className="text-xl font-bold text-slate-900">Create a Campus Meal Circle</h1>
            <p className="text-xs text-slate-500 mt-1">
              Set a meal window, campus pickup point, and per-student budget cap.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Circle Name</label>
              <input
                required
                type="text"
                value={createName}
                onChange={(e) => setCreateName(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Meal Type</label>
              <select
                value={mealType}
                onChange={(e) => setMealType(e.target.value as typeof mealType)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option value="breakfast">Breakfast</option>
                <option value="lunch">Lunch</option>
                <option value="snacks">Snacks</option>
                <option value="dinner">Dinner</option>
                <option value="late_night">Late Night</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Host Name</label>
              <input
                required
                type="text"
                value={hostName}
                onChange={(e) => setHostName(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Host Handle</label>
              <input
                required
                type="text"
                value={hostHandle}
                onChange={(e) => setHostHandle(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Meal Window</label>
              <select
                value={mealWindow}
                onChange={(e) => setMealWindow(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                {mealWindows.map((mw) => (
                  <option key={mw.id} value={mw.label}>
                    {mw.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Campus Pickup Point
              </label>
              <select
                value={pickupId}
                onChange={(e) => setPickupId(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                {campus?.pickup_points.map((pp) => (
                  <option key={pp.id} value={pp.id}>
                    {pp.name} ({pp.landmark})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Max Individual Budget (₹)
              </label>
              <input
                type="number"
                min={40}
                max={1000}
                value={maxBudget}
                onChange={(e) => setMaxBudget(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Participant Limit
              </label>
              <input
                type="number"
                min={2}
                max={25}
                value={participantLimit}
                onChange={(e) => setParticipantLimit(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Host Dietary Preference
              </label>
              <select
                value={hostDietary}
                onChange={(e) => setHostDietary(e.target.value as typeof hostDietary)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option value="any">Any</option>
                <option value="veg">Vegetarian Only</option>
                <option value="non_veg">Non-Veg</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Description</label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={busy}
            className="px-5 py-2.5 rounded-xl bg-[#FC8019] hover:bg-[#EA580C] text-white text-sm font-semibold"
          >
            {busy ? "Creating..." : "Create Circle & Generate Invite"}
          </button>
        </form>
      )}

      {/* WORKSPACE VIEW (Screens C, E, F, G, H) */}
      {mode === "view" && circle && (
        <div className="space-y-6">
          {/* Header + Invite + QR + Group Progress */}
          <section className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
            <div className="space-y-2 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="px-2.5 py-0.5 rounded-full bg-orange-100 text-[#EA580C] text-xs font-bold">
                  {circle.circle_code}
                </span>
                <span className="px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 text-xs font-medium capitalize">
                  Status: {circle.status}
                </span>
                {circle.cart.restaurant_name && (
                  <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-xs font-medium">
                    Locked Restaurant: {circle.cart.restaurant_name}
                  </span>
                )}
              </div>
              <h1 className="text-xl font-bold text-slate-900">{circle.name}</h1>
              <p className="text-xs text-slate-500">
                Hosted by {circle.host_name} · {circle.meal_window} · Max ₹
                {circle.max_individual_budget}/student
              </p>

              {/* Progress Bar (Screen F) */}
              <div className="pt-2 max-w-md space-y-1">
                <div className="flex justify-between text-xs text-slate-600">
                  <span>
                    Progress: {circle.participants_selected_count}/{circle.participants_count} selected
                    meals (cap {circle.participant_limit})
                  </span>
                  <span className="font-semibold text-[#EA580C]">{circle.target_progress_pct}%</span>
                </div>
                <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className="h-full bg-[#FC8019] transition-all"
                    style={{ width: `${circle.target_progress_pct}%` }}
                  />
                </div>
              </div>
            </div>

            <div className="flex items-center gap-4 bg-slate-50 rounded-xl border border-slate-200 p-3.5">
              <CircleQrVisual code={circle.circle_code} />
              <div className="space-y-1.5 text-xs">
                <div className="font-semibold text-slate-800 flex items-center gap-1">
                  <QrCode className="h-3.5 w-3.5 text-[#FC8019]" />
                  Invite Friends
                </div>
                <div className="font-mono text-slate-600 text-[11px]">{circle.invite_link}</div>
                <button
                  type="button"
                  onClick={() => {
                    void navigator.clipboard?.writeText(circle.circle_code);
                    setNotice(`Copied circle code ${circle.circle_code}`);
                  }}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white border border-slate-200 hover:border-[#FC8019] text-slate-700 font-medium"
                >
                  <Copy className="h-3 w-3" />
                  Copy Code
                </button>
              </div>
            </div>
          </section>

          {/* Order Delivery Roadmap if Placed (Screen H) */}
          {order && (() => {
            const pickupPoint = campus?.pickup_points.find((p) => p.id === circle.pickup_point_id);
            const steps = [
              {
                title: "Circle Confirmed",
                subtitle: `${circle.participants_selected_count} meals locked`,
                icon: CheckCircle2,
              },
              {
                title: "Kitchen Preparing",
                subtitle: circle.cart.restaurant_name ?? "Restaurant kitchen",
                icon: UtensilsCrossed,
              },
              {
                title: "Rider En Route",
                subtitle: "1 consolidated campus trip",
                icon: Truck,
              },
              {
                title: "At Campus Pickup Hub",
                subtitle: pickupPoint?.name ?? "Designated campus gate",
                icon: MapPin,
              },
            ];
            return (
              <section
                aria-label="Order Delivery Roadmap"
                className="rounded-2xl border border-emerald-200 bg-white p-5 sm:p-6 space-y-5 shadow-sm"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="inline-flex h-2.5 w-2.5 rounded-full bg-emerald-500" />
                      <h2 className="text-base font-bold text-slate-900">
                        Order Delivery Roadmap — {steps[roadmapStep].title}
                      </h2>
                    </div>
                    <p className="text-xs text-slate-500 mt-1">
                      Order #{order.id.slice(0, 8)} · ₹{order.total_payable_inr.toFixed(2)} via{" "}
                      {order.payment_method} · Confirmed by {order.confirmed_by}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
                      {order.is_simulated ? "Simulated Tracking" : "Live Swiggy Order"}
                    </span>
                    {order.is_simulated && (
                      <button
                        type="button"
                        onClick={() => setRoadmapStep((prev) => (prev + 1) % steps.length)}
                        className="px-3 py-1.5 rounded-lg bg-orange-50 hover:bg-[#FC8019] text-[#EA580C] hover:text-white border border-orange-200 text-xs font-semibold transition-colors"
                      >
                        {roadmapStep === steps.length - 1 ? "Reset Stage" : "Advance Stage →"}
                      </button>
                    )}
                  </div>
                </div>

                {/* 4-Step Visual Roadmap */}
                <div className="relative grid grid-cols-1 sm:grid-cols-4 gap-4 pt-1">
                  {steps.map((st, idx) => {
                    const Icon = st.icon;
                    const isDone = idx <= roadmapStep;
                    const isCurrent = idx === roadmapStep;
                    return (
                      <div key={st.title} className="relative flex sm:flex-col items-start sm:items-center gap-3 sm:gap-2 text-left sm:text-center">
                        {idx < steps.length - 1 && (
                          <div
                            aria-hidden="true"
                            className={`hidden sm:block absolute top-5 left-[calc(50%+22px)] w-[calc(100%-44px)] h-0.5 ${
                              idx < roadmapStep ? "bg-[#FC8019]" : "bg-slate-200"
                            }`}
                          />
                        )}
                        <div
                          className={`relative z-10 h-10 w-10 rounded-full flex items-center justify-center border-2 shrink-0 transition-colors ${
                            isCurrent
                              ? "bg-[#FC8019] border-[#FC8019] text-white shadow-sm"
                              : isDone
                                ? "bg-emerald-50 border-emerald-500 text-emerald-700"
                                : "bg-slate-50 border-slate-200 text-slate-400"
                          }`}
                        >
                          <Icon className="h-4 w-4" />
                        </div>
                        <div className="space-y-0.5">
                          <div
                            className={`text-xs font-bold ${
                              isDone ? "text-slate-900" : "text-slate-400"
                            }`}
                          >
                            {idx + 1}. {st.title}
                          </div>
                          <div className="text-[11px] text-slate-500">{st.subtitle}</div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {pickupPoint && (
                  <div className="rounded-xl bg-slate-50 border border-slate-200/80 px-4 py-2.5 text-xs text-slate-600 flex flex-wrap items-center justify-between gap-2">
                    <span>
                      <strong className="text-slate-800">Pickup Hub:</strong> {pickupPoint.name} (
                      {pickupPoint.landmark})
                    </span>
                    <span className="text-[11px] text-slate-500">{pickupPoint.access_note}</span>
                  </div>
                )}
              </section>
            );
          })()}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left 2 cols: Join + Menu Picker + Group Compatibility */}
            <div className="lg:col-span-2 space-y-6">
              {/* Join Form */}
              <form
                onSubmit={handleJoin}
                className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3"
              >
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                    <Users className="h-4 w-4 text-[#FC8019]" />
                    Join This Circle ({circle.participants_count}/{circle.participant_limit})
                  </h2>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-5 gap-2.5 text-xs">
                  <input
                    required
                    type="text"
                    placeholder="Your Name"
                    value={joinName}
                    onChange={(e) => setJoinName(e.target.value)}
                    className="rounded-lg border border-slate-200 px-2.5 py-2"
                  />
                  <input
                    required
                    type="text"
                    placeholder="Handle (e.g. diya_b)"
                    value={joinHandle}
                    onChange={(e) => setJoinHandle(e.target.value)}
                    className="rounded-lg border border-slate-200 px-2.5 py-2"
                  />
                  <select
                    value={joinDietary}
                    onChange={(e) => setJoinDietary(e.target.value as typeof joinDietary)}
                    className="rounded-lg border border-slate-200 px-2.5 py-2"
                  >
                    <option value="veg">Veg Only</option>
                    <option value="any">Any</option>
                    <option value="non_veg">Non-Veg</option>
                  </select>
                  <input
                    type="number"
                    min={40}
                    max={1000}
                    value={joinBudget}
                    onChange={(e) => setJoinBudget(Number(e.target.value))}
                    className="rounded-lg border border-slate-200 px-2.5 py-2"
                    aria-label="Join budget limit"
                  />
                  <button
                    type="submit"
                    disabled={busy || circle.status !== "open"}
                    className="rounded-lg bg-slate-900 hover:bg-slate-800 disabled:opacity-50 text-white font-semibold px-3 py-2"
                  >
                    Join Circle
                  </button>
                </div>
              </form>

              {/* Group Compatibility ML */}
              <div className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
                <h2 className="text-sm font-bold text-slate-900">
                  ML Group Compatibility Ranking (Single-Restaurant Match)
                </h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {compat.slice(0, 4).map((c) => (
                    <div
                      key={c.restaurant_id}
                      className="p-3 rounded-xl border border-slate-200 text-xs space-y-1 bg-[#FFFDF9]"
                    >
                      <div className="flex items-center justify-between font-semibold">
                        <span>{c.restaurant_name}</span>
                        <span className="text-[#EA580C]">{c.compatibility_score}% fit</span>
                      </div>
                      <p className="text-slate-500">
                        {c.dietary_safe ? "Dietary safe" : "Dietary conflict"} · {c.budget_fit_pct}% budget fit · {c.eligible_item_count} items
                      </p>
                      {c.unmet_preferences.length > 0 && (
                        <p className="text-[11px] text-amber-700 truncate" title={c.unmet_preferences.join("; ")}>
                          {c.unmet_preferences[0]}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Shared Menu Picker */}
              <div className="bg-white rounded-2xl border border-slate-200 p-4 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                  <div>
                    <h2 className="text-sm font-bold text-slate-900">Add Dishes for Participant</h2>
                    <p className="text-xs text-slate-500">
                      Swiggy carts lock to one restaurant once the first dish is added.
                    </p>
                  </div>
                  <select
                    aria-label="Select participant adding food"
                    value={activeParticipantId}
                    onChange={(e) => setActiveParticipantId(e.target.value)}
                    className="text-xs rounded-lg border border-slate-200 px-3 py-1.5 font-semibold"
                  >
                    {circle.participants.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.display_name} ({p.dietary_pref}, ₹{p.budget_limit})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {menuItems
                    .filter(
                      (m) => !circle.restaurant_id || m.restaurant_id === circle.restaurant_id
                    )
                    .map((item) => {
                      const restName =
                        restaurants.find((r) => r.id === item.restaurant_id)?.name ?? "";
                      return (
                        <div
                          key={item.id}
                          className="p-3 rounded-xl border border-slate-200 flex items-center justify-between gap-2 text-xs"
                        >
                          <div>
                            <div className="font-semibold text-slate-900">
                              {item.is_veg ? "🟢" : "🔴"} {item.name}
                            </div>
                            <div className="text-slate-500">
                              {restName} · ₹{item.price_inr}
                            </div>
                          </div>
                          <button
                            type="button"
                            disabled={busy || circle.status !== "open"}
                            onClick={() => void handleAddItem(item.id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-orange-50 hover:bg-[#FC8019] text-[#EA580C] hover:text-white font-semibold shrink-0 transition-colors disabled:opacity-40"
                          >
                            <Plus className="h-3.5 w-3.5" />
                            Add
                          </button>
                        </div>
                      );
                    })}
                </div>
              </div>
            </div>

            {/* Right Col: Shared Cart, Bill Split & Explicit Checkout (Screens E & G) */}
            <aside className="space-y-4">
              <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                    <ShoppingBag className="h-4 w-4 text-[#FC8019]" />
                    Shared Circle Cart
                  </h2>
                  <span className="text-xs text-slate-500">{circle.selections.length} items</span>
                </div>

                {circle.selections.length === 0 ? (
                  <p className="text-xs text-slate-500 py-4 text-center">
                    No dishes added yet. Pick items from the menu!
                  </p>
                ) : (
                  <ul className="space-y-2 max-h-56 overflow-y-auto">
                    {circle.selections.map((s) => {
                      const owner = circle.participants.find((p) => p.id === s.participant_id);
                      return (
                        <li
                          key={s.id}
                          className="flex items-center justify-between text-xs p-2 rounded-lg bg-slate-50"
                        >
                          <div>
                            <div className="font-semibold text-slate-800">
                              {s.item_name} × {s.quantity}
                            </div>
                            <div className="text-slate-500">
                              For {owner?.display_name ?? "Student"} · ₹
                              {(s.unit_price_inr * s.quantity).toFixed(0)}
                            </div>
                          </div>
                          {circle.status === "open" && (
                            <button
                              type="button"
                              aria-label={`Remove ${s.item_name}`}
                              onClick={() => void handleRemoveSelection(s.id)}
                              className="p-1 text-slate-400 hover:text-rose-600"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          )}
                        </li>
                      );
                    })}
                  </ul>
                )}

                {/* Coupon */}
                <div className="flex gap-2">
                  <select
                    aria-label="Apply simulated coupon"
                    value={couponInput}
                    onChange={(e) => {
                      setCouponInput(e.target.value);
                      void loadWorkspaceData(circle.circle_code, e.target.value || undefined);
                    }}
                    className="flex-1 text-xs rounded-lg border border-slate-200 px-2.5 py-1.5"
                  >
                    <option value="">No Coupon</option>
                    {coupons.map((cp) => (
                      <option key={cp.code} value={cp.code}>
                        {cp.code} (Save ₹{cp.discount_inr} on ₹{cp.min_subtotal}+)
                      </option>
                    ))}
                  </select>
                </div>

                {/* Totals */}
                <div className="border-t border-slate-200 pt-3 space-y-1.5 text-xs">
                  <div className="flex justify-between text-slate-600">
                    <span>Items Subtotal</span>
                    <span>₹{circle.cart.subtotal_inr.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-slate-600">
                    <span>GST (5%)</span>
                    <span>₹{circle.cart.taxes_inr.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-slate-600">
                    <span>Shared Delivery Fee</span>
                    <span>₹{circle.cart.delivery_fee_inr.toFixed(2)}</span>
                  </div>
                  {circle.cart.discount_inr > 0 && (
                    <div className="flex justify-between text-emerald-700 font-medium">
                      <span>Coupon Discount ({circle.cart.coupon_code})</span>
                      <span>-₹{circle.cart.discount_inr.toFixed(2)}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-sm font-bold text-slate-900 pt-1 border-t border-slate-100">
                    <span>Group Total Payable</span>
                    <span>₹{circle.cart.total_payable_inr.toFixed(2)}</span>
                  </div>
                </div>

                {/* Per-Participant Split */}
                {circle.cart.participant_bills.length > 0 && (
                  <div className="border-t border-slate-200 pt-3 space-y-2">
                    <div className="text-xs font-bold text-slate-800">Individual Split</div>
                    {circle.cart.participant_bills.map((b) => (
                      <div key={b.participant_id} className="flex justify-between text-xs">
                        <span className="text-slate-700">{b.display_name}</span>
                        <span
                          className={`font-semibold ${
                            b.within_budget ? "text-slate-900" : "text-rose-600"
                          }`}
                        >
                          ₹{b.payable_inr.toFixed(2)}
                        </span>
                      </div>
                    ))}
                  </div>
                )}

                {/* Explicit Checkout Confirmation (Screen G) */}
                {circle.status === "open" && circle.selections.length > 0 && (
                  <form
                    onSubmit={handleCheckout}
                    className="border-t border-slate-200 pt-4 space-y-3"
                  >
                    <div className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
                      <ShieldCheck className="h-4 w-4 text-[#FC8019]" />
                      Explicit Checkout Confirmation
                    </div>

                    <select
                      aria-label="Payment method"
                      value={paymentMethod}
                      onChange={(e) => setPaymentMethod(e.target.value as "UPI" | "COD")}
                      className="w-full text-xs rounded-lg border border-slate-200 px-2.5 py-2"
                    >
                      <option value="UPI">UPI (Recommended)</option>
                      <option value="COD" disabled={!circle.cart.cod_eligible}>
                        Cash on Delivery {circle.cart.cod_eligible ? "" : "(Disabled > ₹1000)"}
                      </option>
                    </select>

                    <label className="flex items-start gap-2 text-xs text-slate-700 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={confirmCheck}
                        onChange={(e) => setConfirmCheck(e.target.checked)}
                        className="mt-0.5 accent-[#FC8019]"
                      />
                      <span>
                        I explicitly confirm this simulated circle order (no live Swiggy payment is
                        charged).
                      </span>
                    </label>

                    <button
                      type="submit"
                      disabled={busy || !confirmCheck}
                      className="w-full py-2.5 rounded-xl bg-[#FC8019] hover:bg-[#EA580C] disabled:opacity-40 text-white text-xs font-bold"
                    >
                      Confirm &amp; Place Circle Order
                    </button>
                  </form>
                )}
              </div>
            </aside>
          </div>
        </div>
      )}
    </div>
  );
};
