"use client";

import { useEffect, useRef, useState } from "react";
import {
  Bot,
  Loader2,
  MessageSquarePlus,
  Send,
  Sparkles,
  Trash2,
  User as UserIcon,
} from "lucide-react";
import { MarkdownRenderer } from "@/components/assistant/MarkdownRenderer";
import { CargoMindAPI, getStoredPermissions, getStoredToken } from "@/services/api";
import type { AgentResponse, Citation } from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const SUGGESTED = [
  "Why is shipment SHP-000123 delayed and what should operations do? Draft an email.",
  "Which carrier has the highest delay rate for critical shipments?",
  "A critical shipment is stuck in customs. What is the escalation process according to our SOP?",
  "Show the timeline for SHP-000512.",
  "Which active shipments have stale tracking updates older than 48 hours?",
];

interface ChatMsg {
  role: "user" | "assistant";
  content: string;
  selected_agents?: string[];
  execution_mode?: string;
  citations?: Citation[];
  latency_ms?: number | null;
  streaming?: boolean;
  drafts?: any[];
  grounding?: { passed: boolean; checks: { check: string; passed: boolean; detail: string }[] };
}

interface ConvSummary {
  conversation_id: string;
  title: string;
  updated_at: string;
  message_count: number;
}

export default function AssistantPage() {
  const [conversations, setConversations] = useState<ConvSummary[]>([]);
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [permissions, setPermissions] = useState<string[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | undefined>(undefined);
  const [loading, setLoading] = useState(false);
  const [statusText, setStatusText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const refreshConversations = () => {
    CargoMindAPI.conversations()
      .then((res) => setConversations(res.conversations || []))
      .catch(() => {});
  };

  useEffect(() => {
    setPermissions(getStoredPermissions());
    CargoMindAPI.me()
      .then((res) => setPermissions(res.permissions || []))
      .catch(() => {});
    refreshConversations();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, statusText]);

  const loadConversation = async (id: string) => {
    setError(null);
    try {
      const res = await CargoMindAPI.conversationMessages(id);
      setConversationId(id);
      setMessages(
        (res.messages || []).map((m: any) => ({
          role: m.role,
          content: m.content,
          selected_agents: m.selected_agents || [],
          citations: m.citations || [],
          execution_mode: m.execution_mode,
          latency_ms: m.latency_ms,
        }))
      );
    } catch (e: any) {
      setError(e.message);
    }
  };

  const startNewChat = () => {
    setConversationId(undefined);
    setMessages([]);
    setError(null);
  };

  const removeConversation = async (id: string) => {
    try {
      await CargoMindAPI.deleteConversation(id);
      if (conversationId === id) startNewChat();
      refreshConversations();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const send = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;
    setError(null);
    setStatusText("Connecting to CargoMind Supervisor…");
    setMessages((m) => [
      ...m,
      { role: "user", content: trimmed },
      { role: "assistant", content: "", streaming: true },
    ]);
    setInput("");
    setLoading(true);

    try {
      const token = getStoredToken();
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (token) headers["Authorization"] = `Bearer ${token}`;

      const res = await fetch(`${API_BASE}/assistant/chat/stream`, {
        method: "POST",
        headers,
        body: JSON.stringify({ message: trimmed, conversation_id: conversationId }),
      });

      if (!res.ok || !res.body) {
        const err = await res.json().catch(() => ({ error: { message: res.statusText } }));
        throw new Error(err?.error?.message || err?.detail || `HTTP ${res.status}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let accumulated = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";

        for (const block of blocks) {
          const lines = block.split("\n");
          let eventName = "message";
          let dataRaw = "";
          for (const line of lines) {
            if (line.startsWith("event:")) eventName = line.slice(6).trim();
            else if (line.startsWith("data:")) dataRaw += line.slice(5).trim();
          }
          if (!dataRaw) continue;
          const payload = JSON.parse(dataRaw);

          if (eventName === "status") {
            setStatusText(payload.message || "Working…");
            if (payload.conversation_id) setConversationId(payload.conversation_id);
          } else if (eventName === "token") {
            accumulated += payload.text || "";
            setStatusText(null);
            setMessages((prev) => {
              const next = [...prev];
              const last = next[next.length - 1];
              if (last && last.role === "assistant") {
                next[next.length - 1] = { ...last, content: accumulated, streaming: true };
              }
              return next;
            });
          } else if (eventName === "done") {
            const finalResp = payload as AgentResponse;
            setConversationId(finalResp.conversation_id);
            setStatusText(null);
            setMessages((prev) => {
              const next = [...prev];
              next[next.length - 1] = {
                role: "assistant",
                content: finalResp.message,
                selected_agents: finalResp.selected_agents,
                execution_mode: finalResp.execution_mode,
                citations: finalResp.citations,
                latency_ms: finalResp.latency_ms,
                drafts: finalResp.structured_data?.actions?.notification_drafts || [],
                grounding: finalResp.structured_data?.grounding_report,
                streaming: false,
              };
              return next;
            });
            refreshConversations();
          }
        }
      }
    } catch (e: any) {
      setError(e.message || "Failed to stream response");
      setStatusText(null);
      setMessages((prev) => prev.filter((m) => !(m.role === "assistant" && m.streaming && !m.content)));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-8rem)] gap-4">
      {/* Persistent Conversation History Sidebar */}
      <aside className="w-64 shrink-0 bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col overflow-hidden">
        <div className="p-3 border-b border-slate-200">
          <button
            onClick={startNewChat}
            className="w-full inline-flex items-center justify-center gap-2 px-3 py-2 text-xs font-semibold bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            <MessageSquarePlus className="w-4 h-4" />
            New Chat
          </button>
        </div>
        <div className="px-3 pt-2.5 pb-1 text-[10px] font-semibold uppercase tracking-wide text-slate-400">
          Saved History (PostgreSQL)
        </div>
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {conversations.length === 0 ? (
            <div className="text-xs text-slate-400 px-2 py-4 text-center">
              No saved chats yet.
            </div>
          ) : (
            conversations.map((c) => {
              const active = c.conversation_id === conversationId;
              return (
                <div
                  key={c.conversation_id}
                  onClick={() => loadConversation(c.conversation_id)}
                  className={`group flex items-start justify-between gap-1.5 px-2.5 py-2 rounded-lg cursor-pointer text-xs transition-colors ${
                    active ? "bg-blue-50 text-blue-800 border border-blue-200" : "hover:bg-slate-50 text-slate-700"
                  }`}
                >
                  <div className="min-w-0">
                    <div className="font-medium truncate">{c.title}</div>
                    <div className="text-[10px] text-slate-400 mt-0.5">
                      {c.message_count} msgs
                    </div>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      removeConversation(c.conversation_id);
                    }}
                    title="Delete conversation"
                    className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-red-600 p-0.5"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              );
            })
          )}
        </div>
      </aside>

      {/* Main Chat Pane */}
      <div className="flex-1 flex flex-col gap-3 min-w-0">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-slate-900">AI Logistics Assistant</h1>
            <p className="text-sm text-slate-500">
              Multi-agent LangGraph · MCP Server (14 tools) · SSE Streaming · Persistent History
            </p>
          </div>
          {statusText && (
            <div className="inline-flex items-center gap-2 rounded-full bg-blue-50 border border-blue-200 px-3 py-1 text-xs font-medium text-blue-700">
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              <span>{statusText}</span>
            </div>
          )}
        </div>

        <div className="flex-1 overflow-y-auto bg-white rounded-xl border border-slate-200 p-5 space-y-5 shadow-sm">
          {messages.length === 0 && (
            <div className="py-10 text-center space-y-4">
              <div className="w-12 h-12 rounded-2xl bg-blue-50 border border-blue-100 flex items-center justify-center mx-auto">
                <Sparkles className="w-6 h-6 text-blue-600" />
              </div>
              <div className="text-sm text-slate-600 font-medium">
                Ask a multi-agent question (follow-ups like &ldquo;Draft an email for it&rdquo; are remembered!):
              </div>
              <div className="flex flex-wrap justify-center gap-2 max-w-3xl mx-auto">
                {SUGGESTED.map((q) => (
                  <button
                    key={q}
                    onClick={() => send(q)}
                    className="text-xs px-3.5 py-2 rounded-full bg-slate-50 hover:bg-blue-50 hover:text-blue-700 text-slate-700 border border-slate-200 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m, idx) => (
            <div key={idx} className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              {m.role === "assistant" && (
                <div className="w-8 h-8 rounded-full bg-slate-900 text-white flex items-center justify-center shrink-0 mt-1">
                  <Bot className="w-4 h-4" />
                </div>
              )}

              <div
                className={`rounded-2xl px-4 py-3 ${
                  m.role === "user"
                    ? "max-w-2xl bg-blue-600 text-white text-sm shadow-sm"
                    : "w-full max-w-4xl bg-slate-50/90 border border-slate-200 text-slate-900 shadow-sm"
                }`}
              >
                <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold mb-2">
                  <span className={m.role === "user" ? "text-blue-100" : "text-slate-600"}>
                    {m.role === "user" ? "You" : "CargoMind Supervisor"}
                  </span>
                  {m.selected_agents && m.selected_agents.length > 0 && (
                    <span className="px-2 py-0.5 rounded-full bg-white text-slate-700 border border-slate-200 font-medium">
                      {m.selected_agents.join(" → ")}
                    </span>
                  )}
                  {m.execution_mode && (
                    <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-mono text-[10px]">
                      {m.execution_mode}
                    </span>
                  )}
                  {m.latency_ms !== undefined && m.latency_ms !== null && (
                    <span className="text-slate-400 font-normal">{m.latency_ms}ms</span>
                  )}
                </div>

                {m.role === "user" ? (
                  <div className="whitespace-pre-wrap">{m.content}</div>
                ) : m.content ? (
                  <div>
                    <MarkdownRenderer content={m.content} />
                    {m.streaming && (
                      <span className="inline-block w-2 h-4 ml-1 bg-blue-600 animate-pulse align-middle rounded-sm" />
                    )}
                  </div>
                ) : (
                  <div className="flex items-center gap-2 text-xs text-slate-500 py-1">
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-600" />
                    <span>{statusText || "Thinking…"}</span>
                  </div>
                )}

                {m.grounding && (
                  <div className={`mt-3 inline-flex items-center gap-1.5 text-[11px] px-2 py-0.5 rounded-full border ${
                    m.grounding.passed
                      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                      : "bg-amber-50 text-amber-800 border-amber-200"
                  }`}>
                    <span>{m.grounding.passed ? "✓ Grounding Verifier Passed" : "⚠ Grounding Notice"}</span>
                  </div>
                )}

                {m.drafts && m.drafts.length > 0 && (
                  <div className="mt-3 space-y-2">
                    {m.drafts.map((d: any, di: number) => (
                      <div key={di} className="rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs space-y-1.5">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-semibold text-amber-900">
                            HITL Draft {d.draft_id || "(proposed)"} · {d.shipment_id} → {d.recipient}
                          </span>
                          <span className="px-2 py-0.5 rounded-full bg-white border border-amber-300 text-amber-800 font-mono text-[10px]">
                            {d.approval_status}
                          </span>
                        </div>
                        <div className="text-slate-700 font-medium">{d.subject}</div>
                        {d.draft_id && d.approval_status === "PENDING_APPROVAL" && permissions.includes("notifications:approve") && (
                          <div className="flex gap-2 pt-1">
                            <button
                              onClick={async () => {
                                try {
                                  await CargoMindAPI.approveDraft(d.draft_id, "Approved inline from AI Assistant");
                                  setMessages((prev) =>
                                    prev.map((msg, mi) =>
                                      mi === idx
                                        ? {
                                            ...msg,
                                            drafts: msg.drafts?.map((dr: any, k: number) =>
                                              k === di ? { ...dr, approval_status: "APPROVED" } : dr
                                            ),
                                          }
                                        : msg
                                    )
                                  );
                                } catch (err: any) {
                                  setError(err.message);
                                }
                              }}
                              className="px-3 py-1 rounded-lg bg-emerald-600 text-white font-medium hover:bg-emerald-700"
                            >
                              Approve (Draft-Only)
                            </button>
                            <button
                              onClick={async () => {
                                try {
                                  await CargoMindAPI.rejectDraft(d.draft_id, "Rejected inline from AI Assistant");
                                  setMessages((prev) =>
                                    prev.map((msg, mi) =>
                                      mi === idx
                                        ? {
                                            ...msg,
                                            drafts: msg.drafts?.map((dr: any, k: number) =>
                                              k === di ? { ...dr, approval_status: "REJECTED" } : dr
                                            ),
                                          }
                                        : msg
                                    )
                                  );
                                } catch (err: any) {
                                  setError(err.message);
                                }
                              }}
                              className="px-3 py-1 rounded-lg bg-red-600 text-white font-medium hover:bg-red-700"
                            >
                              Reject
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {m.citations && m.citations.length > 0 && (
                  <div className="mt-4 pt-3 border-t border-slate-200">
                    <div className="text-[11px] font-semibold text-slate-500 uppercase tracking-wide mb-2">
                      Sources & Citations
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {m.citations.map((c, ci) => (
                        <span
                          key={ci}
                          title={c.excerpt.slice(0, 260)}
                          className="text-[11px] px-2.5 py-1 rounded-full bg-blue-50 text-blue-800 border border-blue-200"
                        >
                          <strong>{c.document_id}</strong>: {c.section || c.title}
                          {c.score !== undefined && c.score !== null && (
                            <span className="ml-1.5 text-blue-500">({c.score.toFixed(2)})</span>
                          )}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {m.role === "user" && (
                <div className="w-8 h-8 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center shrink-0 mt-1">
                  <UserIcon className="w-4 h-4" />
                </div>
              )}
            </div>
          ))}

          {error && (
            <div className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg p-3">
              {error}
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
          className="flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about a shipment, or follow up ('Now draft an email for it')…"
            className="flex-1 px-4 py-2.5 text-sm border border-slate-300 rounded-xl bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 px-5 py-2.5 text-sm font-medium bg-blue-600 text-white rounded-xl hover:bg-blue-700 disabled:opacity-50 shadow-sm"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            <span>Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}
