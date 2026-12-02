"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Brand } from "@/components/brand";
import { apiRequest, ApiError } from "@/lib/api";

type Me = { user: { full_name: string; email: string; role: string } };
type VoterRecord = { voter: { voter_identifier: string; status: string; submitted_at: string; reviewed_at: string | null; review_note: string | null } | null };

export default function VoterDashboard() {
  const router = useRouter();
  const [me, setMe] = useState<Me["user"] | null>(null);
  const [voter, setVoter] = useState<VoterRecord["voter"]>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([apiRequest<Me>("/api/v1/auth/me"), apiRequest<VoterRecord>("/api/v1/voters/me")])
      .then(([identity, record]) => {
        if (identity.user.role === "admin") return router.replace("/admin/voters");
        if (identity.user.role === "auditor") return router.replace("/auditor");
        setMe(identity.user);
        setVoter(record.voter);
      })
      .catch((cause) => {
        setError(cause instanceof ApiError ? cause.message : "Could not load your account.");
        if (cause instanceof ApiError && cause.status === 401) router.replace("/login");
      })
      .finally(() => setLoading(false));
  }, [router]);

  async function signOut() {
    await apiRequest("/api/v1/auth/logout", { method: "POST" });
    router.replace("/login");
  }

  return (
    <main className="portal-shell">
      <aside className="portal-sidebar"><Brand compact /><div className="portal-label">VOTER PORTAL</div><nav><span className="portal-nav-active">◈ &nbsp; Overview</span><span>▣ &nbsp; My registration</span><span className="portal-nav-muted">⌁ &nbsp; Face enrollment · Phase 3</span><span className="portal-nav-muted">▤ &nbsp; Elections · Coming later</span></nav><button className="portal-signout" onClick={signOut}>↗ &nbsp; Sign out</button></aside>
      <section className="portal-main">
        <div className="portal-topline"><div><div className="eyebrow">VOTER WORKSPACE</div><h1>Your account <span>overview.</span></h1></div><div className="portal-user">{me?.full_name ?? "Loading account…"}</div></div>
        {loading && <div className="portal-panel">Loading your secure account…</div>}
        {error && <div className="form-alert">{error}</div>}
        {!loading && voter && <>
          <div className="portal-stats"><article><small>ACCOUNT ROLE</small><strong>Voter</strong><span>Publicly registered account</span></article><article><small>ELIGIBILITY STATUS</small><strong className={`status-${voter.status}`}>{voter.status.toUpperCase()}</strong><span>Administrator review</span></article><article><small>VOTER IDENTIFIER</small><strong>{voter.voter_identifier}</strong><span>Synthetic campus identifier</span></article></div>
          <div className="portal-panel"><div className="panel-heading"><div><div className="eyebrow">REGISTRATION REVIEW</div><h2>{voter.status === "approved" ? "Your registration is approved." : voter.status === "rejected" ? "Registration needs attention." : "Your registration is in review."}</h2></div><span className={`status-pill status-pill-${voter.status}`}>{voter.status}</span></div><p>{voter.status === "pending" ? "An administrator must review your campus voter identifier before you can proceed to biometric enrollment. This protects election eligibility; face verification is not a substitute for identity approval." : voter.status === "approved" ? "Your campus eligibility record has been approved. Biometric enrollment and election participation will become available in the next development phases." : "Please review the administrator note below and contact the election administrator if you believe this decision is incorrect."}</p>{voter.review_note && <div className="review-note"><b>Administrator note</b><span>{voter.review_note}</span></div>}<div className="progress-row"><span>Phase 2 · Account and eligibility</span><span>Complete after review</span></div><div className="progress-track"><i style={{ width: voter.status === "approved" ? "100%" : voter.status === "rejected" ? "30%" : "65%" }} /></div></div>
          <div className="portal-panel portal-notice"><span className="notice-icon">ⓘ</span><div><b>Privacy by design</b><p>Your account and eligibility data are held separately from the future anonymous ballot store. No vote or candidate selection is recorded in this phase.</p></div></div>
        </>}
      </section>
    </main>
  );
}
