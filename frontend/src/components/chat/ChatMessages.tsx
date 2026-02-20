import { useEffect, useRef } from "react";
import { useChatStore } from "@/stores/chatStore";
import { MarkdownMessage } from "./MarkdownMessage";
import { useMobile } from "@/hooks/use-mobile";
import { User, Loader2, Plus } from "lucide-react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";

function parseBlocks(content: string): any[] | null {
  if (!content?.startsWith("__BLOCKS__")) return null;
  try {
    return JSON.parse(content.replace("__BLOCKS__", ""));
  } catch {
    return null;
  }
}

function triageDisplay(urgency?: string | null) {
  const map: Record<string, { badge: string; icon: string; label: string }> = {
    EMERGENCY: { badge: "bg-red-100 text-red-700 border-red-200", icon: "R", label: "EMERGENCY" },
    URGENT: { badge: "bg-orange-100 text-orange-700 border-orange-200", icon: "O", label: "URGENT" },
    "NON-URGENT": { badge: "bg-yellow-100 text-yellow-700 border-yellow-200", icon: "Y", label: "NON-URGENT" },
    "SELF-CARE": { badge: "bg-green-100 text-green-700 border-green-200", icon: "G", label: "SELF-CARE" },
  };
  return map[urgency || ""] || { badge: "bg-gray-100 text-gray-700 border-gray-200", icon: "N", label: "UNKNOWN" };
}

