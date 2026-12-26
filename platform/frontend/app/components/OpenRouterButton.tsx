"use client";
import { useState } from "react";
import { send } from "./SettingsForms";

/** Leaves the app for OpenRouter's approval page, which returns to /connect/openrouter. */
export default function OpenRouterButton({ model, label = "Sign in with OpenRouter" }: { model: string; label?: string }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function begin() {
    setBusy(true);
    setError("");
    try {
      const { url } = await send("/api/ai/openrouter/begin", "POST", { origin: window.location.origin, model });
      window.location.assign(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The sign-in could not start.");
      setBusy(false);
    }
  }

  return (
    <span className="inline-flex flex-col items-start gap-1">
      <button type="button" onClick={begin} disabled={busy} className="btn-quiet">{busy ? "Opening OpenRouter…" : label}</button>
      {error && <span role="alert" className="text-sm text-red-400">{error}</span>}
    </span>
  );
}
