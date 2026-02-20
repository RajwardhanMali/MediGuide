// Custom React Hooks for Supabase Data
import { useEffect, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

import {
  Profile,
  profileService,
  sessionService,
  ChatMessage,
  combinedService,
  messageService,
} from "@/integrations/supabase/schema-usage";

// ============================================
// PROFILE HOOKS
// ============================================

export function useProfile(userId: string | null) {
  return useQuery({
    queryKey: ["profile", userId],
    queryFn: () => (userId ? profileService.getProfile(userId) : null),
    enabled: !!userId,
  });
}

export function useUpdateProfile(userId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (updates: Partial<Profile>) =>
      profileService.updateProfile(userId, updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile", userId] });
    },
  });
}

export function useCompleteOnboarding(userId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (medicalInfo: Partial<Profile>) =>
      profileService.completeOnboarding(userId, medicalInfo),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile", userId] });
    },
  });
}

// ============================================
// CHAT SESSION HOOKS
// ============================================

export function useUserSessions(userId: string | null) {
  return useQuery({
    queryKey: ["sessions", userId],
    queryFn: () => (userId ? sessionService.getUserSessions(userId) : []),
    enabled: !!userId,
  });
}

export function useSession(sessionId: string | null) {
  return useQuery({
    queryKey: ["session", sessionId],
    queryFn: () => (sessionId ? sessionService.getSession(sessionId) : null),
    enabled: !!sessionId,
  });
}

export function useCreateSession(userId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (title: string = "New Chat") =>
      sessionService.createSession(userId, title),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sessions", userId] });
    },
  });
}

export function useUpdateSessionTitle(sessionId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (title: string) =>
      sessionService.updateSessionTitle(sessionId, title),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["session", sessionId] });
      // Invalidate sessions list too
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
    },
  });
}

export function useDeleteSession(sessionId: string, userId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => sessionService.deleteSession(sessionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sessions", userId] });
      queryClient.invalidateQueries({ queryKey: ["session", sessionId] });
    },
  });
}

// ============================================
// CHAT MESSAGE HOOKS
// ============================================

export function useSessionMessages(sessionId: string | null) {
  return useQuery({
    queryKey: ["messages", sessionId],
    queryFn: () =>
      sessionId ? messageService.getSessionMessages(sessionId) : [],
    enabled: !!sessionId,
  });
}

export function useAddMessage(sessionId: string, userId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      role,
      content,
      fileUrl,
    }: {
      role: "user" | "ai";
      content: string;
      fileUrl?: string;
    }) => messageService.addMessage(sessionId, userId, role, content, fileUrl),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["messages", sessionId] });
    },
  });
}

export function useDeleteMessage(messageId: string, sessionId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => messageService.deleteMessage(messageId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["messages", sessionId] });
    },
  });
}

// Real-time message subscription hook
export function useMessageSubscription(sessionId: string | null) {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!sessionId) return;

    const subscription = messageService.subscribeToMessages(
      sessionId,
      (message) => {
        queryClient.setQueryData(
          ["messages", sessionId],
          (old: ChatMessage[] | undefined) => {
            if (!old) return [message];
            return [...old, message];
          },
        );
      },
    );

    return () => {
      subscription?.unsubscribe();
    };
  }, [sessionId, queryClient]);
}

// ============================================
// COMBINED HOOKS
// ============================================

export function useSessionWithMessages(sessionId: string | null) {
  return useQuery({
    queryKey: ["session-messages", sessionId],
    queryFn: () =>
      sessionId ? combinedService.getSessionWithMessages(sessionId) : null,
    enabled: !!sessionId,
  });
}

export function useUserFullData(userId: string | null) {
  return useQuery({
    queryKey: ["user-full-data", userId],
    queryFn: () => (userId ? combinedService.getUserFullData(userId) : null),
    enabled: !!userId,
  });
}
