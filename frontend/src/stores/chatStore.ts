import { create } from 'zustand';
import { supabase } from '@/integrations/supabase/client';
import type { Tables } from '@/integrations/supabase/types';
import { useAuthStore } from '@/stores/authStore';

type ChatSession = Tables<'chat_sessions'>;
type ChatMessage = Tables<'chat_messages'>;

// Backend chat response model
export interface ChatResponse {
  reply: string;
  blocks?: any[]; // structured blocks from backend
  updated_interview_state: any;
  interview_complete: boolean;
  conditions: Array<{ id: string; name: string; probability: number }>;
  triage: { level: string; advice: string } | null;
}

interface ChatState {
  sessions: ChatSession[];
  currentSessionId: string | null;
  messages: ChatMessage[];
  loadingSessions: boolean;
  loadingMessages: boolean;
  sendingMessage: boolean;
  interviewStates: Record<string, any>;
  lastChatResponse: ChatResponse | null;
  needsSetupProfile: boolean;
  userProfileOverride: { age: number; sex: 'male' | 'female' } | null;
  setSessions: (sessions: ChatSession[]) => void;
  setCurrentSessionId: (id: string | null) => void;
  setMessages: (messages: ChatMessage[]) => void;
  setSendingMessage: (sending: boolean) => void;
  setInterviewState: (sessionId: string, state: any) => void;
  setLastChatResponse: (resp: ChatResponse | null) => void;
  setNeedsSetupProfile: (value: boolean) => void;
  setUserProfileOverride: (value: { age: number; sex: 'male' | 'female' } | null) => void;
  fetchSessions: (userId: string) => Promise<void>;
  fetchMessages: (sessionId: string) => Promise<void>;
  createSession: (userId: string, title?: string) => Promise<string>;
  addMessage: (msg: Omit<ChatMessage, 'id' | 'created_at'>) => Promise<void>;
  deleteSession: (sessionId: string) => Promise<void>;
  /**
   * Send a text message through the backend and record both user and AI messages.
   * Returns the session id that was used or created.
   */
  sendMessage: (text: string) => Promise<string>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  sessions: [],
  currentSessionId: null,
  messages: [],
  loadingSessions: false,
  loadingMessages: false,
  sendingMessage: false,
  interviewStates: {},
  lastChatResponse: null,
  needsSetupProfile: true,
  userProfileOverride: null,
  setSessions: (sessions) => set({ sessions }),
  setCurrentSessionId: (id) => set({ currentSessionId: id }),
  setMessages: (messages) => set({ messages }),
  setSendingMessage: (sending) => set({ sendingMessage: sending }),
  setInterviewState: (sessionId, state) => set((s) => ({ interviewStates: { ...s.interviewStates, [sessionId]: state } })),
  setLastChatResponse: (resp) => set({ lastChatResponse: resp }),
  setNeedsSetupProfile: (value) => set({ needsSetupProfile: value }),
  setUserProfileOverride: (value) => set({ userProfileOverride: value }),
  fetchSessions: async (userId) => {
    set({ loadingSessions: true });
    const { data } = await supabase
      .from('chat_sessions')
      .select('*')
      .eq('user_id', userId)
      .order('updated_at', { ascending: false });
    set({ sessions: data || [], loadingSessions: false });
  },
  fetchMessages: async (sessionId) => {
    set({ loadingMessages: true });
    const { data } = await supabase
      .from('chat_messages')
      .select('*')
      .eq('session_id', sessionId)
      .order('created_at', { ascending: true });
    set({ messages: data || [], loadingMessages: false });
  },
  createSession: async (userId, title = 'New Chat') => {
    const { data } = await supabase
      .from('chat_sessions')
      .insert({ user_id: userId, title })
      .select()
      .single();
    if (data) {
      set((s) => ({ sessions: [data, ...s.sessions], currentSessionId: data.id }));
      return data.id;
    }
    throw new Error('Failed to create session');
  },
  addMessage: async (msg) => {
    const { data } = await supabase
      .from('chat_messages')
      .insert(msg)
      .select()
      .single();
    if (data) {
      set((s) => ({ messages: [...s.messages, data] }));
    }
  },
  deleteSession: async (sessionId) => {
    await supabase.from('chat_sessions').delete().eq('id', sessionId);
    const { sessions, currentSessionId } = get();
    const updated = sessions.filter((s) => s.id !== sessionId);
    set({
      sessions: updated,
      currentSessionId: currentSessionId === sessionId ? null : currentSessionId,
      messages: currentSessionId === sessionId ? [] : get().messages,
    });
  },
  sendMessage: async (text) => {
    try {
      const { user, profile } = useAuthStore.getState();
      if (!user) {
        throw new Error('No authenticated user');
      }
      set({ sendingMessage: true });
      let sid = get().currentSessionId;
      // create session if needed
      if (!sid) {
        sid = await get().createSession(user.id, text.slice(0, 50));
      }
      // save user message
      await get().addMessage({
        session_id: sid,
        user_id: user.id,
        role: 'user',
        content: text,
        file_url: null,
      });

      // build payload
      const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || 'http://127.0.0.1:8000';
      const payload: any = {
        user_id: user.id,
        message: text,
        interview_state: sid ? get().interviewStates[sid] || {} : {},
        language: 'en',
      };
      if (profile || get().userProfileOverride) {
        let history: string[] = [];
        if (profile.medical_conditions) {
          if (Array.isArray(profile.medical_conditions)) {
            history = profile.medical_conditions;
          } else if (typeof profile.medical_conditions === 'string') {
            history = profile.medical_conditions
              .split(',')
              .map((s) => s.trim())
              .filter(Boolean);
          }
        }
        payload.user_profile = {
          age: get().userProfileOverride?.age ?? profile?.age,
          sex: (get().userProfileOverride?.sex ?? profile?.gender) || '',
          medical_history: history,
        };
      }
      console.debug('sending payload to backend', BACKEND_URL + '/chat', payload);
      const response = await fetch(`${BACKEND_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!response.ok) {
        const text = await response.text();
        throw new Error(`Backend error ${response.status}: ${text}`);
      }
      let aiResponse =
        "I apologize, but I couldn't process your request. Please try again.";
      let chatResp: any = null;
      chatResp = await response.json();
      aiResponse = chatResp.reply || aiResponse;
      // store updated interview state
      if (sid && chatResp.updated_interview_state) {
        get().setInterviewState(sid, chatResp.updated_interview_state);
      }
      get().setLastChatResponse({
        reply: chatResp.reply || '',
        blocks: chatResp.blocks || [],
        updated_interview_state: chatResp.updated_interview_state,
        interview_complete: chatResp.interview_complete || false,
        conditions: chatResp.conditions || [],
        triage: chatResp.triage || null,
      });

      // save ai message; embed blocks if present
      let contentToSave = aiResponse;
      if (chatResp && chatResp.blocks && chatResp.blocks.length > 0) {
        contentToSave = '__BLOCKS__' + JSON.stringify(chatResp.blocks);
      }
      await get().addMessage({
        session_id: sid,
        user_id: user.id,
        role: 'ai',
        content: contentToSave,
        file_url: null,
      });

      // if interview complete append summary as another ai message
      if (chatResp && chatResp.interview_complete) {
        let summary = 'Interview complete.';
        if (chatResp.conditions && chatResp.conditions.length) {
          summary +=
            ' Possible conditions: ' +
            chatResp.conditions
              .map((c: any) => `${c.name} (${(c.probability * 100).toFixed(0)}%)`)
              .join(', ');
        }
        if (chatResp.triage) {
          summary +=
            ' Triage: ' +
            chatResp.triage.level +
            (chatResp.triage.advice ? ` - ${chatResp.triage.advice}` : '');
        }
        await get().addMessage({
          session_id: sid,
          user_id: user.id,
          role: 'ai',
          content: summary,
          file_url: null,
        });
      }

      set({ sendingMessage: false });
      return sid!;
    } catch (err: any) {
      console.error('sendMessage error:', err);
      set({ sendingMessage: false });
      throw err;
    }
  },
}));
