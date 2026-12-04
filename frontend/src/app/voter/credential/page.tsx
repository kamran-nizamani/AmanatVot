"use client";
import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { RequireRole } from "@/lib/auth";
import { ApiError } from "@/lib/api";
import { loadCredential, obtainCredential } from "@/lib/credential";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const electionId = useSearchParams().get("election") ?? "";
  const [have, setHave] = useState(() => !!electionId && !!loadCredential(electionId));
  const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null);
  if (!electionId) return <Alert tone="warn">Choose an election first. <Link className="underline" href="/voter/elections">Back to elections</Link></Alert>;
  async function go() {
    setBusy(true); setErr(null);
    try { await obtainCredential(token, electionId); setHave(true); }
    catch (e) { setErr(e instanceof ApiError && e.status === 409 ? "A credential was already issued to you for this election. It can only be issued once; if you lost it from this browser, contact an administrator." : (e as Error).message); }
    finally { setBusy(false); }
  }
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card title="Blind credential" description="Your browser creates a random token, blinds it, and asks the issuer to sign the blinded value. The issuer confirms you are eligible but never sees the token it signed.">
        {have ? (
          <div className="space-y-3"><Alert tone="success">Credential stored in this browser for this election.</Alert><Link href={`/voter/ballot?election=${electionId}`} className="text-emerald-400 hover:underline">Continue to ballot →</Link></div>
        ) : (
          <div className="space-y-3">{err && <Alert tone="error">{err}</Alert>}<Button onClick={go} disabled={busy}>{busy ? "Generating…" : "Generate anonymous credential"}</Button></div>
        )}
      </Card>
      <Alert tone="warn" title="Keep this browser">The credential lives only in this browser&apos;s local storage. Clearing site data before you vote means you cannot vote, because it is issued once per election. It is a bearer credential, so anyone with this browser profile could use it.</Alert>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Anonymous credential" subtitle="One credential per eligible voter per election, issued with RSA blind signatures." /><RequireRole roles={["voter"]}>{(s) => <Suspense><Body token={s.token} /></Suspense>}</RequireRole></>);
}
