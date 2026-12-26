"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { mdToHtml } from "../lib/md";
import type { Spar, TutorTurn } from "../lib/types";
import { useSpeechToText } from "../lib/useSpeechToText";
import TestButton from "./TestButton";
import DictateButton from "./DictateButton";
import IdeaDots from "./IdeaDots";
import IdeaList from "./IdeaList";
import { send } from "./SettingsForms";

const VERDICT = {
  right: { label: "Right", tone: "text-emerald-300" },
  partly: { label: "Partly right", tone: "text-amber-300" },
  wrong: { label: "Not right", tone: "text-red-300" },
};

const STUCK = "I don't know. Show me.";
const MINE = "ml-8 whitespace-pre-line rounded-xl rounded-tr-sm bg-accent-950/50 p-4 text-[15px] leading-7 text-neutral-200 sm:ml-16";

function Said({ text }: { text?: string }) {
  return text ? <div className="md" dangerouslySetInnerHTML={{ __html: mdToHtml(text) }} /> : null;
}

/** `asked` is true when the learner asked to be shown, which is never marked. */
function Reply({ turn, tutor, asked }: { turn: TutorTurn; tutor: string; asked: boolean }) {
  const verdict = !asked && turn.kind !== "stuck" && turn.verdict && turn.verdict !== "none" ? VERDICT[turn.verdict] : null;
  return (
    <div className="space-y-3">
      {verdict && <p className={`text-lg font-semibold ${verdict.tone}`}>{verdict.label}</p>}
      <Said text={turn.right} />
      <Said text={turn.wrong} />
      <Said text={turn.fact} />
      {turn.cleared?.map((title) => (
        <p key={title} className="text-sm text-emerald-300">✓ {title}{turn.turned_around?.includes(title) && ", which you had wrong before"}</p>
      ))}
      <div className="rounded-xl rounded-tl-sm border border-neutral-800 bg-neutral-900 p-4">
        <div className="md text-lg text-neutral-100" dangerouslySetInnerHTML={{ __html: mdToHtml(turn.question) }} />
      </div>
    </div>
  );
}

interface Props { initial: Spar; tutor: string; title: string; topicPage: string; track: { title: string; href: string }; available: boolean }

export default function SparRoom({ initial, tutor, title, topicPage, track, available }: Props) {
  const router = useRouter();
  const [spar, setSpar] = useState(initial);
  const [text, setText] = useState("");
  const [sending, setSending] = useState("");
  const [error, setError] = useState("");
  const box = useRef<HTMLTextAreaElement>(null);
  const latest = useRef<HTMLLIElement>(null);
  const speech = useSpeechToText((phrase) => setText((current) => (current ? `${current} ${phrase}` : phrase)));
  const draftKey = `spar-draft:${spar.topic_id}`;
  const turns = spar.turns.length;

  // An unsent answer survives a look at the topic page.
  useEffect(() => setText(sessionStorage.getItem(draftKey) ?? ""), [draftKey]);
  const write = (value: string) => {
    setText(value);
    sessionStorage.setItem(draftKey, value);
  };

  useEffect(() => {
    if (turns > 1) latest.current?.scrollIntoView({ block: "start" });
  }, [turns]);

  async function say(message: string) {
    if (!message.trim() || sending) return;
    speech.stop();
    setSending(message);
    setError("");
    try {
      setSpar(await send(`/api/spar/${spar.topic_id}`, "POST", { text: message, seen_turns: turns }));
      if (message !== STUCK) write("");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : `${tutor} did not reply. Send it again.`);
    } finally {
      setSending("");
      box.current?.focus({ preventScroll: true });
    }
  }

  // The last question, and what came just before it. The rest folds away.
  const fold = Math.max(0, turns - 2);
  const show = (turn: Spar["turns"][number], index: number, before = spar.turns[index - 1]) =>
    turn.role === "learner" ? (
      <li key={index} className={MINE}>{turn.text}</li>
    ) : (
      <li key={index} ref={index === turns - 1 ? latest : undefined} className="scroll-mt-20"><Reply turn={turn} tutor={tutor} asked={before?.role === "learner" && before.text === STUCK} /></li>
    );

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm text-neutral-500"><Link href={track.href} className="hover:text-accent-400">{track.title}</Link></p>
        <h1 className="mt-2 page-title"><Link href={topicPage} className="hover:text-accent-400">{title}</Link></h1>
        <details className="mt-3">
          <summary className="w-fit cursor-pointer list-none [&::-webkit-details-marker]:hidden"><IdeaDots ideas={spar.ideas} /></summary>
          <div className="mt-4"><IdeaList ideas={spar.ideas} /></div>
        </details>
      </header>

      {fold > 0 && (
        <details>
          <summary className="w-fit cursor-pointer list-none text-sm text-neutral-500 hover:text-neutral-300 [&::-webkit-details-marker]:hidden">Earlier messages ›</summary>
          <ol className="mt-4 space-y-6">{spar.turns.slice(0, fold).map((turn, index) => show(turn, index))}</ol>
        </details>
      )}
      <ol className="space-y-6" aria-live="polite">
        {sending ? (
          <>
            {show(spar.turns[turns - 1], turns - 1)}
            <li className={MINE}>{sending}</li>
            <li className="text-neutral-500">Thinking…</li>
          </>
        ) : (
          spar.turns.slice(fold).map((turn, index) => show(turn, fold + index))
        )}
      </ol>

      {!available ? (
        <div className="flex gap-3">
          <Link href="/settings#ai" className="btn-primary">Connect a model</Link>
          <Link href={topicPage} className="btn-quiet">Read</Link>
        </div>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            say(text);
          }}
        >
          <label htmlFor="reply" className="sr-only">Your answer or question</label>
          <textarea
            id="reply"
            ref={box}
            rows={4}
            maxLength={4000}
            value={sending ? "" : text}
            disabled={Boolean(sending)}
            onChange={(e) => write(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                e.preventDefault();
                say(text);
              }
            }}
            placeholder={turns === 1 ? "Take a guess" : "Answer, or ask"}
            className="field resize-y text-[15px] leading-6"
          />
          {error && <p role="alert" className="mt-2 text-sm text-red-400">{error}</p>}
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <button type="submit" title="Ctrl+Enter" disabled={Boolean(sending) || !text.trim()} className="btn-primary">Send</button>
            <button type="button" onClick={() => say(STUCK)} disabled={Boolean(sending)} className="btn-quiet">Show me</button>
            <DictateButton speech={speech} disabled={Boolean(sending)} />
            {spar.ready && <span className="ml-auto"><TestButton tier="topic" targetId={spar.topic_id} label="Take the test" /></span>}
          </div>
        </form>
      )}
    </div>
  );
}
