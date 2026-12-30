"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import OpenRouterButton from "./OpenRouterButton";
import type { AiSettings, BackupSettings, Difficulty, Names } from "../lib/types";

const DIFFICULTIES: { id: Difficulty; seconds: number; pass: number; xp: string; probes: string }[] = [
  { id: "easy", seconds: 180, pass: 50, xp: "1x", probes: "Few follow-ups" },
  { id: "normal", seconds: 120, pass: 65, xp: "1.5x", probes: "Some follow-ups" },
  { id: "hard", seconds: 75, pass: 80, xp: "2x", probes: "Hard follow-ups" },
];

export async function send(path: string, method: string, body?: object) {
  const res = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  }).catch(() => {
    throw new Error("Tetra is not answering. Check that it is running and try again.");
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail ?? "That could not be saved.");
  return data;
}

/** A time in the learner's own zone. The server does not know it, so the first render leaves it out. */
function When({ iso }: { iso?: string }) {
  const [text, setText] = useState("");
  useEffect(() => setText(iso ? new Date(iso).toLocaleString() : ""), [iso]);
  return iso ? <time dateTime={iso}>{text}</time> : <>never</>;
}

export function AiForm({ initial, onConnected }: { initial: AiSettings; onConnected?: () => void }) {
  const router = useRouter();
  const [provider, setProvider] = useState(initial.provider);
  const [model, setModel] = useState(initial.model);
  const [baseUrl, setBaseUrl] = useState(initial.base_url);
  const [apiKey, setApiKey] = useState("");
  const [hasKey, setHasKey] = useState(initial.has_key);
  // What the server currently holds, so switching provider and back restores it.
  const [stored, setStored] = useState({ provider: initial.provider, model: initial.model, base_url: initial.base_url });
  const [models, setModels] = useState<string[]>([]);
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState("");

  const preset = initial.presets.find((p) => p.id === provider)!;
  const keyKept = hasKey && provider === stored.provider && baseUrl === stored.base_url;

  function choose(id: string) {
    const next = initial.presets.find((p) => p.id === id)!;
    setProvider(id);
    setModel(id === stored.provider ? stored.model : next.model);
    setBaseUrl(id === stored.provider ? stored.base_url : next.base_url);
    setApiKey("");
    setModels([]);
    setStatus(null);
  }

  async function save() {
    // Sending no key keeps the stored one; a typed key replaces it.
    const saved: AiSettings = await send("/api/ai/settings", "PUT", {
      provider,
      model,
      base_url: baseUrl,
      api_key: apiKey ? apiKey : keyKept ? null : "",
    });
    setHasKey(saved.has_key);
    setApiKey("");
    setStored({ provider: saved.provider, model: saved.model, base_url: saved.base_url });
    return saved;
  }

  async function run(action: "save" | "test" | "models") {
    setBusy(action);
    setStatus(null);
    try {
      await save();
      if (action === "save") setStatus({ ok: true, text: "Saved." });
      if (action === "models") {
        const data = await send("/api/ai/models", "GET");
        setModels(data.models);
        setStatus(data.models.length ? { ok: true, text: `${data.models.length} models found. Pick one from the model box.` } : { ok: false, text: data.detail || "No models were listed." });
      }
      if (action === "test") {
        const data = await send("/api/ai/test", "POST");
        setStatus(data.ok ? { ok: true, text: `Connected. ${data.model} replied.` } : { ok: false, text: data.detail });
        if (data.ok) onConnected?.();
      }
      router.refresh();
    } catch (err) {
      setStatus({ ok: false, text: err instanceof Error ? err.message : "That could not be saved." });
    } finally {
      setBusy("");
    }
  }

  const kind = provider === "mock" ? "mock" : provider === "anthropic" ? "anthropic" : "openai";

  return (
    <div className="space-y-5">
      <div>
        <label htmlFor="ai-provider" className="block text-sm font-medium text-neutral-200">Provider</label>
        <select id="ai-provider" value={provider} onChange={(e) => choose(e.target.value)} className="field mt-1.5 max-w-md">
          <optgroup label="Recommended">
            {initial.presets.filter((p) => p.recommended).map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
          </optgroup>
          <optgroup label="More options">
            {initial.presets.filter((p) => !p.recommended).map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
          </optgroup>
        </select>
        {preset.recommended && (
          <p className="mt-2 max-w-xl text-sm text-neutral-500">
            {preset.price} per million tokens, December 2026. You pay the provider.
          </p>
        )}
        {provider === "ollama" && (
          <p className="mt-2 max-w-xl text-sm text-neutral-500">
            Private, but weaker and not tested. Run <code className="text-neutral-300">ollama pull llama3.2</code> first. An empty model box uses the first one found.
          </p>
        )}
        {provider === "mock" && (
          <p className="mt-2 max-w-xl text-sm text-neutral-500">Pretend model. Its scores mean nothing.</p>
        )}
      </div>

      {kind === "openai" && (
        <div>
          <label htmlFor="ai-base" className="block text-sm font-medium text-neutral-200">Base URL</label>
          <input id="ai-base" value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="https://host/v1" className="field mt-1.5 max-w-md" />
          {provider === "custom" && <p className="mt-2 text-sm text-neutral-500">Any server with the OpenAI chat completions API.</p>}
        </div>
      )}

      {kind !== "mock" && (
        <div>
          <label htmlFor="ai-model" className="block text-sm font-medium text-neutral-200">Model</label>
          <div className="mt-1.5 flex max-w-md gap-2">
            <input id="ai-model" list="ai-models" value={model} onChange={(e) => setModel(e.target.value)} placeholder={preset.model || "Load the list, then choose"} className="field" />
            <button type="button" onClick={() => run("models")} disabled={Boolean(busy)} className="btn-quiet whitespace-nowrap">
              {busy === "models" ? "Loading…" : "Load models"}
            </button>
          </div>
          <datalist id="ai-models">
            {models.map((m) => <option key={m} value={m} />)}
          </datalist>
        </div>
      )}

      {provider === "openrouter" && (
        <div>
          <OpenRouterButton model={model} label={stored.provider === "openrouter" && initial.expires_at ? "Sign in again" : undefined} />
          <p className="mt-2 max-w-xl text-sm text-neutral-500">
            {stored.provider === "openrouter" && initial.expires_at
              ? `Your sign-in ${new Date(initial.expires_at) > new Date() ? "lasts until" : "expired on"} ${initial.expires_at.slice(0, 10)}.`
              : "Lasts 30 days, spends at most $10. OpenRouter sees your messages. Or paste a key."}
          </p>
        </div>
      )}

      {(preset.needs_key || provider === "custom") && (
        <div>
          <label htmlFor="ai-key" className="block text-sm font-medium text-neutral-200">API key{provider === "custom" && " (if the server needs one)"}</label>
          <input
            id="ai-key"
            type="password"
            autoComplete="off"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={keyKept ? "A key is saved. Leave empty to keep it." : "Paste your key"}
            className="field mt-1.5 max-w-md"
          />
          <p className="mt-2 max-w-xl text-sm text-neutral-500">
            {preset.key_url && (
              <>
                <a href={preset.key_url} target="_blank" rel="noopener noreferrer" className="link">Get a key</a> and set a spending limit.{" "}
              </>
            )}
            Stored unencrypted on this machine, apart from your progress. Sent only to the provider, never in backups.
          </p>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button onClick={() => run("save")} disabled={Boolean(busy)} className="btn-primary">{busy === "save" ? "Saving…" : "Save"}</button>
        <button onClick={() => run("test")} disabled={Boolean(busy)} className="btn-quiet">{busy === "test" ? "Testing…" : "Save and test"}</button>
        {status && <span role="status" className={`text-sm ${status.ok ? "text-emerald-300" : "text-red-400"}`}>{status.text}</span>}
      </div>
    </div>
  );
}

export function NamesForm({ initial }: { initial: Names }) {
  const router = useRouter();
  const [names, setNames] = useState(initial);
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function save() {
    setBusy(true);
    setStatus(null);
    try {
      setNames(await send("/api/settings/names", "PUT", names));
      setStatus({ ok: true, text: "Saved." });
      router.refresh();
    } catch (err) {
      setStatus({ ok: false, text: err instanceof Error ? err.message : "That could not be saved." });
    } finally {
      setBusy(false);
    }
  }

  const field = (id: keyof Names, label: string, placeholder: string) => (
    <div>
      <label htmlFor={`name-${id}`} className="block text-sm font-medium text-neutral-200">{label}</label>
      <input id={`name-${id}`} value={names[id]} maxLength={24} placeholder={placeholder} autoComplete="off" onChange={(e) => setNames({ ...names, [id]: e.target.value })} className="field mt-1.5" />
    </div>
  );

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        save();
      }}
    >
      <div className="grid max-w-xl gap-4 sm:grid-cols-2">
        {field("character", "Your name", "Optional")}
        {field("tutor", "Tutor's name", "Oracle")}
      </div>
      <p className="mt-2 text-sm text-neutral-500">Your name is sent to the AI provider. It need not be real.</p>
      <div className="mt-4 flex items-center gap-3">
        <button type="submit" disabled={busy} className="btn-primary">{busy ? "Saving…" : "Save"}</button>
        {status && <span role="status" className={`text-sm ${status.ok ? "text-emerald-300" : "text-red-400"}`}>{status.text}</span>}
      </div>
    </form>
  );
}

export function DifficultyForm({ initial, interview: initialInterview }: { initial: Difficulty; interview: boolean }) {
  const router = useRouter();
  const [value, setValue] = useState(initial);
  const [interview, setInterview] = useState(initialInterview);
  const [error, setError] = useState("");

  async function choose(next: Difficulty, timed: boolean) {
    setValue(next);
    setInterview(timed);
    setError("");
    try {
      await send("/api/settings/game", "PUT", { difficulty: next, interview: timed });
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "That could not be saved.");
    }
  }

  return (
    <fieldset>
      <legend className="sr-only">Test difficulty</legend>
      <div className="grid gap-3 sm:grid-cols-3">
        {DIFFICULTIES.map((d) => (
          <label
            key={d.id}
            className={`cursor-pointer rounded-xl border p-3 transition-colors focus-within:ring-2 focus-within:ring-accent-400 ${value === d.id ? "border-accent-400 bg-accent-400/5" : "border-neutral-800 hover:border-neutral-600"}`}
          >
            <input type="radio" name="difficulty" value={d.id} checked={value === d.id} onChange={() => choose(d.id, interview)} className="sr-only" />
            <span className="block font-semibold capitalize text-neutral-100">{d.id}</span>
            <span className="mt-1 block text-sm leading-6 text-neutral-500">
              {d.pass} to pass a question<br />
              {d.probes}<br />
              {d.xp} XP{interview && <><br />{d.seconds}s per answer</>}
            </span>
          </label>
        ))}
      </div>
      <label className="mt-5 flex max-w-2xl cursor-pointer gap-3">
        <input type="checkbox" checked={interview} onChange={(e) => choose(value, e.target.checked)} className="mt-1 h-4 w-4 accent-accent-500" />
        <span>
          <span className="block font-medium text-neutral-100">Interview mode</span>
          <span className="block text-sm leading-6 text-neutral-400">A clock on every answer, for 1.25x XP. Final tests always have one.</span>
        </span>
      </label>
      {error && <p role="alert" className="mt-2 text-sm text-red-400">{error}</p>}
    </fieldset>
  );
}

