"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  apiFetch,
  clearSessionTokens,
  getStoredToken,
  setSessionTokens,
  setStoredCompanyId,
} from "./api";
import type { Company, MeResponse, User } from "./types";

interface AuthContextValue {
  user: User | null;
  activeCompany: Company | null;
  companies: Company[];
  roles: string[];
  permissions: Set<string>;
  loading: boolean;
  companyVersion: number;
  can: (perm: string) => boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  switchCompany: (companyId: number) => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [activeCompany, setActiveCompany] = useState<Company | null>(null);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [roles, setRoles] = useState<string[]>([]);
  const [permissions, setPermissions] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [companyVersion, setCompanyVersion] = useState(0);

  const applyMe = useCallback((me: MeResponse) => {
    setUser(me.user);
    setActiveCompany(me.active_company);
    setCompanies(me.accessible_companies);
    setRoles(me.roles);
    setPermissions(new Set(me.permissions));
    setStoredCompanyId(me.active_company.id);
  }, []);

  const refreshProfile = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setActiveCompany(null);
      setCompanies([]);
      setRoles([]);
      setPermissions(new Set());
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<MeResponse>("/auth/me");
      applyMe(me);
    } catch {
      clearSessionTokens();
      setUser(null);
      setActiveCompany(null);
    } finally {
      setLoading(false);
    }
  }, [applyMe]);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await apiFetch<{
        access_token: string;
        refresh_token: string;
        active_company_id: number;
      }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setSessionTokens(res.access_token, res.refresh_token, res.active_company_id);
      const me = await apiFetch<MeResponse>("/auth/me");
      applyMe(me);
      setCompanyVersion((v) => v + 1);
    },
    [applyMe]
  );

  const logout = useCallback(() => {
    clearSessionTokens();
    setUser(null);
    setActiveCompany(null);
    setCompanies([]);
    setRoles([]);
    setPermissions(new Set());
  }, []);

  const switchCompany = useCallback(
    async (companyId: number) => {
      const me = await apiFetch<MeResponse>(`/auth/switch-company/${companyId}`, {
        method: "POST",
      });
      applyMe(me);
      setCompanyVersion((v) => v + 1);
    },
    [applyMe]
  );

  const can = useCallback(
    (perm: string) => {
      if (!user) return false;
      return user.is_superuser || permissions.has(perm);
    },
    [user, permissions]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        activeCompany,
        companies,
        roles,
        permissions,
        loading,
        companyVersion,
        can,
        login,
        logout,
        switchCompany,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
