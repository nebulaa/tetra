"use client";
import { useEffect, useRef, useState } from "react";
import { mdToHtml } from "../lib/md";
import type { CardMark, DrillCard } from "../lib/types";
import { useSpeechToText } from "../lib/useSpeechToText";
import DictateButton from "./DictateButton";

export interface CardProps<K extends DrillCard["kind"]> {
  card: Extract<DrillCard, { kind: K }>;
  busy: boolean;
  /** Set once the card is settled. Until then the learner can answer. */
  mark: CardMark | null;
  /** Sends an answer and returns the mark, or null when it did not arrive. */
  answer: (body: { text?: string; steps?: string[] }) => Promise<CardMark | null>;
}

/** Pick one before the bar runs out. */
export function ChoiceCard({ card, busy, mark, answer, timed }: CardProps<"choice"> & { timed: boolean }) {
  const [chosen, setChosen] = useState<string | null>(null);
  const [left, setLeft] = useState(card.seconds);
  const running = timed && !mark && !busy && chosen === null;

  async function choose(option: string) {
    setChosen(option);
    if (!(await answer({ text: option }))) {
      // It did not arrive. Give the time back, so a lost connection is not a wrong answer.
      setChosen(null);
      setLeft(card.seconds);
    }
  }

  useEffect(() => {
    if (!running) return;
    const timer = setTimeout(() => (left <= 1 ? choose("") : setLeft(left - 1)), 1000);
    return () => clearTimeout(timer);
    // `choose` only reads values already listed here.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running, left]);

  return (
    <div>
      {timed && (
        <div className="mb-5 flex items-center gap-3">
          <div className="h-1 flex-1 overflow-hidden rounded-full bg-neutral-800" aria-hidden="true">
            <div className={`h-full transition-all duration-1000 ease-linear ${left <= 5 ? "bg-red-400" : "bg-amber-400"}`} style={{ width: `${(left / card.seconds) * 100}%` }} />
          </div>
          <span role="timer" aria-label="Seconds left" className={`w-6 text-right text-sm tabular-nums ${left <= 5 ? "text-red-400" : "text-neutral-400"}`}>{left}</span>
        </div>
      )}
      <fieldset disabled={busy || Boolean(mark)} className="space-y-2">
        <legend className="sr-only">{card.q}</legend>
        {card.options.map((option) => {
          const good = mark?.answer === option;
          const bad = mark && !good && chosen === option;
          return (
            <button
              key={option}
              type="button"
              onClick={() => choose(option)}
              className={`btn-quiet w-full !justify-start !py-3.5 text-left ${mark ? "disabled:!opacity-100" : ""} ${good ? "!border-emerald-400 !bg-emerald-400/10" : bad ? "!border-red-400 !bg-red-400/10" : "bg-neutral-900 hover:!border-accent-400"}`}
            >
              {option}
              <span aria-hidden="true" className={`ml-auto w-4 shrink-0 text-right ${good ? "text-emerald-400" : "text-red-400"}`}>{good ? "✓" : bad ? "✗" : ""}</span>
              {(good || bad) && <span className="sr-only">{good ? "Correct answer" : "Your answer"}</span>}
            </button>
          );
        })}
      </fieldset>
    </div>
  );
}

/** Drag the steps, or move them with the arrow buttons. */
export function OrderCard({ card, busy, mark, answer }: CardProps<"order">) {
  const [steps, setSteps] = useState(card.steps);
  const [dragged, setDragged] = useState<number | null>(null);
  const [said, setSaid] = useState("");
  const list = useRef<HTMLOListElement>(null);
  const locked = busy || Boolean(mark);

  function move(from: number, to: number) {
    if (to < 0 || to >= steps.length || from === to) return;
    const next = [...steps];
    next.splice(to, 0, ...next.splice(from, 1));
    setSteps(next);
    setSaid(`${steps[from]}: now ${to + 1} of ${steps.length}`);
  }

  function nudge(from: number, by: number) {
    move(from, from + by);
    // Focus follows the step, so it can be moved again without looking for it.
    requestAnimationFrame(() => {
      const row = list.current?.children[from + by];
      const same = row?.querySelector<HTMLButtonElement>(by < 0 ? "[data-up]" : "[data-down]");
      (same?.disabled ? row?.querySelector<HTMLButtonElement>("button:enabled") : same)?.focus();
    });
  }

  return (
    <div>
      <ol ref={list} className="space-y-2">
        {steps.map((step, index) => {
          const right = mark?.steps?.[index] === step;
          return (
            <li
              key={step}
              draggable={!locked}
              onDragStart={(e) => {
                e.dataTransfer.effectAllowed = "move";
                e.dataTransfer.setData("text/plain", step);
                setDragged(index);
              }}
              onDragEnter={() => {
                if (dragged === null || dragged === index) return;
                move(dragged, index);
                setDragged(index);
              }}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => e.preventDefault()}
              onDragEnd={() => setDragged(null)}
              className={`flex items-center gap-3 rounded-lg border px-3 py-2 text-sm text-neutral-200 ${
                mark ? (right ? "border-emerald-400 bg-emerald-400/10" : "border-red-400 bg-red-400/10") : dragged === index ? "border-accent-400 bg-neutral-900 opacity-60" : "border-neutral-700 bg-neutral-900"
              } ${locked ? "" : "cursor-grab"}`}
            >
              <span className="w-5 shrink-0 text-center tabular-nums text-neutral-500">{index + 1}</span>
              <span className="flex-1 leading-6">{step}</span>
              {mark ? (
                <span className={right ? "text-emerald-400" : "text-red-400"}>
                  <span aria-hidden="true">{right ? "✓" : "✗"}</span>
                  <span className="sr-only">{right ? "In place" : "Out of place"}</span>
                </span>
              ) : (
                <span className="flex shrink-0">
                  <button type="button" data-up onClick={() => nudge(index, -1)} disabled={locked || index === 0} aria-label={`Move up: ${step}`} className="h-9 w-9 rounded text-neutral-400 hover:bg-white/5 hover:text-neutral-100 disabled:opacity-25">↑</button>
                  <button type="button" data-down onClick={() => nudge(index, 1)} disabled={locked || index === steps.length - 1} aria-label={`Move down: ${step}`} className="h-9 w-9 rounded text-neutral-400 hover:bg-white/5 hover:text-neutral-100 disabled:opacity-25">↓</button>
                </span>
              )}
            </li>
          );
        })}
      </ol>
      <p className="sr-only" aria-live="polite">{said}</p>
      {mark?.result === "wrong" && mark.steps && (
        <div className="mt-5">
          <p className="text-sm font-medium text-neutral-200">The order</p>
          <ol className="mt-2 list-decimal space-y-1 pl-6 text-sm leading-6 text-neutral-300">{mark.steps.map((step) => <li key={step}>{step}</li>)}</ol>
        </div>
      )}
      {!mark && <button type="button" onClick={() => answer({ steps })} disabled={busy} className="btn-primary mt-5">Check</button>}
    </div>
  );
}

interface Line { kind: "typed" | "output" | "nudge"; text: string }

/** Looks like a terminal and runs nothing: the server compares what was typed. */
export function TerminalCard({ card, busy, mark, answer }: CardProps<"terminal">) {
  const [text, setText] = useState("");
  const [lines, setLines] = useState<Line[]>([]);
  const [typed, setTyped] = useState<string[]>([]);
  /** Where the up arrow has got to. One past the end is a new line. */
  const [at, setAt] = useState(0);
  const draft = useRef("");
  const [hint, setHint] = useState("");
  const [showHint, setShowHint] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const screen = useRef<HTMLDivElement>(null);

  useEffect(() => input.current?.focus({ preventScroll: true }), [busy]);
  useEffect(() => {
    if (screen.current) screen.current.scrollTop = screen.current.scrollHeight;
  }, [lines]);

  async function run() {
    const line = text.trim();
    if (!line || busy) return;
    if (line === "clear") {
      setLines([]);
      setText("");
      return;
    }
    const reply = await answer({ text: line });
    if (!reply) return;
    setTyped([...typed, line]);
    setAt(typed.length + 1);
    setText("");
    setLines((now) => [...now, { kind: "typed", text: line }, ...(reply.retry ? [{ kind: "nudge" as const, text: reply.say }] : reply.output ? [{ kind: "output" as const, text: reply.output }] : [])]);
    if (reply.hint) setHint(reply.hint);
  }

  async function giveUp() {
    const reply = await answer({ text: "" });
    if (reply?.answer) setLines((now) => [...now, { kind: "typed", text: reply.answer! }, ...(reply.output ? [{ kind: "output" as const, text: reply.output }] : [])]);
  }

  function recall(step: number) {
    const next = Math.min(typed.length, Math.max(0, at + step));
    if (next === at) return;
    if (at === typed.length) draft.current = text;
    setAt(next);
    setText(typed[next] ?? draft.current);
  }

  const prompt = <span aria-hidden="true" className="select-none text-emerald-400">$ </span>;
  return (
    <div>
      {/* Clicking anywhere in the window types, as in a real one. A selection is left alone so output can be copied. */}
      <div onClick={() => !window.getSelection()?.toString() && input.current?.focus()} className="overflow-hidden rounded-xl border border-neutral-700 bg-neutral-950 font-mono text-[13px] leading-6 text-neutral-200">
        <p className="border-b border-neutral-800 bg-neutral-900 px-4 py-1.5 text-xs text-neutral-500">practice terminal · nothing here is run</p>
        <div ref={screen} className="max-h-72 min-h-36 overflow-auto px-4 py-3">
          <div aria-live="polite">
            {lines.map((line, index) => (
              <div key={index} className={`whitespace-pre ${line.kind === "nudge" ? "!whitespace-pre-wrap text-amber-300" : line.kind === "output" ? "text-neutral-400" : ""}`}>
                {line.kind === "typed" && prompt}{line.text}
              </div>
            ))}
          </div>
          {!mark && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                run();
              }}
              className="flex"
            >
              {prompt}
              <input
                ref={input}
                value={text}
                readOnly={busy}
                maxLength={300}
                onChange={(e) => setText(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
                  e.preventDefault();
                  recall(e.key === "ArrowUp" ? -1 : 1);
                }}
                aria-label="Command"
                autoCapitalize="none"
                autoComplete="off"
                autoCorrect="off"
                spellCheck={false}
                className="ml-2 min-w-0 flex-1 bg-transparent caret-accent-400 outline-none"
              />
            </form>
          )}
        </div>
      </div>
      {!mark && (
        <>
          {showHint && <p className="mt-3 text-sm text-amber-300">{hint}</p>}
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <button type="button" onClick={run} disabled={busy || !text.trim()} className="btn-primary">Run</button>
            {hint && !showHint && <button type="button" onClick={() => setShowHint(true)} className="btn-quiet">Hint</button>}
            <button type="button" onClick={giveUp} disabled={busy} className="btn-quiet">Show me</button>
          </div>
        </>
      )}
    </div>
  );
}

