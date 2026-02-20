import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuthStore } from "@/stores/authStore";
import { useChatStore } from "@/stores/chatStore";
import { ChatSidebar } from "@/components/chat/ChatSidebar";
import { ChatMessages } from "@/components/chat/ChatMessages";
import { ChatInput } from "@/components/chat/ChatInput";
import { MedicalRegistrationModal } from "@/components/MedicalRegistrationModal";
import { Button } from "@/components/ui/button";
import { Menu, X } from "lucide-react";

export default function Chat() {
  const { sessionId } = useParams();
  const { profile } = useAuthStore();
  const { setCurrentSessionId, fetchMessages } = useChatStore();
  const [showMedical, setShowMedical] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Show medical registration modal if onboarding not complete
  useEffect(() => {
    if (profile && !profile.onboarding_complete) {
      setShowMedical(true);
    }
  }, [profile]);

  // Load messages for current session
  useEffect(() => {
    if (sessionId) {
      setCurrentSessionId(sessionId);
      fetchMessages(sessionId);
    } else {
      setCurrentSessionId(null);
    }
  }, [sessionId]);

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-foreground/20 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <div
        className={`fixed lg:relative z-50 h-full transition-transform duration-300 ${sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}`}
      >
        <ChatSidebar onOpenMedicalInfo={() => setShowMedical(true)} />
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile header */}
        <div className="flex items-center gap-2 p-3 border-b border-border lg:hidden">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            {sidebarOpen ? (
              <X className="h-5 w-5" />
            ) : (
              <Menu className="h-5 w-5" />
            )}
          </Button>
          <span className="font-display font-semibold text-foreground">
            MEDIGUIDE AI
          </span>
        </div>

        <ChatMessages />
        <ChatInput />
      </div>

      {/* Medical Registration Modal */}
      <MedicalRegistrationModal
        open={showMedical}
        onComplete={() => setShowMedical(false)}
      />
    </div>
  );
}
