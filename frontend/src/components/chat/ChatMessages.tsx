import { useEffect, useRef } from "react";
import { useChatStore } from "@/stores/chatStore";
import { MarkdownMessage } from "./MarkdownMessage";
import { useMobile } from "@/hooks/use-mobile";
import { Heart, User, Loader2 } from "lucide-react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";

// render helper for structured blocks
function RenderBlocks({ blocks }: { blocks: any[] }) {
  const navigate = useNavigate();
  const { sendMessage } = useChatStore();
  const handleQuick = async (text: string) => {
    try {
      const sid = await sendMessage(text);
      navigate(`/chat/${sid}`, { replace: true });
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="space-y-4">
      {blocks.map((blk: any, idx: number) => {
        switch (blk.type) {
          case "text":
            return (
              <p key={idx} className="text-sm">
                {blk.content}
              </p>
            );
          case "question":
            return (
              <div key={idx} className="p-3 bg-accent/10 rounded-lg">
                <p className="text-sm font-medium mb-2">{blk.content}</p>
              </div>
            );
          case "summary": {
            const badgeClasses: Record<string, string> = {
              emergency: "bg-red-500 text-white",
              urgent: "bg-orange-500 text-white",
              consultation: "bg-yellow-600 text-black",
              self_care: "bg-green-500 text-white",
              unknown: "bg-gray-500 text-white",
            };
            const triageCls = badgeClasses[blk.triage_level] || badgeClasses.unknown;
            return (
              <div
                key={idx}
                className="p-4 bg-accent/20 rounded-lg text-sm space-y-2"
              >
                <p>{blk.content}</p>
                {blk.triage_level && (
                  <div className="mt-1">
                    <span
                      className={`${triageCls} px-2 py-0.5 rounded-full text-xs font-semibold`}
                    >
                      {blk.label || blk.triage_level}
                    </span>
                  </div>
                )}
                {blk.conditions?.length > 0 && (
                  <ul className="list-disc list-inside mt-2">
                    {blk.conditions.map((c: any) => (
                      <li key={c.id}>
                        {c.common_name || c.name} ({
                          Math.round((c.probability || 0) * 100)
                        }%)
                      </li>
                    ))}
                  </ul>
                )}
                {blk.action && (
                  <p className="mt-2 bg-white/30 p-2 rounded">{blk.action}</p>
                )}
                {blk.timeframe && (
                  <p className="text-xs italic">Timeframe: {blk.timeframe}</p>
                )}
                {blk.care_setting && (
                  <p className="text-xs italic">Setting: {blk.care_setting}</p>
                )}
              </div>
            );
          }
          case "tool_result":
            // simple link list
            if (blk.tool === "web_search") {
              return (
                <div key={idx} className="space-y-2">
                  {blk.results.map((r: any, ri: number) => (
                    <a
                      key={ri}
                      href={r.url}
                      target="_blank"
                      className="block text-primary underline text-sm"
                    >
                      {r.title}
                    </a>
                  ))}
                </div>
              );
            }
            if (blk.tool === "youtube") {
              return (
                <div key={idx} className="flex gap-2 overflow-x-auto">
                  {blk.results.map((r: any, ri: number) => (
                    <a
                      key={ri}
                      href={r.url}
                      target="_blank"
                      className="w-40 flex-shrink-0"
                    >
                      <img src={r.thumbnail} alt={r.title} />
                      <p className="text-xs mt-1">{r.title}</p>
                    </a>
                  ))}
                </div>
              );
            }
            return null;
          case "symptom_check_prompt":
            return (
              <div key={idx} className="p-3 bg-accent/10 rounded-lg">
                <p className="text-sm mb-2">{blk.content}</p>
                <div className="flex gap-2">
                  <button
                    className="px-3 py-1 bg-primary/10 text-primary rounded-full text-xs"
                    onClick={() => handleQuick("yes, please check my symptoms")}
                  >
                    Yes, check my symptoms
                  </button>
                  <button
                    className="px-3 py-1 bg-primary/10 text-primary rounded-full text-xs"
                    onClick={() => handleQuick("no thanks")}
                  >
                    No, just curious
                  </button>
                </div>
              </div>
            );
          default:
            return <p key={idx}>{JSON.stringify(blk)}</p>;
        }
      })}
    </div>
  );
}

export function ChatMessages() {
  const isMobile = useMobile();
  const { messages, loadingMessages, sendingMessage } = useChatStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sendingMessage]);

  if (messages.length === 0 && !loadingMessages) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center px-4">
        <div className="p-4 rounded-2xl gradient-hero mb-6">
          <Heart className="h-10 w-10 text-primary-foreground" />
        </div>
        <h2 className="font-display text-2xl font-bold text-foreground mb-2">
          How can I help you today?
        </h2>
        <p className="text-muted-foreground text-center max-w-md">
          Describe your symptoms, ask about medications, or upload medical
          reports for analysis.
        </p>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6">
      <div className="max-w-3xl mx-auto space-y-6">
        {loadingMessages && (
          <div className="flex justify-center py-8">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
          </div>
        )}
        {messages.map((msg, i) => (
          <motion.div
            key={msg.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: i * 0.02 }}
            className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}
          >
            {msg.role === "ai" && !isMobile && (
              <div className="shrink-0 h-8 w-8 rounded-full gradient-hero flex items-center justify-center mt-1">
                <Heart className="h-4 w-4 text-primary-foreground" />
              </div>
            )}
            <div
              className={`${isMobile ? "max-w-[95%]" : "max-w-[80%]"} rounded-2xl px-4 py-3 ${
                msg.role === "user"
                  ? "gradient-hero text-primary-foreground"
                  : "bg-card border border-border shadow-soft"
              }`}
            >
              {msg.role === "ai" ? (
                msg.content.startsWith("__BLOCKS__") ? (
                  <RenderBlocks
                    blocks={JSON.parse(msg.content.replace("__BLOCKS__", ""))}
                  />
                ) : (
                  <div className="text-sm">
                    <MarkdownMessage content={msg.content} />
                  </div>
                )
              ) : (
                <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
              )}
              {msg.file_url && (
                <div className="mt-2 text-xs opacity-80">📎 File attached</div>
              )}
            </div>
            {msg.role === "user" && !isMobile && (
              <div className="shrink-0 h-8 w-8 rounded-full bg-secondary flex items-center justify-center mt-1">
                <User className="h-4 w-4 text-secondary-foreground" />
              </div>
            )}
          </motion.div>
        ))}
        {sendingMessage && (
          <div className={`flex gap-3 ${!isMobile ? "gap-3" : ""}`}>
            {!isMobile && (
              <div className="shrink-0 h-8 w-8 rounded-full gradient-hero flex items-center justify-center">
                <Heart className="h-4 w-4 text-primary-foreground" />
              </div>
            )}
            <div
              className={`bg-card border border-border rounded-2xl px-4 py-3 shadow-soft ${isMobile ? "w-full" : ""}`}
            >
              <div className="flex gap-1">
                <span
                  className="h-2 w-2 rounded-full bg-primary animate-pulse"
                  style={{ animationDelay: "0ms" }}
                />
                <span
                  className="h-2 w-2 rounded-full bg-primary animate-pulse"
                  style={{ animationDelay: "300ms" }}
                />
                <span
                  className="h-2 w-2 rounded-full bg-primary animate-pulse"
                  style={{ animationDelay: "600ms" }}
                />
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