/** Read, put the text away, then answer from memory. */
export function ExplainCard({ card, busy, mark, answer }: CardProps<"explain">) {
  const [reading, setReading] = useState(true);
  const [text, setText] = useState("");
  const box = useRef<HTMLTextAreaElement>(null);
  const passage = useRef<HTMLDivElement>(null);
  const reread = useRef(false);
  const speech = useSpeechToText((phrase) => setText((current) => (current ? `${current} ${phrase}` : phrase)));

  useEffect(() => {
    if (!reading) box.current?.focus();
    else if (reread.current) passage.current?.focus();
  }, [reading]);

  function submit(value: string) {
    speech.stop();
    answer({ text: value });
  }

  if (reading) {
    return (
      <div>
        <div ref={passage} className="panel max-h-[50vh] overflow-y-auto p-5" tabIndex={0} role="region" aria-label="Passage">
          <div className="md" dangerouslySetInnerHTML={{ __html: mdToHtml(card.passage) }} />
        </div>
        <button type="button" onClick={() => setReading(false)} className="btn-primary mt-5">I've read it</button>
      </div>
    );
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        submit(text);
      }}
    >
      <label htmlFor="own-words" className="sr-only">Your answer</label>
      <textarea
        id="own-words"
        ref={box}
        rows={4}
        maxLength={2000}
        value={text}
        disabled={busy || Boolean(mark)}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && (e.metaKey || e.ctrlKey) && text.trim()) {
            e.preventDefault();
            submit(text);
          }
        }}
        placeholder="In your own words. One or two sentences is enough."
        className="field resize-y text-[15px] leading-6"
      />
      {mark?.answer && (
        <div className="mt-4 border-l-2 border-emerald-500/50 pl-3 text-sm leading-6">
          <p className="font-medium text-neutral-200">A good answer</p>
          <p className="mt-1 text-neutral-300">{mark.answer}</p>
        </div>
      )}
      {!mark && (
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <button type="submit" title="Ctrl+Enter" disabled={busy || !text.trim()} className="btn-primary">{busy ? "Reading…" : "Check"}</button>
          {busy && text.trim() && <span role="status" className="text-sm text-neutral-500">Your AI model has 20 seconds.</span>}
          <button type="button" onClick={() => { reread.current = true; setReading(true); }} disabled={busy} className="btn-quiet">Read again</button>
          <button type="button" onClick={() => submit("")} disabled={busy} className="btn-quiet">Show me</button>
          <DictateButton speech={speech} disabled={busy} />
        </div>
      )}
    </form>
  );
}
