"use client";
import { useState } from "react";
import Link from "next/link";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";
import { PageHeader, State } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const me = useAsync(() => api.me(token), [token]);
  const [reason, setReason] = useState(""); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const m = me.data;
  async function request() {
    setBusy(true); setErr(null);
    try { await api.requestFallback(token, reason); await me.reload(); } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  }
  return (
    <State loading={me.loading} error={me.error}>
      {m && (
        <div className="grid gap-4 md:grid-cols-2">
          <Card title="Verification status">
            <div className="space-y-2 text-sm">
              <p>Face template: <Badge tone={m.enrollment_status === "enrolled" ? "good" : "neutral"}>{m.enrollment_status}</Badge></p>
              <p>Biometric verification: <Badge tone={m.biometric_verified ? "good" : "neutral"}>{m.biometric_verified ? "verified" : "not yet"}</Badge></p>
              <p>Manual review: <Badge tone={m.fallback_approved ? "good" : m.fallback_requested ? "warn" : "neutral"}>{m.fallback_approved ? "approved" : m.fallback_requested ? "pending admin review" : "not requested"}</Badge></p>
              <p className="text-slate-400">Failed attempts: {m.failed_attempts}{m.locked_until ? " (locked for now)" : ""}</p>
              <Link href="/voter/liveness" className="inline-block pt-2 text-emerald-400 hover:underline">Start face verification →</Link>
            </div>
          </Card>
          <Card title="Accessible manual-review fallback" description="For people who cannot use a camera or whom the face check fails. An administrator verifies your campus ID in person, then approves you.">
            {m.fallback_approved ? <Alert tone="success">You are approved. Continue to the elections page.</Alert> : (
              <div className="space-y-3">
                <Textarea label="Why do you need manual review?" name="reason" value={reason} onChange={(e) => setReason(e.target.value)} />
                {err && <Alert tone="error">{err}</Alert>}
                <Button onClick={request} disabled={busy || reason.trim().length < 3}>Request manual review</Button>
              </div>
            )}
          </Card>
        </div>
      )}
    </State>
  );
}
export default function Page() {
  return (<><PageHeader title="Verification status" /><RequireRole roles={["voter"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
