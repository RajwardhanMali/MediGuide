import { useState, useRef } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useAuthStore } from "@/stores/authStore";
import { useChatStore } from "@/stores/chatStore";
import { useMobile } from "@/hooks/use-mobile";
import { Send, Paperclip, Mic, MicOff, Loader2, Plus } from "lucide-react";
import { toast } from "sonner";

export function ChatInput() {
  const isMobile = useMobile();
  const { user } = useAuthStore();
  const {
    currentSessionId,
    fetchSessions,
    sendMessage,
    setSendingMessage,
    lastChatResponse,
    sendingMessage,
  } = useChatStore();
  const { sessionId } = useParams();
  const navigate = useNavigate();

  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [recording, setRecording] = useState(false);
  const [sending, setSending] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const recognitionRef = useRef<any>(null);

  const activeSessionId = sessionId || currentSessionId;
  const busy = sending || sendingMessage;

  const handleSend = async (override?: string) => {
    const messageText = override !== undefined ? override : text.trim();
    if (!messageText || busy) return;
    if (!user) {
      toast.error("You must be signed in to send messages");
      return;
    }

    setText("");
    setFile(null);
    setSending(true);
    setSendingMessage(true);

    try {
      const sid = await sendMessage(messageText);
      if (!activeSessionId) {
        navigate(`/chat/${sid}`, { replace: true });
      }
      if (activeSessionId === null) {
        fetchSessions(user.id);
      }
    } catch (err: any) {
      console.error("handleSend error:", err);
      toast.error(`Failed to send message${err?.message ? `: ${err.message}` : ""}`);
    } finally {
      setSending(false);
      setSendingMessage(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const lastQuestion = lastChatResponse?.blocks
    ? [...lastChatResponse.blocks].reverse().find((b: any) => b.type === "question")
    : null;

  const toggleRecording = () => {
    if (recording) {
      recognitionRef.current?.stop();
      setRecording(false);
      return;
    }

    const SpeechRecognition =
      (window as any).SpeechRecognition ||
      (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      toast.error("Speech recognition not supported in this browser");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = "en-US";
    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setText((prev) => prev + (prev ? " " : "") + transcript);
      setRecording(false);
    };
    recognition.onerror = () => {
      setRecording(false);
      toast.error("Speech recognition failed");
    };
    recognition.onend = () => setRecording(false);
    recognitionRef.current = recognition;
    recognition.start();
    setRecording(true);
  };

  return (
    <div className="border-t border-border bg-background/80 backdrop-blur-sm p-4">
      <div className="max-w-3xl mx-auto">
        {file && (
          <div className="mb-2 flex items-center gap-2 text-sm text-muted-foreground bg-muted rounded-lg px-3 py-1.5">
            <Paperclip className="h-3.5 w-3.5" />
            <span className="truncate">{file.name}</span>
            <button
              onClick={() => setFile(null)}
              className="ml-auto text-xs hover:text-destructive"
              disabled={busy}
            >
              x
            </button>
          </div>
        )}

        <div className="flex items-end gap-2">
          <input
            ref={fileRef}
            type="file"
            className="hidden"
            accept="image/*,.pdf,.doc,.docx"
            onChange={(e) => {
              setFile(e.target.files?.[0] || null);
              setMenuOpen(false);
            }}
            disabled={busy}
          />

          {!isMobile && (
            <>
              <Button
                variant="ghost"
                size="icon"
                className="shrink-0 text-muted-foreground hover:text-primary"
                onClick={() => fileRef.current?.click()}
                disabled={busy}
              >
                <Paperclip className="h-5 w-5" />
              </Button>
              <Button
                variant="ghost"
                size="icon"
                className={`shrink-0 ${recording ? "text-destructive animate-pulse" : "text-muted-foreground hover:text-primary"}`}
                onClick={toggleRecording}
                disabled={busy}
              >
                {recording ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
              </Button>
            </>
          )}

          {isMobile && (
            <DropdownMenu open={menuOpen} onOpenChange={setMenuOpen}>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="shrink-0 text-muted-foreground hover:text-primary"
                  disabled={busy}
                >
                  <Plus className="h-5 w-5" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-48">
                <DropdownMenuItem onClick={() => fileRef.current?.click()}>
                  <Paperclip className="h-4 w-4 mr-2" />
                  <span>Attach File</span>
                </DropdownMenuItem>
                <DropdownMenuItem onClick={toggleRecording}>
                  {recording ? (
                    <>
                      <MicOff className="h-4 w-4 mr-2" />
                      <span>Stop Recording</span>
                    </>
                  ) : (
                    <>
                      <Mic className="h-4 w-4 mr-2" />
                      <span>Voice Input</span>
                    </>
                  )}
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          )}

          <Textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              lastQuestion && lastQuestion.question_type === "group_single"
                ? "Describe your answer..."
                : "Describe your symptoms..."
            }
            className="min-h-[44px] max-h-32 resize-none rounded-xl border-2 focus-visible:ring-primary/30"
            rows={1}
            disabled={busy}
          />
          <Button
            onClick={() => handleSend()}
            disabled={!text.trim() || busy || !user}
            size="icon"
            className="shrink-0 gradient-hero text-primary-foreground border-0 h-11 w-11 rounded-xl"
          >
            {busy ? <Loader2 className="h-5 w-5 animate-spin" /> : <Send className="h-5 w-5" />}
          </Button>
        </div>

        <p className="text-[11px] text-muted-foreground text-center mt-2">
          MEDIGUIDE AI can make mistakes. Not a substitute for professional medical advice.
        </p>
      </div>
    </div>
  );
}

