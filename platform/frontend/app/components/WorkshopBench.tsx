"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import type { Lesson } from "../lib/types";
import { send } from "./SettingsForms";

const POLL_MS = 3000;

export default function WorkshopBench({ initial, available, cleared }: { initial: Lesson[]; available: boolean; cleared: string[] }) {
  const [lessons, setLessons] = useState(initial);
  const [request, setRequest] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [declined, setDeclined] = useState<{ reason: string; suggestion: string } | null>(null);
  const [confirming, setConfirming] = useState("");
  const writing = lessons.some((lesson) => lesson.status === "writing");

  async function refresh() {
    const res = await fetch("/api/workshop");
    if (res.ok) setLessons((await res.json()).lessons);
  }

  useEffect(() => {
    if (!writing) return;
    // A missed poll is harmless; the next one catches up.
    const timer = setInterval(() => refresh().catch(() => {}), POLL_MS);
    return () => clearInterval(timer);
  }, [writing]);

  async function attempt(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    setDeclined(null);
    try {
      await action();
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "That did not work. Try again.");
    } finally {
      setBusy(false);
    }
  }

  const ask = (text: string, replaces?: string) =>
    attempt(async () => {
      const reply = await send("/api/workshop", "POST", { request: text });
      if (!reply.accepted) {
        setDeclined(reply);
        return;
      }
      setRequest("");
      if (replaces) await send(`/api/workshop/${replaces}`, "DELETE");
    });

  const remove = (id: string) =>
    attempt(async () => {
      setConfirming("");
      await send(`/api/workshop/${id}`, "DELETE");
    });

  return (
    <div className="space-y-8">
      <p className="text-neutral-400">Plan your next lesson. Name a topic Tetra does not cover yet, and your AI tutor writes it.</p>
      {available ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(request);
          }}
        >
          <label htmlFor="request" className="sr-only">Topic for a new lesson</label>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              id="request"
              value={request}
              maxLength={300}
              autoComplete="off"
              disabled={busy || writing}
              onChange={(e) => setRequest(e.target.value)}
              placeholder="What should the next lesson cover?"
              className="field text-[15px]"
            />
            <button type="submit" disabled={busy || writing || !request.trim()} className="btn-primary shrink-0">{busy ? "Checking…" : "Create lesson"}</button>
          </div>
          {declined && (
            <div role="status" className="mt-4 text-sm text-neutral-300">
              <p>{declined.reason}</p>
              {declined.suggestion && (
                <button type="button" onClick={() => setRequest(declined.suggestion)} className="mt-2 text-left link">Try: {declined.suggestion}</button>
              )}
            </div>
          )}
        </form>
      ) : (
        <Link href="/settings#ai" className="btn-primary">Connect a model</Link>
      )}
      {error && <p role="alert" className="text-sm text-red-400">{error}</p>}

      <section aria-labelledby="lessons">
        <h2 id="lessons" className="sr-only">Your lessons</h2>
        <ul className={lessons.length ? "border-t border-neutral-800" : ""} aria-live="polite">
          {lessons.map((lesson) => (
            <li key={lesson.id} className="border-b border-neutral-800 py-4">
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <h3 className="font-medium text-neutral-100">
                    {lesson.status === "ready" ? <Link href={`/workshop/${lesson.slug}`} className="hover:text-accent-400">{lesson.title}</Link> : lesson.title}
                    {cleared.includes(`topic:${lesson.id}`) && <span className="ml-3 text-sm text-emerald-400">✓<span className="sr-only"> Test passed</span></span>}
                  </h3>
                  {lesson.status === "writing" && <p className="mt-1 animate-pulse text-sm text-sky-300">Being written</p>}
                  {lesson.status === "failed" && <p className="mt-1 text-sm text-red-300">{lesson.detail}</p>}
                </div>
                <div className="flex gap-2">
                  {lesson.status === "failed" && available && (
                    <button onClick={() => ask(lesson.request, lesson.id)} disabled={busy || writing} className="btn-quiet">Try again</button>
                  )}
                  {confirming === lesson.id ? (
                    <>
                      <button onClick={() => remove(lesson.id)} disabled={busy} className="btn-quiet text-red-300">Delete for good</button>
                      <button onClick={() => setConfirming("")} className="btn-quiet">Keep</button>
                    </>
                  ) : (
                    <button onClick={() => setConfirming(lesson.id)} aria-label={`Delete ${lesson.title}`} className="px-2 text-sm text-neutral-500 hover:text-neutral-200">Delete</button>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
