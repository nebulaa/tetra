"use client";
import { useRef, useState } from "react";
import { mdToHtml } from "../lib/md";

interface Message { role: "user" | "assistant"; content: string }

export default function OracleDock({ name, topicId, available }: { name: string; topicId: string; available: boolean }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const scroller = useRef<HTMLDivElement>(null);

  async function ask() {
    const text = question.trim();
    if (!text || busy) return;
    const history = messages;
    setMessages([...history, { role: "user", content: text }, { role: "assistant", content: "" }]);
    setQuestion("");
    setBusy(true);

    const setReply = (content: string) =>
      setMessages((current) => [...current.slice(0, -1), { role: "assistant", content }]);
    try {
      const res = await fetch("/api/ai/explain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic_id: topicId, question: text, history }),
      });
      if (!res.ok || !res.body) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail ?? `${name} could not answer.`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let reply = "";
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        reply += decoder.decode(value, { stream: true });
        setReply(reply);
        scroller.current?.scrollTo({ top: scroller.current.scrollHeight });
      }
      if (!reply.trim()) setReply(`${name} returned an empty answer. Try asking again.`);
    } catch (err) {
      setReply(err instanceof Error ? err.message : `${name} could not answer.`);
    } finally {
      setBusy(false);
    }
  }

  if (!available) return null;
  return (
    <details className="group/ask fixed bottom-4 right-4 z-40 flex max-w-[calc(100vw-2rem)] flex-col items-end">
      <summary className="btn-quiet ml-auto w-fit cursor-pointer list-none bg-neutral-900 shadow-lg [&::-webkit-details-marker]:hidden">
        <span className="group-open/ask:hidden">Ask {name}</span>
        <span className="hidden group-open/ask:inline">Close</span>
      </summary>
      <div className="mt-2 flex max-h-[min(32rem,calc(100dvh-9rem))] flex-col rounded-xl border border-neutral-700 bg-neutral-900 shadow-2xl" style={{ width: "min(24rem, calc(100vw - 2rem))" }}>
        {messages.length > 0 && (
          <div ref={scroller} className="flex-1 space-y-4 overflow-y-auto p-4" aria-live="polite">
            {messages.map((message, index) =>
              message.role === "user" ? (
                <p key={index} className="ml-6 rounded-lg bg-neutral-800 px-3 py-2 text-sm text-neutral-100">{message.content}</p>
              ) : message.content ? (
                <div key={index} className="md md-compact" dangerouslySetInnerHTML={{ __html: mdToHtml(message.content) }} />
              ) : (
                <p key={index} className="text-sm text-neutral-500">Reading the page…</p>
              ),
            )}
          </div>
        )}
        <form
          className="flex gap-2 p-3"
          onSubmit={(e) => {
            e.preventDefault();
            ask();
          }}
        >
          <label htmlFor="oracle-question" className="sr-only">Question for {name}</label>
          <input id="oracle-question" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask about this topic" autoComplete="off" className="field" />
          <button type="submit" disabled={busy || !question.trim()} className="btn-primary">Ask</button>
        </form>
      </div>
    </details>
  );
}
