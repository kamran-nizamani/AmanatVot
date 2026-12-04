"use client";
import Link from "next/link";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageHeader, State } from "@/components/Bits";

function Step({ done, label, href, cta }: { done: boolean; label: string; href: string; cta: string }) {
  return (
    <li className="flex items-center justify-between gap-3 rounded-lg border border-slate-800 p-3">
      <span className="flex items-center gap-2 text-sm"><Badge tone={done ? "good" : "neutral"}>{done ? "Done" : "To do"}</Badge>{label}</span>
      <Link href={href} className="text-sm text-emerald-400 hover:underline">{cta}</Link>
    </li>
  );
}
function Body({ token }: { token: string }) {
  const me = useAsync(() => api.me(token), [token]);
  const m = me.data;
  const cleared = Boolean(m && (m.biometric_verified || m.fallback_approved));
  return (
    <State loading={me.loading} error={me.error}>
      {m && (
        <div className="space-y-4">
          <Card title={`Welcome, ${m.full_name}`}>
            <ul className="space-y-2">
              <Step done={m.enrollment_status === "enrolled"} label="Enrol a face template (optional if using manual review)" href="/voter/enroll" cta="Enrol" />
              <Step done={cleared} label={m.fallback_approved ? "Cleared via accessible manual review" : "Verify identity (liveness + face match)"} href={m.biometric_verified ? "/voter/verify" : "/voter/liveness"} cta={cleared ? "Review" : "Verify"} />
              <Step done={false} label="Get an anonymous credential and vote" href="/voter/elections" cta="Elections" />
            </ul>
          </Card>
          {m.locked_until && <Card><p className="text-sm text-amber-300">Face verification is temporarily locked after repeated failures. Use the <Link className="underline" href="/voter/verify">manual-review fallback</Link>.</p></Card>}
        </div>
      )}
    </State>
  );
}
export default function Page() {
  return (<><PageHeader title="Voter dashboard" subtitle="Your eligibility gate. Nothing here is linked to how you vote." /><RequireRole roles={["voter"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
