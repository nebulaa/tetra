"use client";
import { useEffect, useRef, useState } from "react";
import { mdToHtml } from "../lib/md";

interface Message { role: "user" | "assistant"; content: string }

// The API's limits: it refuses a longer question and reads only the last turns.
const MAX_QUESTION = 4000;
const HISTORY_TURNS = 8;

// The conversation stays for this browser tab, so that following a link and coming back keeps it.
const KEPT = "tetra-ask";

export default function AskRoom({ name, available }: { name: string; available: boolean }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [heard, setHeard] = useState("");
  const [connected, setConnected] = useState(available);
  const running = useRef<AbortController | null>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLTextAreaElement>(null);
  // Follow the reply only while the reader is at the end of it.
  const following = useRef(true);

  const [restored, setRestored] = useState(false);

  useEffect(() => {
    try {
      const kept: Message[] = JSON.parse(sessionStorage.getItem(KEPT) ?? "[]");
      // Leaving while the tutor was still thinking leaves a question with no reply: drop it.
      if (kept.length && !kept[kept.length - 1].content) kept.splice(-2);
      setMessages(kept);
    } catch {
      // Storage is blocked or damaged: start empty.
    }
    setRestored(true);
  }, []);

  useEffect(() => {
    if (!restored) return;
    try {
      sessionStorage.setItem(KEPT, JSON.stringify(messages));
    } catch {
      // Blocked or full: the conversation then lasts only as long as this page.
    }
  }, [messages, restored]);

  // A model connected in another tab is noticed when the reader comes back.
  useEffect(() => {
    if (connected) return;
    const check = () =>
      fetch("/api/ai/status")
        .then((res) => res.json())
        .then((status) => setConnected(Boolean(status.available)))
        .catch(() => {});
    window.addEventListener("focus", check);
    return () => window.removeEventListener("focus", check);
  }, [connected]);

  useEffect(() => {
    if (following.current) scroller.current?.scrollTo({ top: scroller.current.scrollHeight });
  }, [messages, error]);

  useEffect(() => () => running.current?.abort(), []);

  async function send() {
    const question = text.trim();
    if (!question || busy) return;
    const history = messages;
    const control = new AbortController();
    running.current = control;
    following.current = true;
    setMessages([...history, { role: "user", content: question }, { role: "assistant", content: "" }]);
    setText("");
    setError("");
    setBusy(true);
    setHeard(`${name} is replying.`);

    let reply = "";
    const show = () => setMessages([...history, { role: "user", content: question }, { role: "assistant", content: reply }]);
    try {
      const res = await fetch("/api/ai/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, history: history.slice(-HISTORY_TURNS) }),
        signal: control.signal,
      });
      if (!res.ok || !res.body) {
        const data = await res.json().catch(() => ({}));
        if (res.status === 503) setConnected(false);
        throw new Error(typeof data.detail === "string" ? data.detail : `${name} could not answer.`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        reply += decoder.decode(value, { stream: true });
        if (control.signal.aborted) return;
        show();
      }
      if (!reply.trim()) throw new Error(`${name} returned an empty answer. Send it again.`);
      // Read out as plain words, without the markdown signs.
      setHeard(`${name}: ${new DOMParser().parseFromString(mdToHtml(reply), "text/html").body.textContent}`);
    } catch (err) {
      if (control.signal.aborted) return;
      // With part of a reply on screen the exchange stays; otherwise the question goes back in the box.
      if (!reply.trim()) {
        setMessages(history);
        setText(question);
      }
      setHeard("");
      setError(err instanceof Error ? err.message : `${name} could not answer.`);
    } finally {
      if (running.current === control) {
        running.current = null;
        setBusy(false);
      }
    }
  }

  function startOver() {
    running.current?.abort();
    running.current = null;
    setMessages([]);
    setText("");
    setError("");
    setHeard("");
    setBusy(false);
    box.current?.focus();
  }

  return (
    <div className="mx-auto -mb-16 flex h-[calc(100dvh-7.6rem)] min-h-[24rem] max-w-3xl flex-col">
      <div className="flex items-center justify-between gap-3 border-b border-neutral-800 pb-3">
        <h1 className="truncate text-2xl font-semibold tracking-tight text-neutral-100">Ask {name}</h1>
        <button type="button" onClick={startOver} disabled={!messages.length && !text && !error} className="btn-quiet px-3 py-1.5">Start over</button>
      </div>

      <div
        ref={scroller}
        onScroll={(e) => {
          const el = e.currentTarget;
          following.current = el.scrollHeight - el.scrollTop - el.clientHeight < 48;
        }}
        tabIndex={0}
        role="region"
        aria-label="Conversation"
        className="flex-1 overflow-y-auto"
      >
        <div className="space-y-5 py-5">
          {!messages.length && (
            <p className="text-sm text-neutral-500">Ask about Tetra, a lesson, or anything you want to learn. Your messages go to your AI model and are kept only until you close this tab.</p>
          )}
          <ol className="space-y-5">
            {messages.map((message, index) => (
              <li key={index} className={message.role === "user" ? "ml-8 whitespace-pre-wrap break-words rounded-xl rounded-tr-sm bg-accent-950/50 px-4 py-3 text-[15px] leading-7 text-neutral-200" : "break-words"}>
                <span className="sr-only">{message.role === "user" ? "You: " : `${name}: `}</span>
                {message.role === "user" ? message.content : message.content ? (
                  <div className="md" dangerouslySetInnerHTML={{ __html: mdToHtml(message.content) }} />
                ) : (
                  <p className="text-sm text-neutral-500">Thinking…</p>
                )}
              </li>
            ))}
          </ol>
          {error && <p role="alert" className="text-sm text-red-400">{error}</p>}
        </div>
      </div>

      <div aria-live="polite" className="sr-only">{heard}</div>

      <div className="border-t border-neutral-800">
        <div className="pt-3">
          {!connected ? (
            <p className="flex flex-wrap items-center gap-3 text-sm text-neutral-400">
              No AI model is connected.
              <a href="/settings#ai" className="btn-primary">Connect a model</a>
            </p>
          ) : (
            <form
              className="flex items-end gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                send();
              }}
            >
              <label htmlFor="ask-question" className="sr-only">Your question</label>
              <textarea
                id="ask-question"
                ref={box}
                autoFocus
                rows={2}
                maxLength={MAX_QUESTION}
                value={text}
                onChange={(e) => setText(e.target.value)}
                onKeyDown={(e) => {
                  // Enter also confirms a word being composed in Chinese, Japanese or Korean input.
                  if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                    e.preventDefault();
                    send();
                  }
                }}
                placeholder="Ask a question"
                aria-describedby="ask-keys"
                className="field max-h-48 resize-y text-[15px] leading-6"
              />
              <button type="submit" disabled={busy || !text.trim()} className="btn-primary">Send</button>
            </form>
          )}
          <span id="ask-keys" className="sr-only">Enter sends. Shift and Enter starts a new line.</span>
        </div>
      </div>
    </div>
  );
}
