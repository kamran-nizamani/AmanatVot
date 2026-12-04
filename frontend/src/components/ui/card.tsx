import React from "react";
import { cn } from "@/lib/cn";
export function Card({ title, description, children, className }: { title?: string; description?: string; children?: React.ReactNode; className?: string }) {
  return (
    <section className={cn("rounded-xl border border-slate-800 bg-slate-900/70 p-5 shadow-sm", className)}>
      {title && <h3 className="text-lg font-semibold text-slate-100">{title}</h3>}
      {description && <p className="mt-1 text-sm text-slate-400">{description}</p>}
      {children && <div className={title || description ? "mt-4" : ""}>{children}</div>}
    </section>
  );
}
