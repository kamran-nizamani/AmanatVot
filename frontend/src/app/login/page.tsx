"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { Brand } from "@/components/brand";
import { apiRequest, ApiError } from "@/lib/api";

type LoginResponse = { message: string; csrf_token: string; user: { role: string; full_name: string } };

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await apiRequest<LoginResponse>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      router.replace(result.user.role === "admin" ? "/admin/voters" : result.user.role === "auditor" ? "/auditor" : "/voter/dashboard");
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Sign in failed. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-shell">
      <div className="auth-top"><Brand compact /><Link href="/" className="auth-back">← Back to overview</Link></div>
      <section className="auth-card">
        <div className="eyebrow"><span className="status-dot" /> SECURE ACCOUNT ACCESS</div>
        <h1>Welcome <span>back.</span></h1>
        <p className="auth-intro">Sign in to continue to your AmanatVote workspace.</p>
        <form className="auth-form" onSubmit={submit}>
          <label>Email address<input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@university.edu" /></label>
          <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Enter your password" /></label>
          {error && <div className="form-alert" role="alert">{error}</div>}
          <button className="button button-primary auth-submit" disabled={busy}>{busy ? "Signing in…" : "Sign in securely"}<span>→</span></button>
        </form>
        <p className="auth-switch">New to AmanatVote? <Link href="/register">Create voter account</Link></p>
        <div className="auth-footnote">Accounts are assigned roles by the system. Public registration cannot create administrator or auditor accounts.</div>
      </section>
      <div className="auth-bottom">AMANATVOTE / PRIVACY-FIRST ELECTION RESEARCH</div>
    </main>
  );
}
