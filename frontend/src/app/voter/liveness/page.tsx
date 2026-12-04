"use client";
import { useState } from "react";
import Link from "next/link";
import { RequireRole } from "@/lib/auth";
import { api, ApiError } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { FaceCapture } from "@/components/FaceCapture";
import { PageHeader } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const [msg, setMsg] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  async function verify(a: string, b: string) {
    setBusy(true); setMsg(null);
    try {
      const r = await api.verifyFace(token, a, b);
      setMsg({ tone: "success", text: `Verified. Match ${r.similarity_score}, liveness ${r.pad_score}, quality ${r.quality_score}.` });
    } catch (e) {
      const d = e instanceof ApiError ? (e.detail as { decision?: string; pad_flags?: string[] } | string) : null;
      if (e instanceof ApiError && e.status === 429) setMsg({ tone: "error", text: "Too many failed attempts. Please use the manual-review fallback." });
      else if (d && typeof d === "object") setMsg({ tone: "error", text: `Not accepted: ${d.decision?.replace("rejected_", "") ?? "rejected"}${d.pad_flags?.length ? ` (${d.pad_flags.join(", ")})` : ""}. You can retry or use the fallback.` });
      else setMsg({ tone: "error", text: (e as Error).message });
    } finally { setBusy(false); }
  }
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card title="Liveness challenge" description="Two frames are taken about a second apart. Look at the camera, then turn your head slightly or blink when prompted.">
        <FaceCapture onFrames={verify} busy={busy} actionLabel="Start liveness check" />
      </Card>
      <div className="space-y-4">
        {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
        <Alert tone="info">Can&apos;t use a camera, or keep failing? <Link className="underline" href="/voter/verify">Request accessible manual review</Link>.</Alert>
      </div>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Face verification and liveness" subtitle="Checks image quality, presentation-attack cues (print, screen, replay) and face match before you can obtain a credential." /><RequireRole roles={["voter"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
