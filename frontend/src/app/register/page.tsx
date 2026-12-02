"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { Brand } from "@/components/brand";
import { apiRequest, ApiError } from "@/lib/api";

type RegisterResponse = { message: string; csrf_token: string };

export default function RegisterPage() {
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [voterIdentifier, setVoterIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [accepted, setAccepted] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await apiRequest<RegisterResponse>("/api/v1/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName,
          email,
          voter_identifier: voterIdentifier,
          password,
          privacy_policy_accepted: accepted,
        }),
      });
      sessionStorage.setItem("amanat-registration-message", result.message);
      router.replace("/login?registered=1");
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Registration failed. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-shell">
      <div className="auth-top"><Brand compact /><Link href="/" className="auth-back">← Back to overview</Link></div>
      <section className="auth-card auth-card-wide">
        <div className="eyebrow"><span className="status-dot" /> VOTER ACCOUNT ENROLLMENT</div>
        <h1>Create your <span>account.</span></h1>
        <p className="auth-intro">Submit your details for administrator eligibility review. Face enrollment is a separate step in a later phase.</p>
        <form className="auth-form" onSubmit={submit}>
          <label>Full name<input autoComplete="name" required minLength={2} maxLength={120} value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Your full name" /></label>
          <label>University email<input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@university.edu" /></label>
          <label>Campus voter identifier<input required minLength={4} maxLength={40} value={voterIdentifier} onChange={(e) => setVoterIdentifier(e.target.value.toUpperCase())} placeholder="e.g. DEMO-2026-001" /><small>Use a synthetic campus ID for this academic prototype. Do not enter a CNIC or national identity number.</small></label>
          <label>Password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="At least 12 characters" /><small>Use at least 12 characters. The server stores an Argon2id password hash.</small></label>
          <label className="consent-row"><input type="checkbox" checked={accepted} onChange={(e) => setAccepted(e.target.checked)} required /><span>I have read and accept the prototype privacy notice and understand that registration remains pending until reviewed.</span></label>
          {error && <div className="form-alert" role="alert">{error}</div>}
          <button className="button button-primary auth-submit" disabled={busy || !accepted}>{busy ? "Submitting…" : "Submit for eligibility review"}<span>→</span></button>
        </form>
        <p className="auth-switch">Already registered? <Link href="/login">Sign in</Link></p>
      </section>
      <div className="auth-bottom">AMANATVOTE / SYNTHETIC DEMO IDENTIFIERS ONLY</div>
    </main>
  );
}
