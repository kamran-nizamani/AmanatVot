"use client";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, ApiError, type ProofResponse } from "@/lib/api";
import { loadReceipt } from "@/lib/credential";
import { verifyProof } from "@/lib/merkle";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PageHeader, short } from "@/components/Bits";

function Body() {
  const election = useSearchParams().get("election") ?? "";
  const saved = election ? loadReceipt(election) : null;
  const [hash, setHash] = useState(saved?.commitment ?? "");
  const [res, setRes] = useState<{ ok: boolean; proof: ProofResponse } | null>(null);
  const [msg, setMsg] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  async function check() {
    setBusy(true); setMsg(null); setRes(null);
    try {
      const proof = await api.proof(hash.trim());
      setRes({ ok: await verifyProof(proof.commitment_hash, proof.proof, proof.merkle_root), proof });   // verified locally
    } catch (e) { setMsg(e instanceof ApiError && e.status === 404 ? "Not in a sealed batch yet. Batches are sealed when full or when an admin flushes them; try again later." : (e as Error).message); }
    finally { setBusy(false); }
  }
  return (
    <div className="max-w-2xl space-y-4">
      <Card title="Verify ballot inclusion">
        <div className="space-y-3">
          <Input label="Receipt commitment" name="hash" value={hash} onChange={(e) => setHash(e.target.value)} placeholder="64-hex receipt" />
          <Button onClick={check} disabled={busy || hash.trim().length < 16}>{busy ? "Checking…" : "Verify inclusion"}</Button>
        </div>
      </Card>
      {msg && <Alert tone="warn">{msg}</Alert>}
      {res && (res.ok
        ? <Alert tone="success" title="Included in a signed batch">Your browser recomputed the Merkle path to root {short(res.proof.merkle_root)} (batch leaf {res.proof.leaf_index + 1}).</Alert>
        : <Alert tone="error" title="Proof did not verify">The path does not hash to the published root.</Alert>)}
      <Alert tone="info">This proves your encrypted ballot is in the committed log. It does <b>not</b> prove the final tally was decrypted and counted correctly; that would need a verifiable-tally protocol this prototype does not implement.</Alert>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Receipt verification" /><Suspense><Body /></Suspense></>);
}
