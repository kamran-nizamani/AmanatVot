"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { api, ApiError } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { FaceCapture } from "@/components/FaceCapture";
import { PageHeader } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const [msg, setMsg] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  async function enrol(a: string, b: string) {
    setBusy(true); setMsg(null);
    try {
      const r = await api.enrollFace(token, a, b);
      setMsg({ tone: "success", text: `Template enrolled (quality ${r.quality_score}, liveness ${r.pad_score}, backend ${r.embedding_backend}). No image was stored.` });
    } catch (e) {
      const d = e instanceof ApiError ? e.detail : null;
      setMsg({ tone: "error", text: typeof d === "object" && d ? `${(d as { error?: string }).error ?? "Enrollment rejected"}${(d as { flags?: string[] }).flags?.length ? ` (${(d as { flags: string[] }).flags.join(", ")})` : ""}` : (e as Error).message });
    } finally { setBusy(false); }
  }
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card title="Face enrolment"><FaceCapture onFrames={enrol} busy={busy} actionLabel="Capture and enrol" /></Card>
      <div className="space-y-4">
        {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
        <Alert tone="warn" title="Prototype biometric engine">Face matching alone is not proof of legal identity. Without validated ArcFace weights the server uses an OpenCV feature descriptor, so treat results as a research demo.</Alert>
      </div>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Voter enrolment" subtitle="Create your encrypted face template once. Raw images are discarded after the embedding is computed." /><RequireRole roles={["voter"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
