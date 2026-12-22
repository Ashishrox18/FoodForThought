import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  Clock,
  Filter,
  Leaf,
  PlusCircle,
  Search,
  Sparkles,
  Tag,
  Users,
} from "lucide-react";
import { api } from "../api/client";
import type {
  Campus,
  CircleDetail,
  DiscoveryResponse,
  MealWindow,
  MLRecommendedItem,
} from "../types/swiggy";

interface HomeDiscoveryPageProps {
  campus: Campus | undefined;
  circles: CircleDetail[];
  mealWindows: MealWindow[];
  onOpenCreateCircle: () => void;
  onOpenCircle: (circleCode: string) => void;
  onJoinByCode: (code: string) => void;
  onOpenCircleMate: () => void;
}

export const HomeDiscoveryPage: React.FC<HomeDiscoveryPageProps> = ({
  campus,
  circles,
  mealWindows,
  onOpenCreateCircle,
  onOpenCircle,
  onJoinByCode,
  onOpenCircleMate,
}) => {
  const [discovery, setDiscovery] = useState<DiscoveryResponse | null>(null);
  const [mlPicks, setMlPicks] = useState<MLRecommendedItem[]>([]);
  const [cuisineFilter, setCuisineFilter] = useState("All");
  const [maxBudget, setMaxBudget] = useState(180);
  const [vegOnly, setVegOnly] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [joinCodeInput, setJoinCodeInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    Promise.all([
      api.getDiscovery({
        cuisine: cuisineFilter,
        max_budget: maxBudget,
        query: searchQuery.trim() || undefined,
        veg_only: vegOnly,
      }),
      api.getMlRecommendations({
        max_budget: maxBudget,
        dietary_pref: vegOnly ? "veg" : "any",
        cuisine: cuisineFilter,
        meal_type: "lunch",
      }),
    ])
      .then(([disc, recs]) => {
        if (!active) return;
        setDiscovery(disc);
        setMlPicks(recs.items.slice(0, 4));
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load discovery data");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [cuisineFilter, maxBudget, vegOnly, searchQuery]);

  const handleJoinSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = joinCodeInput.trim().toUpperCase();
    if (cleaned) {
      onJoinByCode(cleaned);
    }
  };

  return (
    <div className="space-y-6">
      {/* Hero / Student Context */}
      <section className="rounded-2xl bg-gradient-to-br from-orange-50 via-white to-amber-50/70 border border-orange-200/70 p-5 sm:p-6">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-white border border-orange-200 text-xs font-medium text-[#EA580C]">
              <Clock className="h-3.5 w-3.5" />
              <span>{campus ? `${campus.name} · ${campus.city}` : "Campus Food Hub"}</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
              Coordinate campus meals, split delivery fees fairly
            </h1>
            <p className="text-sm sm:text-base text-slate-600">
              Join an active meal circle for your next class break or hostel dinner, or ask
              CircleMate to match your group&apos;s budget and dietary needs.
            </p>
            <div className="pt-2 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={onOpenCreateCircle}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#FC8019] hover:bg-[#EA580C] text-white text-sm font-semibold shadow-sm transition-colors"
              >
                <PlusCircle className="h-4 w-4" />
                Create Meal Circle
              </button>
              <button
                type="button"
                onClick={onOpenCircleMate}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white hover:bg-orange-50 text-slate-800 border border-slate-200 text-sm font-semibold transition-colors"
              >
                <Sparkles className="h-4 w-4 text-[#FC8019]" />
                Ask CircleMate AI
              </button>
            </div>
          </div>

          {/* Quick Join by Code */}
          <form
            onSubmit={handleJoinSubmit}
            className="bg-white rounded-xl border border-slate-200 p-4 w-full lg:w-80 shrink-0 space-y-2.5 shadow-sm"
          >
            <label htmlFor="quick-join-code" className="block text-xs font-semibold text-slate-700">
              Have a Circle Code?
            </label>
            <div className="flex gap-2">
              <input
                id="quick-join-code"
                type="text"
                value={joinCodeInput}
                onChange={(e) => setJoinCodeInput(e.target.value)}
                placeholder="e.g. IITB-LUNCH1"
                className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm uppercase placeholder:normal-case focus:border-[#FC8019]"
              />
              <button
                type="submit"
                className="px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold"
              >
                Join
              </button>
            </div>
            <p className="text-[11px] text-slate-500">
              Or pick an active circle below to inspect its cart and join.
            </p>
          </form>
        </div>
      </section>

      {/* Active Circles & Upcoming Meal Windows */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/90 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Active Campus Circles</h2>
              <p className="text-xs text-slate-500">
                Single-restaurant group carts scoped to campus pickup points
              </p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-orange-50 text-[#EA580C]">
              {circles.length} Active
            </span>
          </div>

          {circles.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
              No circles yet on this campus. Create the first meal circle for your hostel or batch!
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              {circles.map((c) => (
                <div
                  key={c.id}
                  className="rounded-xl border border-slate-200 p-4 hover:border-[#FC8019] transition-colors flex flex-col justify-between gap-3"
                >
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-orange-50 text-[#EA580C]">
                        {c.circle_code}
                      </span>
                      <span className="text-[11px] font-medium text-slate-500 capitalize">
                        {c.status}
                      </span>
                    </div>
                    <h3 className="font-semibold text-slate-900 text-sm line-clamp-1">{c.name}</h3>
                    <p className="text-xs text-slate-500">
                      {c.meal_window} · Max ₹{c.max_individual_budget}/student
                    </p>
                    {c.cart.restaurant_name && (
                      <p className="text-xs font-medium text-slate-700">
                        Restaurant: {c.cart.restaurant_name}
                      </p>
                    )}
                  </div>

                  <div className="space-y-2 pt-2 border-t border-slate-100">
                    <div className="flex items-center justify-between text-xs text-slate-600">
                      <span className="inline-flex items-center gap-1">
                        <Users className="h-3.5 w-3.5 text-slate-400" />
                        {c.participants_count}/{c.participant_limit} joined
                      </span>
                      <span className="font-semibold text-slate-900">
                        Cart ₹{c.cart.subtotal_inr.toFixed(0)}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => onOpenCircle(c.circle_code)}
                      className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-orange-50 hover:bg-[#FC8019] text-[#EA580C] hover:text-white text-xs font-semibold transition-colors"
                    >
                      Open Circle Workspace
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Upcoming Meal Windows & Simulated Coupons */}
        <aside className="space-y-4">
          <div className="bg-white rounded-2xl border border-slate-200/90 p-5 space-y-3">
            <h2 className="text-base font-bold text-slate-900">Upcoming Meal Windows</h2>
            <ul className="space-y-2">
              {mealWindows.map((mw) => (
                <li
                  key={mw.id}
                  className="flex items-center justify-between text-xs p-2.5 rounded-lg bg-slate-50 border border-slate-100"
                >
                  <span className="font-medium text-slate-800">{mw.label}</span>
                  <span className="text-slate-500 uppercase text-[10px] font-semibold">
                    {mw.meal_type.replace("_", " ")}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          {discovery && discovery.coupons.length > 0 && (
            <div className="bg-white rounded-2xl border border-slate-200/90 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900">Available Offers</h2>
                <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">
                  Simulated
                </span>
              </div>
              <div className="space-y-2">
                {discovery.coupons.map((cp) => (
                  <div
                    key={cp.code}
                    className="p-3 rounded-xl bg-orange-50/60 border border-orange-200/70 text-xs space-y-1"
                  >
                    <div className="flex items-center gap-1.5 font-bold text-[#EA580C]">
                      <Tag className="h-3.5 w-3.5" />
                      <span>{cp.code}</span>
                    </div>
                    <p className="text-slate-700">{cp.description}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </aside>
      </div>

      {/* ML Personalized Affordable Meal Picks */}
      <section className="bg-white rounded-2xl border border-slate-200/90 p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 className="text-lg font-bold text-slate-900">
              ML-Ranked Affordable Meals (Under ₹{maxBudget})
            </h2>
            <p className="text-xs text-slate-500">
              Ranked deterministically by budget headroom, dietary rules, filling score, and rating
            </p>
          </div>
          <span className="text-xs font-medium text-slate-500">
            Custom ML Module B · Hard dietary filters enforced
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
          {mlPicks.map((item) => (
            <div
              key={item.menu_item_id}
              className="rounded-xl border border-slate-200 p-3.5 flex flex-col justify-between gap-2 bg-[#FFFDF9]"
            >
              <div className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span
                    className={`inline-flex items-center gap-1 font-semibold ${
                      item.is_veg ? "text-emerald-700" : "text-rose-700"
                    }`}
                  >
                    <Leaf className="h-3 w-3" />
                    {item.is_veg ? "Veg" : "Non-Veg"}
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-orange-100 text-[#EA580C] font-bold text-[11px]">
                    Score {item.score}
                  </span>
                </div>
                <h3 className="font-semibold text-sm text-slate-900">{item.name}</h3>
                <p className="text-xs text-slate-500">{item.restaurant_name}</p>
              </div>
              <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
                <span className="font-bold text-slate-900 text-sm">₹{item.price_inr}</span>
                <span className="text-[11px] text-slate-500 truncate max-w-[160px]" title={item.explanation}>
                  {item.explanation}
                </span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Swiggy MCP Restaurant & Menu Discovery */}
      <section className="bg-white rounded-2xl border border-slate-200/90 p-5 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Swiggy Food Discovery</h2>
            <p className="text-xs text-slate-500">
              {discovery?.disclaimer ?? "Loading catalog..."}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="h-3.5 w-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search dishes..."
                aria-label="Search dishes"
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 text-xs focus:border-[#FC8019]"
              />
            </div>

            <div className="inline-flex items-center gap-1.5 text-xs border border-slate-200 rounded-lg px-2.5 py-1.5">
              <Filter className="h-3.5 w-3.5 text-slate-400" />
              <select
                aria-label="Filter by cuisine"
                value={cuisineFilter}
                onChange={(e) => setCuisineFilter(e.target.value)}
                className="bg-transparent text-slate-700 font-medium focus:outline-none"
              >
                <option value="All">All Cuisines</option>
                <option value="North Indian">North Indian</option>
                <option value="South Indian">South Indian</option>
                <option value="Healthy">Healthy</option>
                <option value="Fast Food">Fast Food</option>
                <option value="Chinese">Chinese</option>
              </select>
            </div>

            <label className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-700 px-2.5 py-1.5 rounded-lg border border-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={vegOnly}
                onChange={(e) => setVegOnly(e.target.checked)}
                className="accent-[#FC8019]"
              />
              Veg Only
            </label>

            <label className="inline-flex items-center gap-2 text-xs text-slate-700 px-2.5 py-1.5 rounded-lg border border-slate-200">
              <span>Max ₹{maxBudget}</span>
              <input
                type="range"
                min={60}
                max={300}
                step={10}
                value={maxBudget}
                onChange={(e) => setMaxBudget(Number(e.target.value))}
                className="w-20 accent-[#FC8019]"
              />
            </label>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800">
            {error}
          </div>
        )}

        {loading ? (
          <div className="py-8 text-center text-sm text-slate-500">Loading campus restaurants...</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {discovery?.restaurants.map((rest) => {
              const restItems = discovery.menu_items.filter((m) => m.restaurant_id === rest.id);
              return (
                <div
                  key={rest.id}
                  className="rounded-xl border border-slate-200 p-4 flex flex-col justify-between gap-3"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="font-bold text-slate-900 text-sm">{rest.name}</h3>
                        <p className="text-xs text-slate-500">
                          {rest.cuisine} · {rest.delivery_mins} mins · {rest.distance_km} km
                        </p>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 text-xs font-bold">
                        ★ {rest.rating.toFixed(1)}
                      </span>
                    </div>

                    <ul className="mt-3 space-y-1.5">
                      {restItems.length === 0 ? (
                        <li className="text-xs text-slate-400 italic">
                          No dishes match current filter
                        </li>
                      ) : (
                        restItems.slice(0, 3).map((m) => (
                          <li
                            key={m.id}
                            className="flex items-center justify-between text-xs py-1 border-b border-slate-100 last:border-0"
                          >
                            <span className="text-slate-700 truncate pr-2">
                              {m.is_veg ? "🟢" : "🔴"} {m.name}
                            </span>
                            <span className="font-semibold text-slate-900 shrink-0">
                              ₹{m.price_inr}
                            </span>
                          </li>
                        ))
                      )}
                    </ul>
                  </div>

                  <button
                    type="button"
                    onClick={onOpenCreateCircle}
                    className="w-full py-2 rounded-lg border border-orange-200 text-[#EA580C] hover:bg-orange-50 text-xs font-semibold transition-colors"
                  >
                    Start Circle with {rest.name}
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
};
