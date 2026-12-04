import React from "react";
import { cn } from "@/lib/cn";
const base = "w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500";
export function Input({ label, className, id, ...props }: React.InputHTMLAttributes<HTMLInputElement> & { label?: string }) {
  const fid = id ?? props.name;
  return (
    <label className="block space-y-1" htmlFor={fid}>
      {label && <span className="text-sm font-medium text-slate-300">{label}</span>}
      <input id={fid} {...props} className={cn(base, className)} />
    </label>
  );
}
export function Textarea({ label, className, id, ...props }: React.TextareaHTMLAttributes<HTMLTextAreaElement> & { label?: string }) {
  const fid = id ?? props.name;
  return (
    <label className="block space-y-1" htmlFor={fid}>
      {label && <span className="text-sm font-medium text-slate-300">{label}</span>}
      <textarea id={fid} {...props} className={cn(base, "min-h-[88px]", className)} />
    </label>
  );
}
export function Select({ label, className, id, children, ...props }: React.SelectHTMLAttributes<HTMLSelectElement> & { label?: string }) {
  const fid = id ?? props.name;
  return (
    <label className="block space-y-1" htmlFor={fid}>
      {label && <span className="text-sm font-medium text-slate-300">{label}</span>}
      <select id={fid} {...props} className={cn(base, className)}>{children}</select>
    </label>
  );
}
