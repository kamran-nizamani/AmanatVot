"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/alert";
import { Table, Td } from "@/components/ui/table";
import { PageHeader, State, StatusBadge } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const q = useAsync(() => api.elections(), []);
  const [msg, setMsg] = useState<string | null>(null); const [err, setErr] = useState<string | null>(null);
  async function run(label: string, fn: () => Promise<unknown>) {
    setMsg(null); setErr(null);
    try { await fn(); setMsg(label); await q.reload(); } catch (x) { setErr((x as Error).message); }
  }
  return (
    <div className="space-y-4">
      {msg && <Alert tone="success">{msg}</Alert>}{err && <Alert tone="error">{err}</Alert>}
      <State loading={q.loading} error={q.error}>
        <div className="space-y-3">
          {q.data?.elections.map((e) => (
            <Card key={e.id}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3"><h3 className="font-semibold text-white">{e.title}</h3><StatusBadge status={e.status} /></div>
                <div className="flex flex-wrap gap-2">
                  {e.status === "draft" && <Button onClick={() => run(`Opened ${e.title}`, () => api.openElection(token, e.id))}>Open voting</Button>}
                  {e.status === "open" && <Button variant="secondary" onClick={() => run("Pending batch sealed", () => api.flushBatch(e.id))}>Seal pending batch</Button>}
                  {e.status === "open" && <Button variant="danger" onClick={() => { if (confirm("Close voting? This cannot be undone.")) void run(`Closed ${e.title}`, async () => { await api.flushBatch(e.id); await api.closeElection(token, e.id); }); }}>Close voting</Button>}
                  {e.status === "closed" && <Button onClick={() => run("Ballots decrypted and tallied", () => api.tally(token, e.id))}>Decrypt and tally</Button>}
                </div>
              </div>
            </Card>
          ))}
        </div>
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Election management" subtitle="Lifecycle: draft → open → closed → tallied." /><RequireRole roles={["admin"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
