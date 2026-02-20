import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuthStore } from "@/stores/authStore";
import { useChatStore } from "@/stores/chatStore";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Plus, MessageSquare, Heart, LogOut, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface ChatSidebarProps {
  onOpenMedicalInfo: () => void;
}

export function ChatSidebar({ onOpenMedicalInfo }: ChatSidebarProps) {
  const { user, profile, signOut } = useAuthStore();
  const {
    sessions,
    currentSessionId,
    fetchSessions,
    createSession,
    setCurrentSessionId,
    setMessages,
    deleteSession,
  } = useChatStore();
  const navigate = useNavigate();

  useEffect(() => {
    if (user) fetchSessions(user.id);
  }, [user]);

  const handleNewChat = async () => {
    setCurrentSessionId(null);
    setMessages([]);
    navigate("/chat");
  };

  const handleSelectSession = (id: string) => {
    setCurrentSessionId(id);
    navigate(`/chat/${id}`);
  };

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    await deleteSession(id);
    if (currentSessionId === id) navigate("/chat");
  };

  const handleSignOut = async () => {
    await signOut();
    navigate("/");
  };

  return (
    <div className="flex flex-col h-full w-72 bg-sidebar border-r border-sidebar-border">
      {/* Header */}
      <div className="p-4 border-b border-sidebar-border">
        <div className="flex items-center gap-2 mb-4">
          <div className="p-1.5 rounded-lg gradient-hero">
            <Heart className="h-4 w-4 text-primary-foreground" />
          </div>
          <span className="font-display font-bold text-foreground">
            MEDIGUIDE AI
          </span>
        </div>
        <Button
          onClick={handleNewChat}
          className="w-full gradient-hero text-primary-foreground border-0 gap-2"
        >
          <Plus className="h-4 w-4" />
          New Chat
        </Button>
      </div>

      {/* Medical Info */}
      <div className="px-4 py-3 border-b border-sidebar-border">
        <button
          onClick={onOpenMedicalInfo}
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-sidebar-foreground hover:bg-sidebar-accent transition-colors"
        >
          <Heart className="h-4 w-4 text-primary" />
          <span className="font-medium">Medical Info</span>
          {profile?.onboarding_complete && (
            <span className="ml-auto text-xs bg-accent text-accent-foreground px-2 py-0.5 rounded-full">
              ✓
            </span>
          )}
        </button>
      </div>

      {/* Sessions */}
      <ScrollArea className="flex-1 px-2 py-2">
        <div className="space-y-1">
          {sessions.map((session) => (
            <button
              key={session.id}
              onClick={() => handleSelectSession(session.id)}
              className={cn(
                "group w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-sm text-left transition-colors",
                currentSessionId === session.id
                  ? "bg-sidebar-accent text-sidebar-accent-foreground font-medium"
                  : "text-sidebar-foreground hover:bg-sidebar-accent/50",
              )}
            >
              <MessageSquare className="h-4 w-4 shrink-0 text-muted-foreground" />
              <span className="truncate flex-1">{session.title}</span>
              <Trash2
                className="h-3.5 w-3.5 shrink-0 opacity-0 group-hover:opacity-60 hover:!opacity-100 transition-opacity text-destructive"
                onClick={(e) => handleDelete(e, session.id)}
              />
            </button>
          ))}
          {sessions.length === 0 && (
            <p className="text-xs text-muted-foreground text-center py-8">
              No conversations yet
            </p>
          )}
        </div>
      </ScrollArea>

      {/* User / Sign Out */}
      <div className="p-4 border-t border-sidebar-border">
        <div className="flex items-center gap-3">
          <div className="h-8 w-8 rounded-full gradient-hero flex items-center justify-center text-primary-foreground text-sm font-semibold">
            {profile?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || "?"}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-foreground truncate">
              {profile?.full_name || "User"}
            </p>
            <p className="text-xs text-muted-foreground truncate">
              {user?.email}
            </p>
          </div>
          <Button
            variant="ghost"
            size="icon"
            onClick={handleSignOut}
            className="shrink-0 text-muted-foreground hover:text-destructive"
          >
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
