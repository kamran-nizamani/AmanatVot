"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/alert";
import { Table, Td } from "@/components/ui/table";
import { PageHeader, State } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const [eid, setEid] = useState("");
  const q = useAsync(() => api.voters(token), [token]);
  const [msg, setMsg] = useState<string | null>(null); const [err, setErr] = useState<string | null>(null);
  async function run(label: string, fn: () => Promise<unknown>) {
    setMsg(null); setErr(null);
    try { await fn(); setMsg(label); await q.reload(); } catch (x) { setErr((x as Error).message); }
  }
  return (
    <div className="space-y-4">
      <ElectionPicker value={eid} onChange={setEid} label="Grant eligibility for" />
      {msg && <Alert tone="success">{msg}</Alert>}{err && <Alert tone="error">{err}</Alert>}
      <State loading={q.loading} error={q.error}>
        <Table head={["Code", "Name", "Face", "Verification", "Actions"]}>
          {q.data?.voters.map((v) => (
            <tr key={v.id}>
              <Td>{v.student_or_voter_code}</Td><Td>{v.full_name}</Td>
              <Td><Badge tone={v.enrollment_status === "enrolled" ? "good" : "neutral"}>{v.enrollment_status}</Badge></Td>
              <Td>{v.fallback_approved ? <Badge tone="info">manual review approved</Badge> : v.fallback_requested ? <Badge tone="warn">manual review requested</Badge> : v.biometric_verified ? <Badge tone="good">biometric</Badge> : <Badge>none</Badge>}</Td>
              <Td>
                <div className="flex flex-wrap gap-2">
                  <Button variant="secondary" className="px-2 py-1" disabled={!eid} onClick={() => run(`${v.full_name} is eligible`, () => api.setEligibility(token, eid, v.id, true))}>Grant</Button>
                  <Button variant="ghost" className="px-2 py-1" disabled={!eid} onClick={() => run(`${v.full_name} eligibility revoked`, () => api.setEligibility(token, eid, v.id, false))}>Revoke</Button>
                  {v.fallback_requested && <Button className="px-2 py-1" onClick={() => run(`Manual review approved for ${v.full_name}`, () => api.approveFallback(token, v.id))}>Approve manual review</Button>}
                </div>
              </Td>
            </tr>
          ))}
        </Table>
      </State>
      <p className="text-xs text-slate-500">Approve manual review only after verifying the person&apos;s campus ID in person.</p>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Voter eligibility" subtitle="Eligibility and identity checks are held apart from ballots; this roster never shows how anyone voted." /><RequireRole roles={["admin"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
