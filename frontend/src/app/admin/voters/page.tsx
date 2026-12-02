"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Brand } from "@/components/brand";
import { apiRequest, ApiError } from "@/lib/api";

type Summary = { total_voters: number; pending_voters: number; approved_voters: number; rejected_voters: number };
type VoterItem = { voter_id: string; full_name: string; email: string; voter_identifier: string; status: string; submitted_at: string };

export default function AdminVotersPage() {
  const router = useRouter();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [items, setItems] = useState<VoterItem[]>([]);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [stats, queue] = await Promise.all([
        apiRequest<Summary>("/api/v1/admin/summary"),
        apiRequest<{ items: VoterItem[] }>("/api/v1/admin/voters?status=pending"),
      ]);
      setSummary(stats);
      setItems(queue.items);
      setError("");
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Could not load the admin queue.");
      if (cause instanceof ApiError && cause.status === 401) router.replace("/login");
      if (cause instanceof ApiError && cause.status === 403) router.replace("/voter/dashboard");
    }
  }, [router]);

  useEffect(() => { void load(); }, [load]);

  async function decide(id: string, decision: "approve" | "reject") {
    const note = decision === "reject" ? window.prompt("Reason for rejection (required):") : null;
    if (decision === "reject" && !note?.trim()) return;
    setBusyId(id);
    try {
      await apiRequest(`/api/v1/admin/voters/${id}/decision`, { method: "POST", body: JSON.stringify({ decision, note }) });
      await load();
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Could not update registration.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <main className="portal-shell">
      <aside className="portal-sidebar"><Brand compact /><div className="portal-label">ADMIN CONSOLE</div><nav><span className="portal-nav-active">◈ &nbsp; Voter review</span><span className="portal-nav-muted">▣ &nbsp; Elections · Later phase</span><span className="portal-nav-muted">⌁ &nbsp; Audit · Later phase</span></nav><button className="portal-signout" onClick={async () => { await apiRequest("/api/v1/auth/logout", { method: "POST" }); router.replace("/login"); }}>↗ &nbsp; Sign out</button></aside>
      <section className="portal-main">
        <div className="portal-topline"><div><div className="eyebrow">ADMINISTRATION / PHASE 2</div><h1>Voter <span>eligibility review.</span></h1></div><Link className="auth-back" href="/">Public overview ↗</Link></div>
        <div className="portal-stats">{summary && <><article><small>ALL REGISTRATIONS</small><strong>{summary.total_voters}</strong><span>Accounts created</span></article><article><small>AWAITING REVIEW</small><strong>{summary.pending_voters}</strong><span>Need administrator action</span></article><article><small>APPROVED / REJECTED</small><strong>{summary.approved_voters} / {summary.rejected_voters}</strong><span>Reviewed registrations</span></article></>}</div>
        <div className="portal-panel"><div className="panel-heading"><div><div className="eyebrow">ELIGIBILITY QUEUE</div><h2>Pending registrations</h2></div><button className="button button-outline button-small" onClick={() => void load()}>↻ Refresh</button></div>
          {error && <div className="form-alert">{error}</div>}
          {items.length === 0 ? <div className="empty-state">No pending voter registrations. New submissions will appear here.</div> : <div className="review-list">{items.map((item) => <article className="review-item" key={item.voter_id}><div className="review-person"><b>{item.full_name}</b><span>{item.email}</span><small>{item.voter_identifier} · Submitted {new Date(item.submitted_at).toLocaleString()}</small></div><div className="review-actions"><button disabled={busyId === item.voter_id} className="button button-primary button-small" onClick={() => void decide(item.voter_id, "approve")}>Approve</button><button disabled={busyId === item.voter_id} className="button button-outline button-small" onClick={() => void decide(item.voter_id, "reject")}>Reject</button></div></article>)}</div>}
        </div>
        <div className="portal-panel portal-notice"><span className="notice-icon">ⓘ</span><div><b>Review boundary</b><p>Approval confirms the campus eligibility record only. It does not perform face verification, issue an anonymous credential or create a voting entitlement for a particular election.</p></div></div>
      </section>
    </main>
  );
}
