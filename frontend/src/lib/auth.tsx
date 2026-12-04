"use client";
import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, type Role } from "./api";

interface Session { token: string; role: Role; voterId: string | null }
interface AuthCtx {
  session: Session | null; ready: boolean;
  login: (email: string, password: string) => Promise<Session>; logout: () => void;
}
const Ctx = createContext<AuthCtx | null>(null);
const KEY = "amanatvote.session";
export const homeFor = (r: Role) => (r === "admin" ? "/admin/dashboard" : r === "auditor" ? "/auditor/dashboard" : r === "researcher" ? "/research/reports" : "/voter/dashboard");

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    try { const v = sessionStorage.getItem(KEY); if (v) setSession(JSON.parse(v)); } catch { /* storage unavailable */ }
    setReady(true);
  }, []);
  const login = useCallback(async (email: string, password: string) => {
    const r = await api.login(email, password);
    const s: Session = { token: r.access_token, role: r.role, voterId: r.voter_id };
    try { sessionStorage.setItem(KEY, JSON.stringify(s)); } catch { /* ignore */ }
    setSession(s);
    return s;
  }, []);
  const logout = useCallback(() => {
    try { sessionStorage.removeItem(KEY); } catch { /* ignore */ }
    setSession(null);
  }, []);
  return <Ctx.Provider value={{ session, ready, login, logout }}>{children}</Ctx.Provider>;
}
export function useAuth() {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth outside AuthProvider");
  return c;
}

/** Client-side route guard. The backend still enforces roles on every call. */
export function RequireRole({ roles, children }: { roles: Role[]; children: (s: Session) => React.ReactNode }) {
  const { session, ready } = useAuth();
  const router = useRouter();
  useEffect(() => { if (ready && !session) router.replace("/login"); }, [ready, session, router]);
  if (!ready || !session) return <p className="text-sm text-slate-400">Checking session…</p>;
  if (!roles.includes(session.role)) return <p className="text-sm text-rose-300">This area requires the {roles.join(" / ")} role.</p>;
  return <>{children(session)}</>;
}
