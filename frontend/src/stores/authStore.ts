import { create } from "zustand";
import { supabase } from "@/integrations/supabase/client";
import type { User, Session } from "@supabase/supabase-js";
import type { Tables } from "@/integrations/supabase/types";

type Profile = Tables<"profiles">;

interface AuthState {
  user: User | null;
  session: Session | null;
  profile: Profile | null;
  loading: boolean;
  setUser: (user: User | null) => void;
  setSession: (session: Session | null) => void;
  setProfile: (profile: Profile | null) => void;
  setLoading: (loading: boolean) => void;
  fetchProfile: (userId: string) => Promise<void>;
  signOut: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  session: null,
  profile: null,
  loading: true,
  setUser: (user) => set({ user }),
  setSession: (session) => set({ session }),
  setProfile: (profile) => set({ profile }),
  setLoading: (loading) => set({ loading }),
  fetchProfile: async (userId: string) => {
    try {
      // Try to get existing profile
      const { data, error } = await supabase
        .from("profiles")
        .select("*")
        .eq("user_id", userId)
        .maybeSingle(); // Returns null if no rows, instead of error

      if (error) throw error;

      if (data) {
        // Profile exists
        set({ profile: data });
      } else {
        // Profile doesn't exist, create it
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

        if (createError) {
          console.error("Error creating profile:", createError);
          set({ profile: null });
        } else {
          set({ profile: newProfile });
        }
      }
    } catch (error) {
      console.error("Error fetching profile:", error);
      set({ profile: null });
    }
  },
  signOut: async () => {
    await supabase.auth.signOut();
    set({ user: null, session: null, profile: null });
  },
}));
