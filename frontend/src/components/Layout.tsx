import React from "react";
import {
  BarChart3,
  ClipboardList,
  Compass,
  Sparkles,
  Users,
  UtensilsCrossed,
} from "lucide-react";
import type { Campus, HealthResponse } from "../types/swiggy";

export type NavTab = "discover" | "workspace" | "circlemate" | "insights" | "research";

interface LayoutProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  campuses: Campus[];
  selectedCampusId: string;
  onSelectCampus: (campusId: string) => void;
  health: HealthResponse | null;
  activeCircleCode: string | null;
  children: React.ReactNode;
}

const NAV_ITEMS: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "discover", label: "Home & Discovery", icon: Compass },
  { id: "workspace", label: "Circle Cart", icon: Users },
  { id: "circlemate", label: "CircleMate AI", icon: Sparkles },
  { id: "insights", label: "Campus Pulse & Pilot", icon: BarChart3 },
  { id: "research", label: "Campus Research", icon: ClipboardList },
];

export const Layout: React.FC<LayoutProps> = ({
  activeTab,
  onSelectTab,
  campuses,
  selectedCampusId,
  onSelectCampus,
  health,
  activeCircleCode,
  children,
}) => {
  const isSimulated = !health || health.mcp_mode !== "live";

  return (
    <div className="min-h-screen bg-[#FFFDF9] text-slate-900 flex flex-col">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-orange-100 bg-white/95 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-[#FC8019] text-white flex items-center justify-center shadow-sm">
              <UtensilsCrossed className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-slate-900 tracking-tight text-base sm:text-lg">
                  Swiggy Campus Circles
                </span>
                <span
                  className={`hidden sm:inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium ${
                    isSimulated
                      ? "bg-amber-50 text-amber-800 border border-amber-200"
                      : "bg-emerald-50 text-emerald-800 border border-emerald-200"
                  }`}
                >
                  {isSimulated ? "MCP Simulation Mode" : "Live Swiggy MCP"}
                </span>
              </div>
              <p className="text-xs text-slate-500 hidden sm:block">
                Better meals. Shared savings. Smarter campus deliveries.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {activeCircleCode && (
              <button
                type="button"
                onClick={() => onSelectTab("workspace")}
                className="hidden md:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-orange-50 text-[#EA580C] border border-orange-200 text-xs font-semibold hover:bg-orange-100 transition-colors"
              >
                <Users className="h-3.5 w-3.5" />
                Active: {activeCircleCode}
              </button>
            )}

            <label className="sr-only" htmlFor="campus-selector">
              Select Campus
            </label>
            <select
              id="campus-selector"
              value={selectedCampusId}
              onChange={(e) => onSelectCampus(e.target.value)}
              className="text-xs sm:text-sm rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-slate-800 font-medium focus:border-[#FC8019]"
            >
              {campuses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.city})
                </option>
              ))}
            </select>
          </div>
        </div>
      </header>

      {/* Main Shell */}
      <div className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-5 flex flex-col lg:flex-row gap-6 pb-24 lg:pb-8">
        {/* Desktop Sidebar */}
        <aside className="hidden lg:flex lg:flex-col lg:w-60 shrink-0 gap-1.5">
          <nav aria-label="Primary Navigation" className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onSelectTab(item.id)}
                  aria-current={isActive ? "page" : undefined}
                  className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-[#FC8019] text-white shadow-sm"
                      : "text-slate-700 hover:bg-orange-50 hover:text-[#EA580C]"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          <div className="mt-6 p-3.5 rounded-xl bg-white border border-slate-200/80 text-xs text-slate-600 space-y-2">
            <div className="font-semibold text-slate-800">System Transparency</div>
            <div className="flex items-center justify-between">
              <span>Swiggy MCP</span>
              <span className="font-medium text-amber-700">
                {health?.mcp_mode ?? "simulation"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span>CircleMate AI</span>
              <span className="font-medium text-slate-800">
                {health?.ai_mode === "groq" ? "Groq Live" : "Local Fallback"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span>Active Circles</span>
              <span className="font-semibold text-[#EA580C]">
                {health?.circles_count ?? 0}
              </span>
            </div>
          </div>
        </aside>

        {/* Content */}
        <main className="flex-1 min-w-0">{children}</main>
      </div>

      {/* Mobile Bottom Nav */}
      <nav
        aria-label="Mobile Navigation"
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-slate-200 grid grid-cols-5 px-1 py-1.5"
      >
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              className={`flex flex-col items-center justify-center py-1 rounded-lg text-[10px] font-medium ${
                isActive ? "text-[#EA580C]" : "text-slate-500"
              }`}
            >
              <Icon className="h-4 w-4 mb-0.5" />
              <span className="truncate max-w-full px-1">{item.label.split(" ")[0]}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
};
