import React, { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, ClipboardList, Download, Upload } from "lucide-react";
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
import type { ResearchDashboard, ResearchSubmissionPayload } from "../types/swiggy";

export const ResearchPage: React.FC = () => {
  const [dashboard, setDashboard] = useState<ResearchDashboard | null>(null);
  const [csvText, setCsvText] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [form, setForm] = useState<ResearchSubmissionPayload>({
    campus_name: "IIT Bombay",
    year_of_study: "3rd Year UG",
    consent_given: false,
    contact_optional: "",
    ordering_frequency: "3-5 times/week",
    typical_budget_inr: 150,
    individual_vs_group: "Mostly Individual",
    main_frustration: "High delivery fees on small orders",
    interest_in_circles: "High",
    preferred_incentive: "Shared delivery fee split",
    preferred_meal_timing: "1:00 PM Lunch",
    pickup_vs_delivery: "Hostel Gate Pickup",
    preferred_cuisine: "North Indian",
    willingness_shared_ordering: 4,
  });

  const loadDashboard = () => {
    api.getResearchDashboard().then(setDashboard).catch(() => undefined);
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await api.submitResearch(form);
      setNotice("Student research response recorded.");
      setForm((prev) => ({ ...prev, consent_given: false }));
      loadDashboard();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to submit response");
    } finally {
      setBusy(false);
    }
  };

  const handleCsvImport = async () => {
    if (!csvText.trim()) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.importResearchCsv(csvText);
      setNotice(`Imported ${res.imported_count} consented responses from CSV.`);
      setCsvText("");
      loadDashboard();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "CSV import failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Validation Banner */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <ClipboardList className="h-5 w-5 text-[#FC8019]" />
            Campus Primary Research &amp; Validation
          </h1>
          <p className="text-xs text-slate-600 mt-1">
            {dashboard?.validation_status ??
              "Research validation pending — illustrative data only."}
          </p>
        </div>

        <a
          href="/api/research/export-csv"
          download="campus_research_responses.csv"
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 hover:border-[#FC8019] text-xs font-semibold text-slate-700"
        >
          <Download className="h-3.5 w-3.5" />
          Export CSV
        </a>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="flex items-center gap-2 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Analytics Dashboard */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Collected Evidence Summary</h2>
          <div className="grid grid-cols-2 gap-3">
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
              <div className="text-xs text-slate-500">Total Responses</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">
                {dashboard?.total_responses ?? 0}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
              <div className="text-xs text-slate-500">Avg Willingness</div>
              <div className="text-2xl font-bold text-[#EA580C] mt-1">
                {dashboard?.avg_willingness_score ? `${dashboard.avg_willingness_score}/5` : "N/A"}
              </div>
            </div>
          </div>
          {dashboard && dashboard.total_responses === 0 && (
            <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
              Research validation pending — illustrative data only. Submit real student survey
              responses or import a consented CSV to populate analytics.
            </div>
          )}
        </div>

        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
          <h2 className="text-sm font-bold text-slate-900">Budget Distribution (Actual Responses)</h2>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dashboard?.budget_distribution ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#FC8019" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* 10-Question Survey Form + CSV Import */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form
          onSubmit={handleSubmit}
          className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-5 space-y-4"
        >
          <h2 className="text-base font-bold text-slate-900">
            Student Campus Food Survey (10 Questions + Consent)
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Campus</label>
              <input
                required
                type="text"
                value={form.campus_name}
                onChange={(e) => setForm({ ...form, campus_name: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Year of Study</label>
              <select
                value={form.year_of_study}
                onChange={(e) => setForm({ ...form, year_of_study: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option>1st Year UG</option>
                <option>2nd Year UG</option>
                <option>3rd Year UG</option>
                <option>4th Year UG</option>
                <option>PG / PhD</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                1. Ordering Frequency
              </label>
              <select
                value={form.ordering_frequency}
                onChange={(e) => setForm({ ...form, ordering_frequency: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option>Daily</option>
                <option>3-5 times/week</option>
                <option>1-2 times/week</option>
                <option>Rarely</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                2. Typical Meal Budget (₹)
              </label>
              <input
                type="number"
                min={40}
                max={2000}
                value={form.typical_budget_inr}
                onChange={(e) => setForm({ ...form, typical_budget_inr: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                3. Individual vs Group Ordering
              </label>
              <select
                value={form.individual_vs_group}
                onChange={(e) => setForm({ ...form, individual_vs_group: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option>Mostly Individual</option>
                <option>Mix of Both</option>
                <option>Mostly Group</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                4. Main Ordering Frustration
              </label>
              <select
                value={form.main_frustration}
                onChange={(e) => setForm({ ...form, main_frustration: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option>High delivery fees on small orders</option>
                <option>Coordinating food preferences with friends</option>
                <option>Short class break timing</option>
                <option>Campus gate pickup confusion</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                5. Interest in Meal Circles
              </label>
              <select
                value={form.interest_in_circles}
                onChange={(e) => setForm({ ...form, interest_in_circles: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option>High</option>
                <option>Medium</option>
                <option>Low</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                6. Preferred Incentive
              </label>
              <select
                value={form.preferred_incentive}
                onChange={(e) => setForm({ ...form, preferred_incentive: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option>Shared delivery fee split</option>
                <option>Student group combo offers</option>
                <option>Guaranteed break-time delivery</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                7. Preferred Meal Timing
              </label>
              <select
                value={form.preferred_meal_timing}
                onChange={(e) => setForm({ ...form, preferred_meal_timing: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option>1:00 PM Lunch</option>
                <option>8:00 PM Dinner</option>
                <option>11:30 PM Late Night</option>
                <option>5:30 PM Snacks</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                8. Pickup vs Delivery
              </label>
              <select
                value={form.pickup_vs_delivery}
                onChange={(e) => setForm({ ...form, pickup_vs_delivery: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option>Hostel Gate Pickup</option>
                <option>Academic Block Drop</option>
                <option>Self-Pickup near Gate</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                9. Preferred Cuisine
              </label>
              <input
                type="text"
                value={form.preferred_cuisine}
                onChange={(e) => setForm({ ...form, preferred_cuisine: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                10. Willingness to Share Order (1-5)
              </label>
              <input
                type="number"
                min={1}
                max={5}
                value={form.willingness_shared_ordering}
                onChange={(e) =>
                  setForm({ ...form, willingness_shared_ordering: Number(e.target.value) })
                }
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>
          </div>

          <label className="flex items-start gap-2 text-xs text-slate-700 cursor-pointer pt-1">
            <input
              type="checkbox"
              checked={form.consent_given}
              onChange={(e) => setForm({ ...form, consent_given: e.target.checked })}
              className="mt-0.5 accent-[#FC8019]"
            />
            <span>
              I confirm this is a real consented student response for campus food research.
            </span>
          </label>

          <button
            type="submit"
            disabled={busy || !form.consent_given}
            className="px-5 py-2.5 rounded-xl bg-[#FC8019] hover:bg-[#EA580C] disabled:opacity-40 text-white text-xs font-bold"
          >
            Submit Research Response
          </button>
        </form>

        {/* CSV Import + Field Guide */}
        <aside className="space-y-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <Upload className="h-4 w-4 text-[#FC8019]" />
              Import Consented CSV
            </h2>
            <textarea
              rows={5}
              value={csvText}
              onChange={(e) => setCsvText(e.target.value)}
              placeholder="Paste CSV with campus_name,year_of_study,consent_given,ordering_frequency,typical_budget_inr..."
              className="w-full rounded-lg border border-slate-200 p-2.5 text-xs font-mono"
            />
            <button
              type="button"
              disabled={busy || !csvText.trim()}
              onClick={() => void handleCsvImport()}
              className="w-full py-2 rounded-lg bg-slate-900 hover:bg-slate-800 disabled:opacity-40 text-white text-xs font-semibold"
            >
              Import CSV Rows
            </button>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-2 text-xs text-slate-600">
            <h2 className="text-sm font-bold text-slate-900">Interview &amp; Observation Guide</h2>
            <ul className="list-disc pl-4 space-y-1">
              <li>Interview 5–10 students across UG hostels &amp; day scholars.</li>
              <li>Observe 1:00 PM lunch gate congestion and delivery rider handoff delays.</li>
              <li>Document exact fee-splitting friction in WhatsApp/Splitwise groups.</li>
            </ul>
          </div>
        </aside>
      </div>
    </div>
  );
};
