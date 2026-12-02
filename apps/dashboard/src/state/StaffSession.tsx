import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { createApiClient, type ApiClient } from '../api/client';
import { ReportsProvider } from './ReportsContext';
import { StaffSignIn } from '../components/StaffSignIn';

interface StaffSessionState {
  apiBaseUrl: string;
  signOut: () => void;
}

const StaffSessionContext = createContext<StaffSessionState | null>(null);

/**
 * Holds the shared staff API key in memory only (AGENTS.md rule 11). It is never written
 * to localStorage, sessionStorage or cookies, so reloading the page asks for it again.
 */
export function StaffSession({ apiBaseUrl, children }: { apiBaseUrl: string; children: ReactNode }) {
  const [client, setClient] = useState<ApiClient | null>(null);
  const [expired, setExpired] = useState(false);

  const signOut = useCallback(() => {
    setExpired(false);
    setClient(null);
  }, []);

  const onUnauthorized = useCallback(() => {
    setExpired(true);
    setClient(null);
  }, []);

  const value = useMemo(() => ({ apiBaseUrl, signOut }), [apiBaseUrl, signOut]);

  if (!client) {
    return (
      <StaffSignIn
        apiBaseUrl={apiBaseUrl}
        expired={expired}
        onSignedIn={(staffKey) => {
          setExpired(false);
          setClient(createApiClient(apiBaseUrl, staffKey));
        }}
      />
    );
  }

  return (
    <StaffSessionContext.Provider value={value}>
      <ReportsProvider client={client} onUnauthorized={onUnauthorized}>
        {children}
      </ReportsProvider>
    </StaffSessionContext.Provider>
  );
}

export function useStaffSession(): StaffSessionState {
  const ctx = useContext(StaffSessionContext);
  if (!ctx) throw new Error('useStaffSession must be used inside <StaffSession>.');
  return ctx;
}
