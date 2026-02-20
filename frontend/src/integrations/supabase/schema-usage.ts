// Schema Usage Guide: Complete Examples
// This file demonstrates how to use your Supabase schema in your app

import { supabase } from "./client";
import type { Database, Tables } from "./types";

// Type shortcuts for cleaner code
export type Profile = Tables<"profiles">;
export type ChatSession = Tables<"chat_sessions">;
export type ChatMessage = Tables<"chat_messages">;

// ============================================
// 1. PROFILES TABLE - Medical Information
// ============================================

export const profileService = {
  // Get user's profile
  async getProfile(userId: string) {
    const { data, error } = await supabase
      .from("profiles")
      .select("*")
      .eq("user_id", userId)
      .maybeSingle(); // Handle case where profile doesn't exist

    if (error) throw error;

    if (!data) {
      // Create profile if it doesn't exist
      const user = await supabase.auth.getUser();
      const fullName =
        user.data?.user?.user_metadata?.full_name ||
        user.data?.user?.user_metadata?.name ||
        user.data?.user?.email ||
        "User";

      const { data: newProfile, error: createError } = await supabase
        .from("profiles")
        .insert({
          user_id: userId,
          full_name: fullName,
          onboarding_complete: false,
        })
        .select()
        .single();

      if (createError) throw createError;
      return newProfile;
    }

    return data;
  },

  // Update profile
  async updateProfile(userId: string, updates: Partial<Profile>) {
    const { data, error } = await supabase
      .from("profiles")
      .update(updates)
      .eq("user_id", userId)
      .select()
      .single();

    if (error) throw error;
    return data;
  },

  // Complete onboarding
  async completeOnboarding(userId: string, medicalInfo: Partial<Profile>) {
    const { data, error } = await supabase
      .from("profiles")
      .update({
        ...medicalInfo,
        onboarding_complete: true,
        updated_at: new Date().toISOString(),
      })
      .eq("user_id", userId)
      .select()
      .single();

    if (error) throw error;
    return data;
  },
};

// ============================================
// 2. CHAT SESSIONS - User Chat Sessions
// ============================================

export const sessionService = {
  // Create new chat session
  async createSession(userId: string, title: string = "New Chat") {
    const { data, error } = await supabase
      .from("chat_sessions")
      .insert({
        user_id: userId,
        title,
      })
      .select()
      .single();

    if (error) throw error;
    return data;
  },

  // Get all sessions for user
  async getUserSessions(userId: string) {
    const { data, error } = await supabase
      .from("chat_sessions")
      .select("*")
      .eq("user_id", userId)
      .order("updated_at", { ascending: false });

    if (error) throw error;
    return data;
  },

  // Get single session
  async getSession(sessionId: string) {
    const { data, error } = await supabase
      .from("chat_sessions")
      .select("*")
      .eq("id", sessionId)
      .single();

    if (error) throw error;
    return data;
  },

  // Update session title
  async updateSessionTitle(sessionId: string, title: string) {
    const { data, error } = await supabase
      .from("chat_sessions")
      .update({ title })
      .eq("id", sessionId)
      .select()
      .single();

    if (error) throw error;
    return data;
  },

  // Delete session
  async deleteSession(sessionId: string) {
    const { error } = await supabase
      .from("chat_sessions")
      .delete()
      .eq("id", sessionId);

    if (error) throw error;
  },
};

// ============================================
// 3. CHAT MESSAGES - Messages in Sessions
// ============================================

export const messageService = {
  // Add message to session
  async addMessage(
    sessionId: string,
    userId: string,
    role: "user" | "ai",
    content: string,
    fileUrl?: string,
  ) {
    const { data, error } = await supabase
      .from("chat_messages")
      .insert({
        session_id: sessionId,
        user_id: userId,
        role,
        content,
        file_url: fileUrl || null,
      })
      .select()
      .single();

    if (error) throw error;
    return data;
  },

  // Get all messages in session
  async getSessionMessages(sessionId: string) {
    const { data, error } = await supabase
      .from("chat_messages")
      .select("*")
      .eq("session_id", sessionId)
      .order("created_at", { ascending: true });

    if (error) throw error;
    return data;
  },

  // Stream messages (for real-time updates)
  subscribeToMessages(
    sessionId: string,
    callback: (message: ChatMessage) => void,
  ) {
    const subscription = supabase
      .channel(`chat_messages:${sessionId}`)
      .on(
        "postgres_changes",
        {
          event: "*",
          schema: "public",
          table: "chat_messages",
          filter: `session_id=eq.${sessionId}`,
        },
        (payload) => {
          if (payload.new) callback(payload.new as ChatMessage);
        },
      )
      .subscribe();

    return subscription;
  },

  // Delete message
  async deleteMessage(messageId: string) {
    const { error } = await supabase
      .from("chat_messages")
      .delete()
      .eq("id", messageId);

    if (error) throw error;
  },
};

// ============================================
// 4. COMBINED OPERATIONS
// ============================================

export const combinedService = {
  // Get session with all messages
  async getSessionWithMessages(sessionId: string) {
    const { data: session, error: sessionError } = await supabase
      .from("chat_sessions")
      .select("*")
      .eq("id", sessionId)
      .single();

    if (sessionError) throw sessionError;

    const { data: messages, error: messagesError } = await supabase
      .from("chat_messages")
      .select("*")
      .eq("session_id", sessionId)
      .order("created_at", { ascending: true });

    if (messagesError) throw messagesError;

    return { session, messages };
  },

  // Get user's full data
  async getUserFullData(userId: string) {
    const { data: profile, error: profileError } = await supabase
      .from("profiles")
      .select("*")
      .eq("user_id", userId)
      .single();

    if (profileError) throw profileError;

    const { data: sessions, error: sessionsError } = await supabase
      .from("chat_sessions")
      .select(
        `
        *,
        chat_messages (*)
      `,
      )
      .eq("user_id", userId)
      .order("updated_at", { ascending: false });

    if (sessionsError) throw sessionsError;

    return { profile, sessions };
  },
};
