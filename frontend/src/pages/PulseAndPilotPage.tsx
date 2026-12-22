import React, { useEffect, useState } from "react";
import { Activity, Cpu, Info, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import type { Campus, DemandForecastResponse, InsightsPulseResponse } from "../types/swiggy";

interface PulseAndPilotPageProps {
  campuses: Campus[];
  selectedCampusId: string;
}

type ScenarioKey = "conservative" | "base" | "optimistic";

const SCENARIO_PARAMS: Record<
  ScenarioKey,
  { label: string; adoptionPct: number; avgGroupSize: number; circlesPerWeekPer100: number; note: string }
> = {
  conservative: {
    label: "Conservative",
    adoptionPct: 8,
    avgGroupSize: 3.5,
    circlesPerWeekPer100: 1.5,
    note: "Slow organic hostel adoption, lunch-only.",
  },
  base: {
    label: "Base Pilot",
    adoptionPct: 16,
    avgGroupSize: 4.5,
    circlesPerWeekPer100: 2.8,
    note: "Hostel + library lunch & exam-night windows.",
  },
  optimistic: {
    label: "Optimistic",
    adoptionPct: 26,
    avgGroupSize: 5.5,
    circlesPerWeekPer100: 4.2,
    note: "Campus ambassador + club meal integration.",
  },
};

export const PulseAndPilotPage: React.FC<PulseAndPilotPageProps> = ({
  campuses,
  selectedCampusId,
}) => {
  const [insights, setInsights] = useState<InsightsPulseResponse | null>(null);
  const [forecast, setForecast] = useState<DemandForecastResponse | null>(null);
  const [dayOfWeek, setDayOfWeek] = useState(2);
  const [mealType, setMealType] = useState("lunch");
  const [hasEvent, setHasEvent] = useState(false);
  const [scenario, setScenario] = useState<ScenarioKey>("base");

  useEffect(() => {
    api.getInsightsPulse().then(setInsights).catch(() => undefined);
  }, []);

  useEffect(() => {
    api
      .getDemandForecast({
        day_of_week: dayOfWeek,
        meal_type: mealType,
        campus_id: selectedCampusId,
        has_campus_event: hasEvent,
      })
      .then(setForecast)
      .catch(() => undefined);
  }, [dayOfWeek, mealType, selectedCampusId, hasEvent]);

  const campus = campuses.find((c) => c.id === selectedCampusId);
  const eligibleStudents = campus?.eligible_students ?? 10000;
  const sc = SCENARIO_PARAMS[scenario];
  const activeUsers = Math.round((eligibleStudents * sc.adoptionPct) / 100);
  const weeklyCircles = Math.round((activeUsers / 100) * sc.circlesPerWeekPer100);
  const monthlyOrdersConsolidated = Math.round(weeklyCircles * 4 * (sc.avgGroupSize - 1));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Campus Meal Pulse &amp; Pilot Intelligence
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {insights?.disclaimer ??
              "Actual metrics reflect live database state; scenario projections are assumption-driven simulations."}
          </p>
        </div>
        <span className="px-3 py-1 rounded-full bg-orange-50 text-[#EA580C] border border-orange-200 text-xs font-semibold">
          Actual DB + ML + Scenario Model
        </span>
      </div>

      {/* Actual Live Metrics (Screen I) */}
      {insights && (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
              Actual Live Application Metrics (Database)
            </h2>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5">
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="text-xs text-slate-500">Active Circles</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">
                {insights.actual_metrics.active_circles}
              </div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="text-xs text-slate-500">Total Participants</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">
                {insights.actual_metrics.total_participants}
              </div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="text-xs text-slate-500">Avg Group Size</div>
              <div className="text-2xl font-bold text-[#EA580C] mt-1">
                {insights.actual_metrics.avg_group_size}
              </div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="text-xs text-slate-500">Est. Order Consolidation</div>
              <div className="text-2xl font-bold text-emerald-700 mt-1">
                {insights.actual_metrics.estimated_order_consolidation_pct}%
              </div>
            </div>
          </div>
        </section>
      )}

      {/* ML Module A: Demand Forecast & Model Monitoring */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Cpu className="h-4 w-4 text-[#FC8019]" />
              ML Module A: Meal Demand Forecast
            </h2>
            {forecast?.is_preliminary && (
              <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
                Preliminary Estimate
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Day of Week</label>
              <select
                value={dayOfWeek}
                onChange={(e) => setDayOfWeek(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5"
              >
                <option value={0}>Monday</option>
                <option value={1}>Tuesday</option>
                <option value={2}>Wednesday</option>
                <option value={3}>Thursday</option>
                <option value={4}>Friday</option>
                <option value={5}>Saturday</option>
                <option value={6}>Sunday</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Meal Window</label>
              <select
                value={mealType}
                onChange={(e) => setMealType(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5"
              >
                <option value="breakfast">Breakfast</option>
                <option value="lunch">Lunch</option>
                <option value="snacks">Snacks</option>
                <option value="dinner">Dinner</option>
                <option value="late_night">Late Night</option>
              </select>
            </div>
            <label className="flex items-center gap-2 pt-5 font-medium text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={hasEvent}
                onChange={(e) => setHasEvent(e.target.checked)}
                className="accent-[#FC8019]"
              />
              Campus Event / Fest
            </label>
          </div>

          {forecast && (
            <div className="rounded-xl bg-orange-50/70 border border-orange-200 p-4 space-y-2">
              <div className="flex items-baseline justify-between">
                <span className="text-sm font-bold text-slate-900">
                  Expected Participants: ~{forecast.expected_participants}
                </span>
                <span className="text-xs font-bold uppercase px-2 py-0.5 rounded bg-white text-[#EA580C]">
                  {forecast.demand_category} demand
                </span>
              </div>
              <p className="text-xs text-slate-700">{forecast.explanation}</p>
              <div className="pt-2 border-t border-orange-200/70 grid grid-cols-3 gap-2 text-[11px] text-slate-600">
                <div>
                  <span className="block text-slate-400">Model</span>
                  <span className="font-semibold">{forecast.model_info.model_version}</span>
                </div>
                <div>
                  <span className="block text-slate-400">Baseline MAE</span>
                  <span className="font-semibold">{forecast.model_info.baseline_mae ?? "N/A"}</span>
                </div>
                <div>
                  <span className="block text-slate-400">RF Model MAE</span>
                  <span className="font-semibold text-emerald-700">
                    {forecast.model_info.model_mae ?? "N/A"}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Meal Window Demand Chart */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Activity className="h-4 w-4 text-[#FC8019]" />
            Live Meal-Window Demand Breakdown
          </h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={insights?.actual_metrics.meal_window_demand ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="window" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#FC8019" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* Interactive Pilot Economics Scenario Model */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-[#FC8019]" />
              Pilot Economics Simulator (Projected — Assumption-Driven)
            </h2>
            <p className="text-xs text-slate-500">
              Clearly separated from actual metrics. Models order consolidation on{" "}
              {campus?.name ?? "selected campus"} ({eligibleStudents.toLocaleString()} students).
            </p>
          </div>
          <div className="flex gap-1.5">
            {(Object.keys(SCENARIO_PARAMS) as ScenarioKey[]).map((key) => (
              <button
                key={key}
                type="button"
                onClick={() => setScenario(key)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                  scenario === key
                    ? "bg-[#FC8019] text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {SCENARIO_PARAMS[key].label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="text-xs text-slate-500">Projected Active Students</div>
            <div className="text-xl font-bold text-slate-900 mt-1">
              {activeUsers.toLocaleString()} ({sc.adoptionPct}%)
            </div>
          </div>
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="text-xs text-slate-500">Projected Weekly Circles</div>
            <div className="text-xl font-bold text-slate-900 mt-1">{weeklyCircles}</div>
          </div>
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="text-xs text-slate-500">Est. Monthly Individual Trips Saved</div>
            <div className="text-xl font-bold text-[#EA580C] mt-1">
              {monthlyOrdersConsolidated.toLocaleString()}
            </div>
          </div>
        </div>

        <div className="flex items-start gap-2 text-xs text-slate-500 bg-amber-50/60 border border-amber-200 rounded-xl p-3">
          <Info className="h-4 w-4 text-amber-700 shrink-0 mt-0.5" />
          <span>
            Assumption ({sc.label}): {sc.note} Avg group size {sc.avgGroupSize}. No Swiggy unit-margin
            figures are fabricated; operational savings depend on live courier batching.
          </span>
        </div>
      </section>
    </div>
  );
};
