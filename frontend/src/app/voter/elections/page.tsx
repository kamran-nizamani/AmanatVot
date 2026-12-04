"use client";
import Link from "next/link";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { loadCredential, loadReceipt } from "@/lib/credential";
import { Card } from "@/components/ui/card";
import { PageHeader, State, StatusBadge } from "@/components/Bits";

function Body() {
  const q = useAsync(() => api.elections(), []);
  return (
    <State loading={q.loading} error={q.error}>
      <div className="space-y-3">
        {q.data?.elections.length === 0 && <p className="text-sm text-slate-400">No elections yet.</p>}
        {q.data?.elections.map((e) => {
          const cred = loadCredential(e.id), receipt = loadReceipt(e.id);
          return (
            <Card key={e.id}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div><h3 className="font-semibold text-white">{e.title}</h3><p className="text-sm text-slate-400">{e.description}</p></div>
                <div className="flex items-center gap-3">
                  <StatusBadge status={e.status} />
                  {e.status === "open" && !receipt && (cred
                    ? <Link className="text-sm text-emerald-400 hover:underline" href={`/voter/ballot?election=${e.id}`}>Vote →</Link>
                    : <Link className="text-sm text-emerald-400 hover:underline" href={`/voter/credential?election=${e.id}`}>Get credential →</Link>)}
                  {receipt && <Link className="text-sm text-emerald-400 hover:underline" href={`/voter/receipt?election=${e.id}`}>View receipt</Link>}
                </div>
              </div>
            </Card>
          );
        })}
      </div>
    </State>
  );
}
export default function Page() {
  return (<><PageHeader title="Available elections" /><RequireRole roles={["voter"]}>{() => <Body />}</RequireRole></>);
}
