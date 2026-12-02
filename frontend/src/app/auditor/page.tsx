"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Brand } from "@/components/brand";
import { apiRequest, ApiError } from "@/lib/api";

export default function AuditorPage() {
  const router = useRouter();
  const [name, setName] = useState("Auditor");
  const [error, setError] = useState("");
  useEffect(() => {
    apiRequest<{ user: { full_name: string } }>("/api/v1/auditor/profile")
      .then((data) => setName(data.user.full_name))
      .catch((cause) => {
        setError(cause instanceof ApiError ? cause.message : "Could not load auditor account.");
        if (cause instanceof ApiError && cause.status === 401) router.replace("/login");
        if (cause instanceof ApiError && cause.status === 403) router.replace("/voter/dashboard");
      });
  }, [router]);
  return <main className="portal-shell"><aside className="portal-sidebar"><Brand compact /><div className="portal-label">AUDITOR PORTAL</div><nav><span className="portal-nav-active">◈ &nbsp; Auditor profile</span><span className="portal-nav-muted">▤ &nbsp; Merkle checks · Later phase</span></nav></aside><section className="portal-main"><div className="eyebrow">INDEPENDENT REVIEW</div><h1>Welcome, <span>{name}.</span></h1><div className="portal-panel"><h2>Auditor workspace provisioned</h2><p>Phase 2 establishes the auditor role and access boundary. Election manifests, Merkle inclusion proofs and tamper-detection reports will be implemented in the audit phase.</p>{error && <div className="form-alert">{error}</div>}</div></section></main>;
}
