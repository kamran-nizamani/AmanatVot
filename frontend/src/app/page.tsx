import Link from "next/link";
import { Card } from "@/components/ui/card";

export default function LandingPage() {
  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-emerald-900/50 bg-gradient-to-br from-slate-900 to-slate-950 p-8">
        <p className="text-xs font-semibold uppercase tracking-widest text-emerald-400">Research Prototype · Campus E-Voting</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">AmanatVote: Privacy-Preserving, Biometric-Gated & Independently Auditable Voting</h1>
        <p className="mt-3 max-w-3xl text-slate-300">
          Separates voter identity from cast ballots via 2048-bit Blind RSA credentials, enforces atomic one-time nullifiers,
          mitigates timing-correlation leakage with shuffled batching, and publishes Ed25519-signed Merkle inclusion checkpoints.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/voter/dashboard" className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500">Voter Portal</Link>
          <Link href="/auditor/dashboard" className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-200 hover:border-emerald-500">Independent Auditor</Link>
          <Link href="/research/reports" className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-200 hover:border-emerald-500">Experimental Benchmarks</Link>
        </div>
      </section>
      <div className="grid gap-4 md:grid-cols-3">
        <Card title="1. Biometric + PAD Gateway"><p className="text-sm text-slate-400">Quality gating, multi-cue FFT/texture/glare/motion PAD, AES-256-GCM encrypted templates, and accessible manual-review fallback.</p></Card>
        <Card title="2. Blind-Signed Credentials"><p className="text-sm text-slate-400">Browser-side BigInt blinding ensures the Credential Issuer verifies eligibility without ever seeing the unblinded token serial.</p></Card>
        <Card title="3. Merkle Inclusion Audit"><p className="text-sm text-slate-400">Domain-separated SHA-256 Merkle trees and Ed25519 checkpoints verified offline by a standalone Python auditor utility.</p></Card>
      </div>
    </div>
  );
}
