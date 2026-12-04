"use client";
import { Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { loadReceipt } from "@/lib/credential";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { PageHeader } from "@/components/Bits";

function Body() {
  const id = useSearchParams().get("election") ?? "";
  const r = id ? loadReceipt(id) : null;
  if (!r) return <Alert tone="warn">No receipt found in this browser.</Alert>;
  return (
    <Card title="Your ballot was accepted">
      <p className="text-sm text-slate-300">Receipt (a hash commitment to your encrypted ballot; it does not reveal your choice):</p>
      <code className="mt-2 block break-all rounded bg-slate-950 p-3 text-xs text-emerald-300">{r.commitment}</code>
      <p className="mt-3 text-sm text-slate-400">Time bucket: {r.submitted_at_bucket}. Save the receipt, then <Link className="text-emerald-400 underline" href={`/voter/receipt?election=${id}`}>verify its inclusion</Link> after the batch is sealed.</p>
      <Alert tone="info" className="mt-4">Anyone who sees this receipt can confirm your ballot is in the log, so don&apos;t share it if you want to keep your participation private. The system makes no receipt-freeness or coercion-resistance claim.</Alert>
    </Card>
  );
}
export default function Page() {
  return (<><PageHeader title="Vote confirmation" /><Suspense><Body /></Suspense></>);
}
