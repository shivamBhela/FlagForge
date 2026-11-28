"use client";

import React, { createContext, useCallback, useContext, useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { ApiError, api } from "./api";

interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_superuser: boolean;
}

interface Organization {
  id: string;
  name: string;
  slug: string;
  role: string;
  created_at: string;
}

interface AuthContextType {
  user: User | null;
  organizations: Organization[];
  currentOrg: Organization | null;
  isLoading: boolean;
  setCurrentOrg: (org: Organization) => void;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
  refreshOrganizations: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [currentOrg, setCurrentOrg] = useState<Organization | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const clearSession = useCallback(() => {
    localStorage.removeItem("ff_access_token");
    localStorage.removeItem("ff_refresh_token");
    localStorage.removeItem("ff_current_org_id");
    setUser(null);
    setOrganizations([]);
    setCurrentOrg(null);
  }, []);

  const loadUserData = async () => {
    try {
      const token = localStorage.getItem("ff_access_token");
      if (!token) {
        setIsLoading(false);
        return;
      }
      const profile = await api.auth.me();
      setUser(profile);

      const orgs = await api.organizations.list();
      setOrganizations(orgs);

      // Restore previously selected org or select first available
      const savedOrgId = localStorage.getItem("ff_current_org_id");
      const matched = orgs.find((o) => o.id === savedOrgId);
      if (matched) {
        setCurrentOrg(matched);
      } else if (orgs.length > 0) {
        setCurrentOrg(orgs[0]);
        localStorage.setItem("ff_current_org_id", orgs[0].id);
      }
    } catch (err) {
      // A transient/aborted organization request must not invalidate a good
      // session. Clear persisted credentials only when the API rejects the
      // access token itself.
      if (err instanceof ApiError && err.status === 401) clearSession();
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    let ignore = false;
    const restoreSession = async () => {
      try {
        const token = localStorage.getItem("ff_access_token");
        if (!token) return;
        const [profile, orgs] = await Promise.all([
          api.auth.me(),
          api.organizations.list(),
        ]);
        if (ignore) return;
        setUser(profile);
        setOrganizations(orgs);
        const savedOrgId = localStorage.getItem("ff_current_org_id");
        const matched = orgs.find((org) => org.id === savedOrgId);
        const selectedOrg = matched ?? orgs[0] ?? null;
        setCurrentOrg(selectedOrg);
        if (selectedOrg && selectedOrg.id !== savedOrgId) {
          localStorage.setItem("ff_current_org_id", selectedOrg.id);
        }
      } catch (error) {
        if (!ignore && error instanceof ApiError && error.status === 401) clearSession();
      } finally {
        if (!ignore) setIsLoading(false);
      }
    };
    void restoreSession();
    return () => {
      ignore = true;
    };
  }, [clearSession]);

  const handleSetCurrentOrg = (org: Organization) => {
    setCurrentOrg(org);
    localStorage.setItem("ff_current_org_id", org.id);
  };

  const login = async (email: string, password: string) => {
    const tokens = await api.auth.login({ email, password });
    localStorage.setItem("ff_access_token", tokens.access_token);
    localStorage.setItem("ff_refresh_token", tokens.refresh_token);
    await loadUserData();
  };

  const register = async (email: string, password: string, fullName: string) => {
    await api.auth.register({ email, password, full_name: fullName });
    await login(email, password);
  };

  const logout = () => {
    clearSession();
    router.replace("/login");
  };

  const refreshOrganizations = async () => {
    try {
      const orgs = await api.organizations.list();
      setOrganizations(orgs);
      if (orgs.length > 0 && !currentOrg) {
        handleSetCurrentOrg(orgs[0]);
      }
    } catch (err) {
      console.error("Failed to refresh organizations", err);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        organizations,
        currentOrg,
        isLoading,
        setCurrentOrg: handleSetCurrentOrg,
        login,
        register,
        logout,
        refreshOrganizations,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
