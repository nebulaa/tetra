"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { AiSettings } from "../lib/types";
import { send } from "./SettingsForms";

/** A second model for when the first hangs or fails. */
export default function FallbackForm({ initial }: { initial: AiSettings }) {
  const router = useRouter();
  const saved = initial.fallback;
  const [provider, setProvider] = useState(saved?.provider ?? "");
  const [model, setModel] = useState(saved?.model ?? "");
  const [baseUrl, setBaseUrl] = useState(saved?.base_url ?? "");
  const [apiKey, setApiKey] = useState("");
  const [models, setModels] = useState<string[]>([]);
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState("");

  const preset = initial.presets.find((p) => p.id === provider);
  const same = provider === initial.provider && provider !== "custom";
  const keyKept = Boolean(saved?.has_key) && provider === saved?.provider && baseUrl === saved?.base_url;

  function choose(id: string) {
    const next = initial.presets.find((p) => p.id === id);
    setProvider(id);
    // The default of the provider in use is probably the model in use, so that one is left to pick.
    setModel(id === saved?.provider ? saved.model : id === initial.provider ? "" : next?.model ?? "");
    setBaseUrl(id === saved?.provider ? saved.base_url : id === initial.provider ? initial.base_url : next?.base_url ?? "");
    setApiKey("");
    setModels([]);
    setStatus(null);
    if (id && id === initial.provider) send("/api/ai/models", "GET").then((data) => setModels(data.models), () => {});
  }

  async function run(test: boolean) {
    setBusy(test ? "test" : "save");
    setStatus(null);
    try {
      await send("/api/ai/fallback", "PUT", { provider, model, base_url: baseUrl, api_key: apiKey ? apiKey : keyKept ? null : "" });
      setApiKey("");
      if (test) {
        const data = await send("/api/ai/fallback/test", "POST");
        setStatus(data.ok ? { ok: true, text: `Connected. ${data.model} replied.` } : { ok: false, text: data.detail });
      } else setStatus({ ok: true, text: provider ? "Saved." : "Turned off." });
      router.refresh();
    } catch (err) {
      setStatus({ ok: false, text: err instanceof Error ? err.message : "That could not be saved." });
    } finally {
      setBusy("");
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h3 className="font-medium text-neutral-200">Fallback model</h3>
        <p className="mt-1 max-w-xl text-sm text-neutral-500">
          Steps in when the model above hangs or fails, and for five minutes after. It then gets your messages, and you pay its provider. A different provider also covers an outage.
        </p>
      </div>
      <div>
        <label htmlFor="fallback-provider" className="block text-sm font-medium text-neutral-200">Provider</label>
        <select id="fallback-provider" value={provider} onChange={(e) => choose(e.target.value)} className="field mt-1.5 max-w-md">
          <option value="">None</option>
          {initial.presets.filter((p) => p.id !== "mock").map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
        </select>
      </div>
      {provider === "custom" && (
        <div>
          <label htmlFor="fallback-base" className="block text-sm font-medium text-neutral-200">Base URL</label>
          <input id="fallback-base" value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="https://host/v1" className="field mt-1.5 max-w-md" />
        </div>
      )}
      {preset && (
        <div>
          <label htmlFor="fallback-model" className="block text-sm font-medium text-neutral-200">Model</label>
          <input id="fallback-model" list="fallback-models" value={model} onChange={(e) => setModel(e.target.value)} placeholder={same ? "A different model than above" : preset.model || "The first one found"} className="field mt-1.5 max-w-md" />
          <datalist id="fallback-models">{models.map((m) => <option key={m} value={m} />)}</datalist>
        </div>
      )}
      {preset && (preset.needs_key || provider === "custom") && (
        <div>
          <label htmlFor="fallback-key" className="block text-sm font-medium text-neutral-200">API key</label>
          <input
            id="fallback-key"
            type="password"
            autoComplete="off"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={same ? "Leave empty to use the key above" : keyKept ? "A key is saved. Leave empty to keep it." : "Paste your key"}
            className="field mt-1.5 max-w-md"
          />
          {preset.key_url && !same && <p className="mt-2 text-sm text-neutral-500"><a href={preset.key_url} target="_blank" rel="noopener noreferrer" className="link">Get a key</a> and set a spending limit.</p>}
        </div>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <button type="button" onClick={() => run(false)} disabled={Boolean(busy) || (!provider && !saved)} className="btn-primary">{busy === "save" ? "Saving…" : "Save"}</button>
        {provider && <button type="button" onClick={() => run(true)} disabled={Boolean(busy)} className="btn-quiet">{busy === "test" ? "Testing…" : "Save and test"}</button>}
        {status && <span role="status" className={`text-sm ${status.ok ? "text-emerald-300" : "text-red-400"}`}>{status.text}</span>}
      </div>
    </div>
  );
}
