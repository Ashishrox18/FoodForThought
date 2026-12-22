import React, { useState } from "react";
import { AlertCircle, ArrowRight, Bot, Send, Sparkles, User } from "lucide-react";
import { api } from "../api/client";
import type { CircleMateResponse } from "../types/swiggy";

interface CircleMatePageProps {
  campusId: string;
  activeCircleCode: string | null;
  onApplyCircleDraft: (draft: Record<string, unknown>) => void;
}

interface ChatEntry {
  id: string;
  role: "user" | "assistant";
  text: string;
  meta?: CircleMateResponse;
}

const STARTER_PROMPTS = [
  "I have ₹120 for lunch. I want something filling and vegetarian.",
  "We have 6 people, with different food preferences and a budget of ₹150 each.",
  "Find food under ₹100 for snacks.",
  "Create a lunch circle for 1 PM with ₹150 budget.",
];

export const CircleMatePage: React.FC<CircleMatePageProps> = ({
  campusId,
  activeCircleCode,
  onApplyCircleDraft,
}) => {
  const [messages, setMessages] = useState<ChatEntry[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "Hi! I am CircleMate, your Campus Food Copilot. Ask me to find budget-fit meals, match group preferences, explain your circle bill, or draft a lunch circle.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const sendMessage = async (promptText: string) => {
    const trimmed = promptText.trim();
    if (!trimmed || loading) return;

    const userMsg: ChatEntry = {
      id: `u-${Date.now()}`,
      role: "user",
      text: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const res = await api.askCircleMate({
        message: trimmed,
        circle_code: activeCircleCode ?? undefined,
        campus_id: campusId,
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          text: res.answer,
          meta: res,
        },
      ]);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "CircleMate request failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-5">
      <div className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-[#FC8019]" />
            <h1 className="text-xl font-bold text-slate-900">
              CircleMate — Your Campus Food Copilot
            </h1>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Groq AI handles NLU &amp; explanations; ML &amp; deterministic backend enforce budget,
            dietary, and catalog rules.
          </p>
        </div>
        {activeCircleCode && (
          <span className="text-xs font-semibold px-3 py-1.5 rounded-full bg-orange-50 text-[#EA580C] border border-orange-200">
            Context: Circle {activeCircleCode}
          </span>
        )}
      </div>

      {/* Starter Prompts */}
      <div className="flex flex-wrap gap-2">
        {STARTER_PROMPTS.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => void sendMessage(p)}
            disabled={loading}
            className="text-xs px-3 py-1.5 rounded-full bg-white border border-slate-200 hover:border-[#FC8019] hover:text-[#EA580C] text-slate-700 transition-colors"
          >
            {p}
          </button>
        ))}
        {activeCircleCode && (
          <button
            type="button"
            onClick={() => void sendMessage(`Explain my bill for ${activeCircleCode}`)}
            disabled={loading}
            className="text-xs px-3 py-1.5 rounded-full bg-orange-50 border border-orange-200 text-[#EA580C] font-medium"
          >
            Explain bill for {activeCircleCode}
          </button>
        )}
      </div>

      {/* Conversation Area */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 space-y-4 min-h-[380px] max-h-[540px] overflow-y-auto">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}
          >
            {m.role === "assistant" && (
              <div className="h-8 w-8 rounded-full bg-orange-100 text-[#EA580C] flex items-center justify-center shrink-0">
                <Bot className="h-4 w-4" />
              </div>
            )}

            <div
              className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm space-y-3 ${
                m.role === "user"
                  ? "bg-[#FC8019] text-white"
                  : "bg-slate-50 border border-slate-200/80 text-slate-800"
              }`}
            >
              <p className="leading-relaxed">{m.text}</p>

              {m.meta && (
                <div className="space-y-2.5 pt-2 border-t border-slate-200/70">
                  <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                    <span className="px-2 py-0.5 rounded bg-white border border-slate-200 font-medium">
                      Intent: {m.meta.intent}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-white border border-slate-200 font-medium">
                      {m.meta.is_fallback ? "Deterministic Local Fallback" : `Provider: ${m.meta.provider}`}
                    </span>
                  </div>

                  {m.meta.recommendations.length > 0 && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {m.meta.recommendations.map((rec) => (
                        <div
                          key={rec.menu_item_id}
                          className="p-2.5 rounded-xl bg-white border border-slate-200 text-xs space-y-1"
                        >
                          <div className="flex items-center justify-between font-semibold text-slate-900">
                            <span>
                              {rec.is_veg ? "🟢" : "🔴"} {rec.name}
                            </span>
                            <span>₹{rec.price_inr}</span>
                          </div>
                          <div className="text-slate-500">
                            {rec.restaurant_name} · ML Score {rec.score}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {m.meta.circle_draft && (
                    <button
                      type="button"
                      onClick={() => onApplyCircleDraft(m.meta!.circle_draft!)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#FC8019] text-white text-xs font-semibold hover:bg-[#EA580C]"
                    >
                      Open Draft in Create Circle
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              )}
            </div>

            {m.role === "user" && (
              <div className="h-8 w-8 rounded-full bg-slate-800 text-white flex items-center justify-center shrink-0">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="text-xs text-slate-500 italic">CircleMate is checking the catalog...</div>
        )}
      </div>

      {error && (
        <div className="flex items-center gap-2 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendMessage(input);
        }}
        className="flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask CircleMate about budgets, veg meals, group splits, or creating a circle..."
          aria-label="Message CircleMate"
          className="flex-1 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm focus:border-[#FC8019]"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-[#FC8019] hover:bg-[#EA580C] disabled:opacity-50 text-white text-sm font-semibold"
        >
          <Send className="h-4 w-4" />
          Send
        </button>
      </form>
    </div>
  );
};
