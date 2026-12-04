import React from "react";
import { cn } from "@/lib/cn";
type Tone = "neutral" | "good" | "warn" | "bad" | "info";
const tones: Record<Tone, string> = {
  neutral: "bg-slate-800 text-slate-300", good: "bg-emerald-900/60 text-emerald-300",
  warn: "bg-amber-900/60 text-amber-300", bad: "bg-rose-900/60 text-rose-300", info: "bg-sky-900/60 text-sky-300",
};
export function Badge({ tone = "neutral", children, className }: { tone?: Tone; children: React.ReactNode; className?: string }) {
  return <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium", tones[tone], className)}>{children}</span>;
}
