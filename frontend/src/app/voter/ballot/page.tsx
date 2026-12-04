"use client";
import { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { loadCredential, saveReceipt, clearCredential } from "@/lib/credential";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { PageHeader, State } from "@/components/Bits";

function Body() {
  const electionId = useSearchParams().get("election") ?? "";
  const router = useRouter();
  const q = useAsync(async () => ({ cands: (await api.candidates(electionId)).candidates, election: (await api.elections()).elections.find((e) => e.id === electionId) }), [electionId]);
  const [choice, setChoice] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null);
  const cred = electionId ? loadCredential(electionId) : null;
  if (!electionId) return <Alert tone="warn">No election selected. <Link className="underline" href="/voter/elections">Back to elections</Link></Alert>;
  if (!cred) return <Alert tone="warn">You have no credential for this election in this browser. <Link className="underline" href={`/voter/credential?election=${electionId}`}>Get one</Link></Alert>;
  async function cast() {
    setBusy(true); setErr(null);
    try {
      // Anonymous call: no Authorization header, no cookies, no voter id.
      const r = await api.submitBallot({ election_id: electionId, token_serial: cred!.token_serial, unblinded_signature_hex: cred!.unblinded_signature_hex, candidate_id: choice });
      saveReceipt({ election_id: electionId, commitment: r.receipt_commitment, submitted_at_bucket: r.submitted_at_bucket });
      clearCredential(electionId);
      router.push(`/voter/confirmation?election=${electionId}`);
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  }
  return (
    <State loading={q.loading} error={q.error}>
      {q.data?.election?.status !== "open" ? <Alert tone="warn">This election is not open for voting.</Alert> : (
        <div className="max-w-2xl space-y-4">
          <Card title={q.data.election.title} description="Select one candidate. Your choice is encrypted to the tally key before storage.">
            <fieldset className="space-y-2">
              <legend className="sr-only">Candidates</legend>
              {q.data.cands.map((c) => (
                <label key={c.id} className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 ${choice === c.id ? "border-emerald-500 bg-emerald-950/30" : "border-slate-800"}`}>
                  <input type="radio" name="candidate" value={c.id} checked={choice === c.id} onChange={() => setChoice(c.id)} className="mt-1" />
                  <span><span className="font-medium text-white">{c.name}</span>{c.manifesto && <span className="block text-sm text-slate-400">{c.manifesto}</span>}</span>
                </label>
              ))}
            </fieldset>
          </Card>
          {err && <Alert tone="error">{err}</Alert>}
          <Button disabled={!choice || busy} onClick={cast}>{busy ? "Submitting…" : "Cast ballot"}</Button>
          <p className="text-xs text-slate-500">Submission carries no account token. Your network address is still visible to the ballot server; this prototype does not provide network anonymity.</p>
        </div>
      )}
    </State>
  );
}
export default function Page() {
  return (<><PageHeader title="Ballot" /><RequireRole roles={["voter"]}>{() => <Suspense><Body /></Suspense>}</RequireRole></>);
}
