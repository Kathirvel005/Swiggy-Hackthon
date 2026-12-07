"use client";

import React, { useEffect, useState } from "react";
import { Bot, Send, Sparkles, User as UserIcon } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, VegMark } from "@/components/ui";
import { useToast } from "@/hooks/useToast";
import { formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type { GroupSummary, OptimizationPlan } from "@/types";

interface ChatMessage {
  id: string;
  sender: "user" | "bot";
  text: string;
  engineMode?: string;
  optimization?: OptimizationPlan | null;
  suggestedItems?: {
    name: string;
    price: string;
    is_veg: boolean;
    restaurant_name: string;
  }[];
}

const EXAMPLE_PROMPTS = [
  "We are five college students with a ₹1,000 budget. Two members are vegetarian. Suggest a group order.",
  "Find the cheapest vegetarian food options.",
  "Suggest food for a group of six under ₹1,500.",
  "How much does each member need to pay?",
];

export default function AIAssistantPage() {
  const { toast } = useToast();
  const [groups, setGroups] = useState<GroupSummary[]>([]);
  const [selectedGroupId, setSelectedGroupId] = useState("");
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      sender: "bot",
      text: "Hi! I am **BiteBot AI**. Ask me to plan a group meal under any ₹ budget, find cheapest vegetarian dishes, or calculate how much each member owes in your active group.",
      engineMode: "python_fallback",
    },
  ]);

  useEffect(() => {
    apiRequest<GroupSummary[]>("/api/groups")
      .then((grps) => {
        setGroups(grps);
        const open = grps.find((g) => g.status === "open");
        if (open) setSelectedGroupId(open.id);
      })
      .catch(() => {});
  }, []);

  const sendPrompt = async (promptText: string) => {
    const trimmed = promptText.trim();
    if (!trimmed) return;
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      sender: "user",
      text: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setSending(true);

    try {
      const res = await apiRequest<{
        reply: string;
        engine_mode: string;
        optimization?: OptimizationPlan | null;
        suggested_items?: {
          name: string;
          price: string;
          is_veg: boolean;
          restaurant_name: string;
        }[];
      }>("/api/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          message: trimmed,
          group_id: selectedGroupId || undefined,
        }),
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          sender: "bot",
          text: res.reply,
          engineMode: res.engine_mode,
          optimization: res.optimization,
          suggestedItems: res.suggested_items,
        },
      ]);
    } catch (err: unknown) {
      toast({
        title: "BiteBot Error",
        description: err instanceof Error ? err.message : "Failed to reach BiteBot",
        type: "error",
      });
    } finally {
      setSending(false);
    }
  };

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-5 max-w-5xl mx-auto">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-display text-2xl sm:text-3xl font-bold">BiteBot AI Assistant</h1>
                <Badge variant="orange">
                  <Sparkles className="h-3 w-3" /> Grounded in DB Menus
                </Badge>
              </div>
              <p className="text-sm text-slate-500 mt-1">
                Natural-language food &amp; budget planner powered by Python combinatorial optimization.
              </p>
            </div>

            <div className="flex items-center gap-2">
              <label className="text-xs font-semibold text-slate-500">Group Context:</label>
              <select
                value={selectedGroupId}
                onChange={(e) => setSelectedGroupId(e.target.value)}
                className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-xs font-semibold"
              >
                <option value="">No specific group</option>
                {groups.map((g) => (
                  <option key={g.id} value={g.id}>
                    {g.name} ({g.invitation_code})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Quick Example Prompts */}
          <div className="flex flex-wrap gap-2">
            {EXAMPLE_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                onClick={() => sendPrompt(prompt)}
                className="text-xs rounded-full border border-orange-200 bg-orange-50/70 hover:bg-orange-100 text-[#14213D] px-3.5 py-1.5 transition-colors text-left"
              >
                {prompt}
              </button>
            ))}
          </div>

          {/* Chat Thread */}
          <Card className="p-4 sm:p-6 flex flex-col h-[560px]">
            <div className="flex-1 overflow-y-auto space-y-4 pr-1">
              {messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex gap-3 ${m.sender === "user" ? "justify-end" : "justify-start"}`}
                >
                  {m.sender === "bot" && (
                    <div className="h-8 w-8 rounded-xl bg-[#FC8019] text-white flex items-center justify-center shrink-0 mt-1">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}

                  <div
                    className={`max-w-[85%] rounded-2xl p-4 text-sm space-y-3 ${
                      m.sender === "user"
                        ? "bg-[#14213D] text-white"
                        : "bg-slate-50 dark:bg-slate-800/80 text-slate-800 dark:text-slate-100"
                    }`}
                  >
                    <div className="whitespace-pre-wrap leading-relaxed">{m.text}</div>

                    {m.optimization && m.optimization.feasible && (
                      <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 p-3 space-y-2">
                        <div className="flex items-center justify-between text-xs font-bold">
                          <span>{m.optimization.restaurant_name}</span>
                          <span className="text-[#FC8019]">
                            Total: {formatINR(m.optimization.total_cost)}
                          </span>
                        </div>
                        <div className="space-y-1.5">
                          {m.optimization.allocations.map((a) => (
                            <div
                              key={a.member_id}
                              className="flex items-center justify-between text-xs border-t border-slate-100 dark:border-slate-800 pt-1.5"
                            >
                              <div className="flex items-center gap-1.5">
                                <VegMark isVeg={a.is_veg} />
                                <span className="font-medium">{a.member_name}:</span>
                                <span>{a.item_name}</span>
                              </div>
                              <span className="font-semibold">{formatINR(a.total_member_payable)}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {m.suggestedItems && m.suggestedItems.length > 0 && !m.optimization && (
                      <div className="grid sm:grid-cols-2 gap-2">
                        {m.suggestedItems.map((it, idx) => (
                          <div
                            key={idx}
                            className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 p-2.5 text-xs flex items-center justify-between gap-2"
                          >
                            <div className="flex items-center gap-1.5 min-w-0">
                              <VegMark isVeg={it.is_veg} />
                              <span className="truncate font-semibold">{it.name}</span>
                            </div>
                            <span className="font-bold text-[#FC8019] shrink-0">
                              {formatINR(it.price)}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}

                    {m.engineMode && (
                      <p className="text-[10px] text-slate-400">
                        Engine: {m.engineMode === "openai" ? "OpenAI + Python Solver" : "Deterministic Python Fallback Mode"}
                      </p>
                    )}
                  </div>

                  {m.sender === "user" && (
                    <div className="h-8 w-8 rounded-xl bg-slate-200 dark:bg-slate-700 text-[#14213D] dark:text-white flex items-center justify-center shrink-0 mt-1">
                      <UserIcon className="h-4 w-4" />
                    </div>
                  )}
                </div>
              ))}
              {sending && (
                <div className="text-xs text-slate-400 italic pl-11">
                  BiteBot is analyzing menus &amp; optimizing budget...
                </div>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendPrompt(input);
              }}
              className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 flex gap-2"
            >
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask BiteBot: e.g. Suggest food for 6 students under ₹1,500..."
                className="flex-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-4 py-2.5 text-sm outline-none focus:border-[#FC8019]"
              />
              <Button type="submit" disabled={sending || !input.trim()}>
                <Send className="h-4 w-4" />
                Send
              </Button>
            </form>
          </Card>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
