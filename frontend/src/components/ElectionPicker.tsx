"use client";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { Select } from "@/components/ui/input";
import { useEffect } from "react";

export function ElectionPicker({ value, onChange, label = "Election" }: { value: string; onChange: (id: string) => void; label?: string }) {
  const q = useAsync(() => api.elections(), []);
  const list = q.data?.elections ?? [];
  useEffect(() => { if (!value && list.length) onChange(list[0].id); }, [value, list, onChange]);
  if (q.error) return <p className="text-sm text-rose-300">{q.error}</p>;
  return (
    <Select label={label} value={value} onChange={(e) => onChange(e.target.value)} className="max-w-md">
      {list.length === 0 && <option value="">No elections</option>}
      {list.map((e) => <option key={e.id} value={e.id}>{e.title} ({e.status})</option>)}
    </Select>
  );
}
