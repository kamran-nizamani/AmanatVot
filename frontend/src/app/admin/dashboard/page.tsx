"use client";
import Link from "next/link";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { Card } from "@/components/ui/card";
import { PageHeader, State } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const q = useAsync(async () => {
    const [el, vo, st] = await Promise.all([api.elections(), api.voters(token), api.stats(token)]);
    return { el: el.elections, vo: vo.voters, st: st.decisions };
  }, [token]);
  const d = q.data;
  const tile = (label: string, v: number | string, href: string) => (
    <Link href={href} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 hover:border-emerald-700">
      <p className="text-3xl font-bold text-white">{v}</p><p className="text-sm text-slate-400">{label}</p>
    </Link>
  );
  return (
    <State loading={q.loading} error={q.error}>
      {d && (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {tile("Elections", d.el.length, "/admin/elections")}
            {tile("Open now", d.el.filter((e) => e.status === "open").length, "/admin/management")}
            {tile("Registered voters", d.vo.length, "/admin/eligibility")}
            {tile("Manual reviews pending", d.vo.filter((v) => v.fallback_requested).length, "/admin/eligibility")}
          </div>
          <Card title="Biometric decisions logged"><p className="text-sm text-slate-300">{Object.keys(d.st).length ? Object.entries(d.st).map(([k, v]) => `${k}: ${v}`).join(" · ") : "No verification attempts yet."}</p></Card>
        </div>
      )}
    </State>
  );
}
export default function Page() {
  return (<><PageHeader title="Admin dashboard" subtitle="Aggregate operational view. No voter-linked vote data exists to display." /><RequireRole roles={["admin"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
