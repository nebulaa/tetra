"use client";
import { useRef, useState } from "react";

export default function ExportImport() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [message, setMessage] = useState("");

  async function handleImport(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (!window.confirm("Restoring replaces all current progress with the archive. Continue?")) return;
    const form = new FormData();
    form.append("file", file);
    const res = await fetch("/api/progress/import", { method: "POST", body: form });
    if (res.ok) window.location.reload();
    else setMessage((await res.json().catch(() => ({}))).detail ?? "That file could not be restored.");
  }

  return (
    <div className="flex flex-wrap items-center gap-3">
      <a href="/api/progress/export" download="tetra-progress.zip" className="btn-quiet">Download progress</a>
      <button onClick={() => fileRef.current?.click()} className="btn-quiet">Restore</button>
      <input ref={fileRef} type="file" accept=".zip" className="hidden" onChange={handleImport} />
      {message && <span role="alert" className="text-sm text-red-400">{message}</span>}
    </div>
  );
}
