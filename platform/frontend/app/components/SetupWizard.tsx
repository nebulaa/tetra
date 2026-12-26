"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { AiSettings, Names } from "../lib/types";
import OpenRouterButton from "./OpenRouterButton";
import { AiForm, send } from "./SettingsForms";

type Step = "names" | "model" | "start";

interface Props {
  ai: AiSettings;
  /** A provider already answers, so that step is skipped. */
  connected: boolean;
  /** Where to pick up after leaving for a sign-in page. */
  initialStep: Step;
  names: Names;
  first: { href: string };
}

export default function SetupWizard({ ai, connected, initialStep, names: initialNames, first }: Props) {
  const router = useRouter();
  const [step, setStep] = useState<Step>(initialStep);
  const [names, setNames] = useState({ character: initialNames.character, tutor: initialNames.tutor === "Oracle" ? "" : initialNames.tutor });
  const [hasTutor, setHasTutor] = useState(connected);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const tutor = names.tutor.trim() || "Oracle";

  async function attempt(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (err) {
      setError(err instanceof Error ? err.message : "That did not work. Try again.");
    } finally {
      setBusy(false);
    }
  }

  const saveNames = () =>
    attempt(async () => {
      const saved: Names = await send("/api/settings/names", "PUT", names);
      setNames(saved);
      setStep(connected ? "start" : "model");
    });

  const finish = () =>
    attempt(async () => {
      await send("/api/setup/finish", "POST");
      router.push(first.href);
      router.refresh();
    });

  return (
    <div className="mx-auto max-w-2xl space-y-8 py-6">
      {step === "names" && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            saveNames();
          }}
          className="space-y-6"
        >
          <div className="flex items-center gap-4">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/icon.svg" alt="" width={56} height={56} />
            <div>
              <h1 className="page-title">Welcome to Tetra</h1>
              <p className="mt-1 text-neutral-400">A place to practise and learn security, at your own pace.</p>
            </div>
          </div>
          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label htmlFor="character" className="block text-sm font-medium text-neutral-200">Your name</label>
              <input id="character" autoFocus autoComplete="off" maxLength={24} value={names.character} onChange={(e) => setNames({ ...names, character: e.target.value })} placeholder="Optional" className="field mt-1.5" />
              <p className="mt-1.5 text-sm text-neutral-500">Sent to the AI provider. It need not be real.</p>
            </div>
            <div>
              <label htmlFor="tutor" className="block text-sm font-medium text-neutral-200">Tutor's name</label>
              <input id="tutor" autoComplete="off" maxLength={24} value={names.tutor} onChange={(e) => setNames({ ...names, tutor: e.target.value })} placeholder="Oracle" className="field mt-1.5" />
            </div>
          </div>
          <button type="submit" disabled={busy} className="btn-primary">Continue</button>
        </form>
      )}

      {step === "model" && (
        <ModelStep
          ai={ai}
          onDone={(ready) => {
            setHasTutor(ready);
            setStep("start");
          }}
        />
      )}

      {step === "start" && (
        <section className="space-y-6">
          <div className="flex items-start gap-5">
            <div>
              <h1 className="page-title">{names.character ? `Hi ${names.character}, I'm ${tutor}.` : `Hi, I'm ${tutor}.`}</h1>
              <p className="mt-2 max-w-xl leading-7 text-neutral-300">
                {hasTutor
                  ? "I ask, you answer, and wrong guesses are free."
                  : "Without a model you can read and grade your own tests. Connect one in Settings."}
              </p>
            </div>
          </div>
          <button onClick={finish} disabled={busy} className="btn-primary">Start</button>
        </section>
      )}

      {error && <p role="alert" className="text-sm text-red-400">{error}</p>}
    </div>
  );
}

function ModelStep({ ai, onDone }: { ai: AiSettings; onDone: (ready: boolean) => void }) {
  const recommended = ai.presets.filter((p) => p.recommended);
  const [id, setId] = useState(recommended.some((p) => p.id === ai.provider) ? ai.provider : recommended[0].id);
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [more, setMore] = useState(false);
  const preset = recommended.find((p) => p.id === id)!;

  async function connect() {
    setBusy(true);
    setError("");
    try {
      await send("/api/ai/settings", "PUT", { provider: preset.id, model: preset.model, base_url: preset.base_url, api_key: key });
      const result = await send("/api/ai/test", "POST");
      if (result.ok) onDone(true);
      else setError(result.detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The connection could not be tested.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-6">
      <div className="flex items-center gap-5">
        <div>
          <h1 className="page-title">Connect a model</h1>
          <p className="mt-1 max-w-xl text-neutral-400">
            Your own account. You pay the provider directly.
          </p>
        </div>
      </div>

      {more ? (
        <div className="space-y-6">
          <AiForm initial={ai} onConnected={() => onDone(true)} />
          <button onClick={() => setMore(false)} className="text-sm text-neutral-400 hover:text-neutral-200">Back</button>
        </div>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            connect();
          }}
          className="space-y-6"
        >
          <fieldset disabled={busy}>
            <legend className="sr-only">Provider</legend>
            <div className="grid gap-3 sm:grid-cols-3">
              {recommended.map((p) => (
                <label key={p.id} className={`cursor-pointer rounded-xl border p-4 transition-colors focus-within:ring-2 focus-within:ring-accent-400 ${id === p.id ? "border-accent-400 bg-accent-400/5" : "border-neutral-800 hover:border-neutral-600"}`}>
                  <input
                    type="radio"
                    name="provider"
                    value={p.id}
                    checked={id === p.id}
                    onChange={() => {
                      setId(p.id);
                      setKey("");
                      setError("");
                    }}
                    className="sr-only"
                  />
                  <span className="block font-semibold text-neutral-100">{p.label}</span>
                  <span className="mt-1 block text-sm text-neutral-300">{p.model}</span>
                  <span className="mt-1 block text-sm text-neutral-500">{p.price}</span>
                </label>
              ))}
            </div>
          </fieldset>
          <p className="text-sm text-neutral-500">Per million tokens in / out, December 2026.</p>

          <div>
            <label htmlFor="key" className="block text-sm font-medium text-neutral-200">Your {preset.label} API key</label>
            <input id="key" type="password" autoComplete="off" value={key} disabled={busy} onChange={(e) => setKey(e.target.value)} placeholder="Paste your key" className="field mt-1.5" />
            <p className="mt-2 text-sm leading-6 text-neutral-500">
              <a href={preset.key_url} target="_blank" rel="noopener noreferrer" className="link">Get a key</a> and set a spending limit. Stored unencrypted on this machine, sent only to this provider.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <button type="submit" disabled={busy || !key.trim()} className="btn-primary">{busy ? "Testing…" : "Connect"}</button>
            <button type="button" onClick={() => setMore(true)} disabled={busy} className="text-sm text-neutral-400 hover:text-neutral-200">More options</button>
          </div>
          {error && <p role="alert" className="text-sm text-red-400">{error}</p>}

          <div className="border-t border-neutral-800 pt-5">
            <OpenRouterButton model={preset.openrouter_model} />
            <p className="mt-2 text-sm text-neutral-500">No key to paste. Lasts 30 days, spends at most $10. OpenRouter sees your messages.</p>
          </div>
        </form>
      )}

      <button onClick={() => onDone(false)} disabled={busy} className="text-sm text-neutral-400 underline underline-offset-2 hover:text-neutral-200">Skip for now</button>
    </section>
  );
}
