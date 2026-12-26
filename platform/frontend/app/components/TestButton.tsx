"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Difficulty, Tier } from "../lib/types";

interface Props {
  tier: Tier;
  targetId: string;
  label: string;
  /** Left out, both come from Settings. */
  difficulty?: Difficulty;
  interview?: boolean;
  quiet?: boolean;
  disabled?: boolean;
}

export default function TestButton({ tier, targetId, label, difficulty, interview, quiet = false, disabled = false }: Props) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function start() {
    setBusy(true);
    setError("");
    try {
      const res = await fetch("/api/boss/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tier, target_id: targetId, difficulty, interview }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail ?? "The test could not start.");
      router.push(`/test/${data.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The test could not start.");
      setBusy(false);
    }
  }

  return (
    <span className="inline-flex flex-col items-start gap-1">
      <button onClick={start} disabled={busy || disabled} className={quiet ? "btn-quiet" : "btn-primary"}>
        {busy ? "Starting…" : label}
      </button>
      {error && <span role="alert" className="text-xs text-red-400">{error}</span>}
    </span>
  );
}
