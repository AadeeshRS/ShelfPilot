import type { Session, SupabaseClient } from "@supabase/supabase-js";
import { useEffect, useState } from "react";
import { apiClient } from "./index";

export function authenticatedClient(baseUrl: string, auth: SupabaseClient["auth"]) {
  return apiClient(baseUrl, {
    accessToken: async () => (await auth.getSession()).data.session?.access_token,
    refresh: async (stale) => {
      const current = (await auth.getSession()).data.session;
      if (!current) return undefined;
      if (current.access_token !== stale) return current.access_token;
      const { data, error } = await auth.refreshSession();
      if (error && error.status && [400, 401, 403].includes(error.status)) {
        await auth.signOut({ scope: "local" });
        return undefined;
      }
      return data.session?.access_token;
    },
  });
}

export function useSession(client: SupabaseClient | null) {
  const [session, setSession] = useState<Session | null | undefined>(undefined);
  useEffect(() => {
    if (!client) return;
    const { data } = client.auth.onAuthStateChange((_event, next) => setSession(next));
    return () => data.subscription.unsubscribe();
  }, [client]);
  return session;
}
