"use client";
import { api, type Bundle } from "./api";
import { verifyBundle, type AuditReport } from "./auditor";
import { useAsync } from "./useAsync";

export function useBundle(electionId: string) {
  return useAsync<{ bundle: Bundle; report: AuditReport } | null>(async () => {
    if (!electionId) return null;
    const bundle = await api.exportBundle(electionId);
    return { bundle, report: await verifyBundle(bundle) };
  }, [electionId]);
}