function RenderBlocks({
  blocks,
  onQuickSend,
  interviewComplete,
  onStartNewAssessment,
}: {
  blocks: any[];
  onQuickSend: (text: string) => Promise<void>;
  interviewComplete: boolean;
  onStartNewAssessment: () => void;
}) {
  return (
    <div className="space-y-4 w-full">
      {blocks.map((blk: any, idx: number) => {
        if (blk.type === "text") {
          return (
            <div key={idx} className="rounded-2xl px-4 py-3 bg-white border border-slate-200 shadow-sm">
              <p className="text-[15px] leading-[1.5] text-slate-800">{blk.content}</p>
            </div>
          );
        }

        if (blk.type === "question") {
          return (
            <div key={idx} className="space-y-2">
              <div className="rounded-2xl px-4 py-3 bg-[#F0FAFA] border border-[#d7f1ef] border-l-[3px] border-l-teal-600 shadow-sm">
                <p className="text-[15px] leading-[1.5] text-slate-800">{blk.content}</p>
              </div>
              {blk.question_type === "single" && (
                <div className="flex flex-wrap gap-2">
                  {[
                    { label: "Yes", value: "yes" },
                    { label: "No", value: "no" },
                    { label: "Not Sure", value: "not sure" },
                  ].map((opt) => (
                    <button
                      key={opt.value}
                      className="rounded-full border border-teal-300 px-3 py-1.5 text-sm text-teal-700 bg-white hover:bg-teal-50 transition-colors"
                      onClick={() => onQuickSend(opt.value)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              )}
            </div>
          );
        }

        if (blk.type === "summary") {
          const triage = triageDisplay(blk.urgency);
          const sorted = [...(blk.conditions || [])].sort(
            (a: any, b: any) => (b.probability || 0) - (a.probability || 0),
          );
          return (
            <div key={idx} className="w-full rounded-2xl border border-slate-200 bg-white shadow-md p-5 space-y-4">
              <div className="flex items-center gap-2 text-teal-700 font-semibold">
                <span>Done</span>
                <span>Symptom Assessment Complete</span>
              </div>
              <div className="border-t border-slate-200 pt-4">
                <p className="text-sm text-slate-700">{blk.content}</p>
              </div>
              <div className="space-y-2">
                <p className="text-xs font-semibold tracking-wide text-slate-500">TRIAGE LEVEL</p>
                <div className="rounded-xl border border-slate-200 p-3 bg-slate-50">
                  <span className={`inline-flex items-center gap-2 rounded-full border px-2 py-1 text-xs font-semibold ${triage.badge}`}>
                    <span>{triage.icon}</span>
                    <span>{blk.label || triage.label}</span>
                  </span>
                  <p className="mt-2 text-sm text-slate-700">{blk.action || "Follow up with a qualified medical professional."}</p>
                  {(blk.timeframe || blk.care_setting) && (
                    <p className="mt-1 text-xs text-slate-500">
                      {[blk.timeframe, blk.care_setting].filter(Boolean).join(" | ")}
                    </p>
                  )}
                </div>
              </div>
              {sorted.length > 0 && (
                <div className="space-y-2">
                  <p className="text-xs font-semibold tracking-wide text-slate-500">POSSIBLE CONDITIONS</p>
                  <div className="rounded-xl border border-slate-200 p-3 space-y-3">
                    {sorted.map((condition: any) => {
                      const percentage = Math.round((condition.probability || 0) * 100);
                      return (
                        <div key={condition.id || condition.name} className="space-y-1">
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-slate-700">{condition.common_name || condition.name}</span>
                            <span className="text-slate-600">{percentage}%</span>
                          </div>
                          <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                            <div
                              className="h-full rounded-full bg-gradient-to-r from-teal-600 to-cyan-600"
                              style={{ width: `${percentage}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
              <p className="text-xs text-slate-500">
                This is not a medical diagnosis. Please consult a qualified doctor.
              </p>
              {interviewComplete && (
                <button
                  className="rounded-xl bg-teal-600 text-white px-4 py-2 text-sm font-medium hover:bg-teal-700 transition-colors"
                  onClick={onStartNewAssessment}
                >
                  Start New Assessment
                </button>
              )}
            </div>
          );
        }

        if (blk.type === "tool_result" && blk.tool === "web_search") {
          return (
            <div key={idx} className="rounded-2xl border border-slate-200 bg-white shadow-sm p-4 space-y-3">
              <p className="text-sm font-medium text-slate-700">Search results for "{blk.query}"</p>
              {(blk.results || []).slice(0, 4).map((r: any, ri: number) => (
                <a
                  key={ri}
                  href={r.url}
                  target="_blank"
                  rel="noreferrer"
                  className="block rounded-xl border border-slate-200 p-3 hover:border-teal-300 hover:bg-teal-50/40 transition-colors"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <img
                        src={`https://www.google.com/s2/favicons?domain=${r.domain}&sz=32`}
                        alt="favicon"
                        className="h-4 w-4"
                      />
                      <p className="text-sm font-medium text-slate-800 truncate">{r.title}</p>
                    </div>
                    {r.trusted && (
                      <span className="text-[11px] rounded-full bg-green-100 text-green-700 px-2 py-0.5">Trusted Source</span>
                    )}
                  </div>
                  <p className="mt-1 text-sm text-slate-600 line-clamp-2">{r.description}</p>
                  <p className="mt-1 text-xs text-slate-500">{r.domain} - open</p>
                </a>
              ))}
            </div>
          );
        }

        if (blk.type === "tool_result" && blk.tool === "youtube") {
          return (
            <div key={idx} className="rounded-2xl border border-slate-200 bg-white shadow-sm p-4 space-y-3">
              <p className="text-sm font-medium text-slate-700">Videos for "{blk.query}"</p>
              <div className="flex gap-3 overflow-x-auto pb-1">
                {(blk.results || []).slice(0, 4).map((r: any, ri: number) => (
                  <a
                    key={ri}
                    href={r.url}
                    target="_blank"
                    rel="noreferrer"
                    className="w-52 shrink-0 rounded-xl border border-slate-200 bg-white overflow-hidden hover:border-teal-300 transition-colors"
                  >
                    <div className="relative h-28 bg-slate-100">
                      {r.thumbnail ? (
                        <img src={r.thumbnail} alt={r.title} className="h-full w-full object-cover" />
                      ) : (
                        <div className="h-full w-full flex items-center justify-center text-slate-500">Play</div>
                      )}
                      <span className="absolute bottom-2 right-2 rounded bg-black/60 px-1.5 py-0.5 text-[11px] text-white">
                        {r.duration}
                      </span>
                    </div>
                    <div className="p-2">
                      <p className="text-xs font-medium text-slate-800 line-clamp-2">{r.title}</p>
                      <p className="text-[11px] text-slate-500 mt-1">{r.channel}</p>
                    </div>
                  </a>
                ))}
              </div>
            </div>
          );
        }

        if (blk.type === "symptom_check_prompt") {
          return (
            <div key={idx} className="rounded-2xl px-4 py-3 bg-white border border-slate-200 shadow-sm space-y-3">
              <p className="text-[15px] leading-[1.5] text-slate-800">{blk.content}</p>
              <div className="flex flex-wrap gap-2">
                <button
                  className="rounded-full border border-teal-300 px-3 py-1.5 text-sm text-teal-700 bg-white hover:bg-teal-50 transition-colors"
                  onClick={() => onQuickSend("yes, please check my symptoms")}
                >
                  Yes, check my symptoms
                </button>
                <button
                  className="rounded-full border border-slate-300 px-3 py-1.5 text-sm text-slate-600 bg-white hover:bg-slate-50 transition-colors"
                  onClick={() => onQuickSend("no thanks")}
                >
                  No thanks
                </button>
              </div>
            </div>
          );
        }

        return (
          <div key={idx} className="rounded-2xl px-4 py-3 bg-white border border-slate-200 shadow-sm">
            <p className="text-sm text-slate-700">{JSON.stringify(blk)}</p>
          </div>
        );
      })}
    </div>
  );
}

export function ChatMessages() {
  const isMobile = useMobile();
  const navigate = useNavigate();
  const {
    messages,
    loadingMessages,
    sendingMessage,
    sendMessage,
    currentSessionId,
    setInterviewState,
    setMessages,
    setCurrentSessionId,
    setLastChatResponse,
    lastChatResponse,
  } = useChatStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  const sendAndNavigate = async (text: string) => {
    try {
      const sid = await sendMessage(text);
      navigate(`/chat/${sid}`, { replace: true });
    } catch (e) {
      console.error(e);
    }
  };

  const startNewAssessment = () => {
    if (currentSessionId) {
      setInterviewState(currentSessionId, {});
    }
    setMessages([]);
    setCurrentSessionId(null);
    setLastChatResponse(null);
    navigate("/chat");
  };

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sendingMessage]);

  if (messages.length === 0 && !loadingMessages) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center px-4 bg-[#F8FAFC]">
        <div className="p-3 rounded-2xl bg-gradient-to-r from-teal-600 to-sky-600 mb-5">
          <Plus className="h-8 w-8 text-white" />
        </div>
        <h2 className="font-display text-2xl font-bold text-slate-900 mb-1">MediGuide</h2>
        <p className="text-slate-500 text-center mb-4">Your AI health assistant</p>
        <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white shadow-sm p-4 space-y-2">
          <p className="text-sm text-slate-700">What can I help you with?</p>
          {["Check my symptoms", "Ask a health question", "Find medical information"].map((item) => (
            <button
              key={item}
              className="w-full text-left rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700 hover:border-teal-300 hover:bg-teal-50 transition-colors"
              onClick={() => sendAndNavigate(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 bg-[#F8FAFC]">
      <div className="max-w-3xl mx-auto space-y-6">
        {loadingMessages && (
          <div className="flex justify-center py-8">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
          </div>
        )}
        {messages.map((msg, i) => {
          const blocks = msg.role === "ai" ? parseBlocks(msg.content) : null;
          const isBlockMessage = msg.role === "ai" && !!blocks;

          return (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25, delay: i * 0.02 }}
              className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}
            >
              {msg.role === "ai" && !isMobile && (
                <div className="shrink-0 h-8 w-8 rounded-full bg-gradient-to-r from-teal-600 to-sky-600 flex items-center justify-center mt-1">
                  <Plus className="h-4 w-4 text-white" />
                </div>
              )}

              {isBlockMessage ? (
                <div className={`${isMobile ? "max-w-[95%]" : "max-w-[90%]"} w-full`}>
                  <RenderBlocks
                    blocks={blocks || []}
                    onQuickSend={sendAndNavigate}
                    interviewComplete={!!lastChatResponse?.interview_complete}
                    onStartNewAssessment={startNewAssessment}
                  />
                </div>
              ) : (
                <div
                  className={`${isMobile ? "max-w-[95%]" : "max-w-[80%]"} rounded-2xl px-4 py-3 ${
                    msg.role === "user"
                      ? "bg-gradient-to-r from-teal-600 to-sky-600 text-white"
                      : "bg-white border border-slate-200 shadow-sm"
                  }`}
                >
                  {msg.role === "ai" ? (
                    <div className="text-sm">
                      <MarkdownMessage content={msg.content} />
                    </div>
                  ) : (
                    <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                  )}
                  {msg.file_url && (
                    <div className="mt-2 text-xs opacity-80">File attached</div>
                  )}
                </div>
              )}

              {msg.role === "user" && !isMobile && (
                <div className="shrink-0 h-8 w-8 rounded-full bg-secondary flex items-center justify-center mt-1">
                  <User className="h-4 w-4 text-secondary-foreground" />
                </div>
              )}
            </motion.div>
          );
        })}

        {sendingMessage && (
          <div className="flex gap-3">
            {!isMobile && (
              <div className="shrink-0 h-8 w-8 rounded-full bg-gradient-to-r from-teal-600 to-sky-600 flex items-center justify-center">
                <Plus className="h-4 w-4 text-white" />
              </div>
            )}
            <div className={`bg-white border border-slate-200 rounded-2xl px-4 py-3 shadow-sm ${isMobile ? "w-full" : ""}`}>
              <div className="flex items-center gap-2 text-sm text-slate-600">
                <span>MediGuide</span>
                <div className="flex gap-1">
                  <span className="h-1.5 w-1.5 rounded-full bg-teal-600 animate-pulse" style={{ animationDelay: "0ms" }} />
                  <span className="h-1.5 w-1.5 rounded-full bg-teal-600 animate-pulse" style={{ animationDelay: "250ms" }} />
                  <span className="h-1.5 w-1.5 rounded-full bg-teal-600 animate-pulse" style={{ animationDelay: "500ms" }} />
                </div>
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}

