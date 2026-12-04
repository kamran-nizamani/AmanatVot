"use client";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/alert";

/** Captures two frames ~1.2 s apart (the backend's motion/liveness cue). Frames stay in memory only. */
export function FaceCapture({ onFrames, busy, actionLabel }: { onFrames: (a: string, b: string) => void | Promise<void>; busy?: boolean; actionLabel: string }) {
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const [state, setState] = useState<"idle" | "ready" | "capturing">("idle");
  const [err, setErr] = useState<string | null>(null);
  const [prompt, setPrompt] = useState<string | null>(null);

  const stop = useCallback(() => { stream.current?.getTracks().forEach((t) => t.stop()); stream.current = null; }, []);
  useEffect(() => stop, [stop]);

  async function start() {
    setErr(null);
    if (!navigator.mediaDevices?.getUserMedia) { setErr("Camera access is not available in this browser. Use the accessible manual-review fallback."); return; }
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480, facingMode: "user" }, audio: false });
      if (video.current) { video.current.srcObject = stream.current; await video.current.play(); }
      setState("ready");
    } catch {
      setErr("Camera permission was denied or no camera was found. You can request the accessible manual-review fallback instead.");
    }
  }
  function grab(): string {
    const v = video.current!;
    const c = document.createElement("canvas");
    c.width = v.videoWidth || 640; c.height = v.videoHeight || 480;
    c.getContext("2d")!.drawImage(v, 0, 0, c.width, c.height);
    return c.toDataURL("image/jpeg", 0.92).split(",")[1];
  }
  async function capture() {
    setState("capturing");
    setPrompt("Look at the camera…");
    const a = grab();
    await new Promise((r) => setTimeout(r, 400));
    setPrompt("Now turn your head slightly or blink…");
    await new Promise((r) => setTimeout(r, 900));
    const b = grab();
    setPrompt(null); setState("ready");
    await onFrames(a, b);
  }
  return (
    <div className="space-y-3">
      <div className="overflow-hidden rounded-xl border border-slate-800 bg-black">
        <video ref={video} playsInline muted aria-label="Camera preview" className="aspect-[4/3] w-full object-cover [transform:scaleX(-1)]" />
      </div>
      {prompt && <Alert tone="info">{prompt}</Alert>}
      {err && <Alert tone="error">{err}</Alert>}
      <div className="flex flex-wrap gap-2">
        {state === "idle" && <Button onClick={start}>Turn on camera</Button>}
        {state !== "idle" && <Button onClick={capture} disabled={busy || state === "capturing"}>{actionLabel}</Button>}
        {state !== "idle" && <Button variant="ghost" onClick={() => { stop(); setState("idle"); }}>Turn off camera</Button>}
      </div>
      <p className="text-xs text-slate-500">Images are processed in memory to compute an embedding and are not stored.</p>
    </div>
  );
}