export function BackupForm({ initial }: { initial: BackupSettings }) {
  const [settings, setSettings] = useState(initial);
  const [secret, setSecret] = useState("");
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const s3 = settings.s3;
  const setS3 = (patch: Partial<BackupSettings["s3"]>) => setSettings({ ...settings, s3: { ...s3, ...patch } });

  async function save(): Promise<BackupSettings> {
    const saved = await send("/api/backup/settings", "PUT", {
      local: settings.local,
      keep: settings.keep,
      s3: { ...s3, secret_key: secret || null },
    });
    setSettings(saved);
    setSecret("");
    return saved;
  }

  async function run(action: "save" | "backup") {
    setBusy(action);
    setMessage(null);
    try {
      await save();
      if (action === "save") {
        setMessage({ ok: true, text: "Saved." });
      } else {
        const status = await send("/api/backup/run", "POST");
        setSettings((current) => ({ ...current, status }));
        setMessage(status.errors?.length ? { ok: false, text: status.errors.join(" ") } : { ok: true, text: "Backed up." });
      }
    } catch (err) {
      setMessage({ ok: false, text: err instanceof Error ? err.message : "That could not be saved." });
    } finally {
      setBusy("");
    }
  }

  const text = (id: keyof BackupSettings["s3"], label: string, placeholder = "") => (
    <div>
      <label htmlFor={`s3-${id}`} className="block text-sm font-medium text-neutral-200">{label}</label>
      <input id={`s3-${id}`} value={String(s3[id])} onChange={(e) => setS3({ [id]: e.target.value })} placeholder={placeholder} className="field mt-1.5" />
    </div>
  );

  return (
    <div className="space-y-6">
      <div>
        <label className="flex items-center gap-3 text-sm font-medium text-neutral-200">
          <input type="checkbox" className="h-4 w-4 accent-accent-500" checked={settings.local} onChange={(e) => setSettings({ ...settings, local: e.target.checked })} />
          Back up to a folder after every test
        </label>
        <p className="mt-2 max-w-2xl text-sm text-neutral-500">
          In <code className="text-neutral-300">{settings.folder}</code>. Change it with <code className="text-neutral-300">BACKUP_HOST_DIR</code>.
        </p>
        <div className="mt-3 flex items-center gap-3 text-sm text-neutral-300">
          <label htmlFor="keep">Archives to keep</label>
          <input id="keep" type="number" min={1} max={100} value={settings.keep} onChange={(e) => setSettings({ ...settings, keep: Number(e.target.value) || 1 })} className="field w-20" />
        </div>
      </div>

      <div>
        <label className="flex items-center gap-3 text-sm font-medium text-neutral-200">
          <input type="checkbox" className="h-4 w-4 accent-accent-500" checked={s3.enabled} onChange={(e) => setS3({ enabled: e.target.checked })} />
          Also upload to an S3-compatible bucket
        </label>
        {s3.enabled && (
          <div className="mt-4 grid max-w-2xl gap-4 sm:grid-cols-2">
            {text("bucket", "Bucket")}
            {text("prefix", "Folder in the bucket", "tetra")}
            {text("region", "Region", "us-east-1")}
            {text("endpoint_url", "Endpoint URL", "Leave empty for AWS")}
            {text("access_key", "Access key ID")}
            <div>
              <label htmlFor="s3-secret" className="block text-sm font-medium text-neutral-200">Secret access key</label>
              <input id="s3-secret" type="password" autoComplete="off" value={secret} onChange={(e) => setSecret(e.target.value)} placeholder={s3.has_secret ? "A secret is saved. Leave empty to keep it." : ""} className="field mt-1.5" />
            </div>
            <p className="text-sm text-neutral-500 sm:col-span-2">
              Use a key that can only write to this bucket.
            </p>
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <button onClick={() => run("save")} disabled={Boolean(busy)} className="btn-primary">{busy === "save" ? "Saving…" : "Save"}</button>
        <button onClick={() => run("backup")} disabled={Boolean(busy)} className="btn-quiet">{busy === "backup" ? "Backing up…" : "Back up now"}</button>
        {message && <span role="status" className={`text-sm ${message.ok ? "text-emerald-300" : "text-red-400"}`}>{message.text}</span>}
      </div>
      <p className="text-sm text-neutral-500">
        Last backup: <When iso={settings.status.local_at} />.{s3.enabled && <> Last upload: <When iso={settings.status.s3_at} />.</>}
      </p>
      {settings.status.errors?.map((err) => <p key={err} role="alert" className="text-sm text-red-400">{err}</p>)}
    </div>
  );
}
