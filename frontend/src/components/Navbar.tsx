"use client";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { useRouter } from "next/navigation";

const PUBLIC: [string, string][] = [["About", "/about"], ["Methodology", "/methodology"], ["Security", "/architecture"]];
const BY_ROLE: Record<string, [string, string][]> = {
  voter: [["Dashboard", "/voter/dashboard"], ["Elections", "/voter/elections"], ["Receipt", "/voter/receipt"]],
  admin: [["Dashboard", "/admin/dashboard"], ["Elections", "/admin/elections"], ["Eligibility", "/admin/eligibility"], ["Results", "/admin/results"]],
  auditor: [["Integrity", "/auditor/dashboard"], ["Inclusion", "/auditor/inclusion"], ["Export", "/auditor/export"]],
  researcher: [["Reports", "/research/reports"]],
};
export function Navbar() {
  const { session, logout, ready } = useAuth();
  const router = useRouter();
  const links = [...(session ? BY_ROLE[session.role] ?? [] : []), ...PUBLIC, ["Research", "/research/reports"] as [string, string]];
  return (
    <header className="border-b border-slate-800 bg-slate-950/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <Link href="/" className="text-lg font-bold tracking-tight text-emerald-400">AmanatVote</Link>
        <nav aria-label="Main" className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-300">
          {links.map(([label, href]) => <Link key={href + label} href={href} className="hover:text-emerald-400">{label}</Link>)}
          {ready && (session
            ? <Button variant="secondary" className="px-3 py-1" onClick={() => { logout(); router.push("/"); }}>Sign out</Button>
            : <Link href="/login" className="rounded-lg bg-emerald-600 px-3 py-1 font-medium text-white hover:bg-emerald-500">Sign in</Link>)}
        </nav>
      </div>
    </header>
  );
}
