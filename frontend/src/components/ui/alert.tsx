import React from "react";
import { cn } from "@/lib/cn";
type Tone = "info" | "warn" | "error" | "success";
const tones: Record<Tone, string> = {
  info: "border-sky-800 bg-sky-950/60 text-sky-200", warn: "border-amber-800 bg-amber-950/60 text-amber-200",
  error: "border-rose-800 bg-rose-950/60 text-rose-200", success: "border-emerald-800 bg-emerald-950/60 text-emerald-200",
};
export function Alert({ tone = "info", title, children, className }: { tone?: Tone; title?: string; children?: React.ReactNode; className?: string }) {
  return (
    <div role={tone === "error" ? "alert" : "status"} className={cn("rounded-lg border px-4 py-3 text-sm", tones[tone], className)}>
      {title && <p className="font-semibold">{title}</p>}
      {children && <div className={title ? "mt-1" : ""}>{children}</div>}
    </div>
  );
}
