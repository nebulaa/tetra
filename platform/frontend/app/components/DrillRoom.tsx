"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type MouseEvent } from "react";
import type { CardMark, Drill, DrillCard, DrillEnd } from "../lib/types";
import { ChoiceCard, ExplainCard, OrderCard, TerminalCard } from "./DrillCards";
import { send } from "./SettingsForms";
import TestButton from "./TestButton";

const KIND: Record<DrillCard["kind"], string> = { choice: "Pick one", order: "Put in order", terminal: "Type the command", explain: "Read, then explain" };

const TONE = {
  right: { label: "Correct", bar: "border-emerald-400/50 bg-emerald-400/10", text: "text-emerald-300" },
  partly: { label: "Partly", bar: "border-amber-400/50 bg-amber-400/10", text: "text-amber-300" },
  wrong: { label: "Not quite", bar: "border-red-400/50 bg-red-400/10", text: "text-red-300" },
};

const TIMER_KEY = "drill-timer";

interface Props { initial: Drill; practise: string | null; canTest: boolean }

/** One card at a time. A missed card goes to the back of the pile and comes back until it is right. */
export default function DrillRoom({ initial, practise, canTest }: Props) {
  const router = useRouter();
  const [drill, setDrill] = useState(initial);
  const [pile, setPile] = useState(initial.cards);
  const [at, setAt] = useState(0);
  const [mark, setMark] = useState<CardMark | null>(null);
  /** Whether the open card was let go: time ran out, or the learner asked to be shown. */
  const [passed, setPassed] = useState(false);
  const [first, setFirst] = useState<boolean[]>([]);
  const [run, setRun] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [end, setEnd] = useState<DrillEnd | null>(null);
  const [timed, setTimed] = useState(true);
  const heading = useRef<HTMLHeadingElement>(null);
  const next = useRef<HTMLButtonElement>(null);
  const compared = useRef<HTMLParagraphElement>(null);
  const endHeading = useRef<HTMLHeadingElement>(null);
  /** Moves focus to the new card. The first card of the page leaves it alone. */
  const moved = useRef(false);
  const settledAt = useRef(0);
  const shownAt = useRef(0);
  /** What was used to answer. Sending disables it, which drops focus. */
  const used = useRef<HTMLElement | null>(null);

  const card = pile[at];
  const total = drill.cards.length;
  const again = at >= total;
  const settled = mark?.result ?? null;
  // What is left counts a missed card again, so the bar stands still for it and is full exactly at the end.
  const done = total - (pile.length - at) + (settled ? 1 : 0);

  useEffect(() => setTimed(localStorage.getItem(TIMER_KEY) !== "off"), []);
  useEffect(() => {
    shownAt.current = Date.now();
    if (moved.current) heading.current?.focus();
  }, [at, drill]);
  useEffect(() => {
    if (!settled) return;
    settledAt.current = Date.now();
    next.current?.focus();
  }, [settled]);
  useEffect(() => {
    if (error && !busy) used.current?.focus();
  }, [error, busy]);
  const comparing = Boolean(mark) && !settled;
  useEffect(() => {
    if (comparing) compared.current?.focus();
  }, [comparing]);
  useEffect(() => {
    if (end) endHeading.current?.focus();
  }, [end]);

  function switchTimer() {
    localStorage.setItem(TIMER_KEY, timed ? "off" : "on");
    setTimed(!timed);
  }

  async function answer(body: { text?: string; steps?: string[] }): Promise<CardMark | null> {
    used.current = document.activeElement as HTMLElement | null;
    setBusy(true);
    setError("");
    try {
      const reply: CardMark = await send(`/api/drill/${card.topic_id}/${card.kind}/${card.n}`, "POST", body);
      // A command that is off can be typed again, so the card stays open.
      if (!reply.retry) {
        setMark(reply);
        setPassed(body.text === "");
        if (reply.result) settle(reply.result);
      }
      return reply;
    } catch (err) {
      setError(err instanceof Error ? err.message : "That did not send. Try again.");
      return null;
    } finally {
      setBusy(false);
    }
  }

  function settle(result: NonNullable<CardMark["result"]>) {
    setRun(result === "right" ? run + 1 : 0);
    if (!again) setFirst([...first, result === "right"]);
    if (returns(card, result)) setPile([...pile, card]);
  }

  /** With no model to judge an answer, the learner says how it compares. */
  function compare(result: "right" | "partly") {
    setMark({ ...mark!, result, say: "" });
    settle(result);
  }

  async function go() {
    // A second Enter meant for the command would skip the explanation.
    if (Date.now() - settledAt.current < 400) return;
    moved.current = true;
    if (at + 1 < pile.length) {
      setMark(null);
      setError("");
      setAt(at + 1);
      return;
    }
    setBusy(true);
    setError("");
    try {
      setEnd(await send(`/api/drill/${drill.topic_id}/finish`, "POST"));
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "That did not save. Try again.");
    } finally {
      setBusy(false);
    }
  }

  async function restart() {
    setBusy(true);
    setError("");
    try {
      const fresh: Drill = await send(`/api/drill/${drill.topic_id}`, "GET");
      setDrill(fresh);
      setPile(fresh.cards);
      setAt(0);
      setMark(null);
      setFirst([]);
      setRun(0);
      setEnd(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "A new drill could not start.");
    } finally {
      setBusy(false);
    }
  }

  /** The second click of a double-click on Continue lands on the next card, where it could answer it. */
  function dropStray(e: MouseEvent) {
    if (e.detail < 2 || Date.now() - shownAt.current > 600) return;
    e.preventDefault();
    e.stopPropagation();
  }

  if (end) {
    const right = first.filter(Boolean).length;
    const { days_this_week: days, days_needed: needed, weeks } = end.streak;
    return (
      <section className="py-10 text-center">
        <p className="text-sm text-neutral-500">{drill.title}</p>
        <h1 ref={endHeading} tabIndex={-1} className="mt-2 text-3xl font-semibold tracking-tight text-emerald-300 outline-none">{right === total ? "Flawless" : "Drill done"}</h1>
        <dl className="mx-auto mt-8 grid max-w-md grid-cols-3 gap-3">
          {[
            ["First try", `${right}/${total}`],
            ["XP", `+${end.xp_awarded}`],
            [weeks > 0 ? "Week streak" : "Days this week", weeks > 0 ? weeks : `${days}/${needed}`],
          ].map(([label, value]) => (
            <div key={label} className="panel flex flex-col-reverse p-4">
              <dt className="mt-1 text-xs text-neutral-500">{label}</dt>
              <dd className="text-2xl font-semibold tabular-nums text-neutral-100">{value}</dd>
            </div>
          ))}
        </dl>
        {end.xp_awarded === 0 && <p className="mt-4 text-sm text-neutral-500">A drill pays once a day for each topic.</p>}
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          {canTest && <TestButton tier="topic" targetId={drill.topic_id} label="Take the test" />}
          {practise && <Link href={practise} className={canTest ? "btn-quiet" : "btn-primary"}>Practise</Link>}
          <button type="button" onClick={restart} disabled={busy} className="btn-quiet">Another drill</button>
          <Link href={drill.href} className="btn-quiet">Back</Link>
        </div>
        {error && <p role="alert" className="mt-4 text-sm text-red-400">{error}</p>}
      </section>
    );
  }

  const props = { busy, mark, answer };
  const tone = settled && TONE[settled];
  return (
    <div>
      <header className="flex items-center gap-4">
        <Link href={drill.href} aria-label="Leave the drill" className="text-xl leading-none text-neutral-500 hover:text-neutral-200">✕</Link>
        <div className="h-3 flex-1 overflow-hidden rounded-full bg-neutral-800" role="progressbar" aria-label="Drill" aria-valuenow={done} aria-valuemin={0} aria-valuemax={total}>
          <div className="h-full rounded-full bg-emerald-400 transition-all duration-500" style={{ width: `${(done / total) * 100}%` }} />
        </div>
        <span className="w-20 whitespace-nowrap text-right text-sm tabular-nums text-amber-400">{run >= 2 && `${run} in a row`}</span>
      </header>

      <section key={at} onClickCapture={dropStray} className="mt-8">
        <div className="flex items-center justify-between gap-4 text-sm text-neutral-500">
          <p>{KIND[card.kind]}{again && <span className="ml-2 text-amber-300">Once more</span>}</p>
          {card.kind === "choice" && !mark && <button type="button" onClick={switchTimer} className="hover:text-neutral-200">{timed ? "Turn timer off" : "Turn timer on"}</button>}
        </div>
        <h1 ref={heading} tabIndex={-1} className="mb-6 mt-2 break-words text-xl font-semibold leading-8 text-neutral-100 outline-none">{card.q}</h1>

        {card.kind === "choice" && <ChoiceCard card={card} timed={timed} {...props} />}
        {card.kind === "order" && <OrderCard card={card} {...props} />}
        {card.kind === "terminal" && <TerminalCard card={card} {...props} />}
        {card.kind === "explain" && <ExplainCard card={card} {...props} />}

        {error && <p role="alert" className="mt-4 text-sm text-red-400">{error}</p>}

        {mark && !settled && (
          <div className="panel mt-6 p-5">
            {mark.say && <p className="mb-3 text-sm text-amber-300">{mark.say}</p>}
            <p ref={compared} tabIndex={-1} className="text-neutral-200 outline-none">Did yours make the same point?</p>
            <div className="mt-4 flex gap-3">
              <button type="button" onClick={() => compare("right")} className="btn-primary">Yes</button>
              <button type="button" onClick={() => compare("partly")} className="btn-quiet">Not fully</button>
            </div>
          </div>
        )}
        {mark && tone && (
          <div className={`mt-6 rounded-xl border p-5 ${tone.bar}`}>
            <div role="status">
              <p className={`text-lg font-semibold ${tone.text}`}>{!passed ? tone.label : card.kind === "choice" ? "Time ran out" : "Now you know"}</p>
              {mark.say && <p className="mt-1 leading-7 text-neutral-200">{mark.say}</p>}
              {returns(card, settled) && <p className="mt-1 text-sm text-neutral-400">This one comes back at the end.</p>}
            </div>
            <button ref={next} type="button" onClick={go} disabled={busy} className="btn-primary mt-4">{at + 1 < pile.length ? "Continue" : "Finish"}</button>
          </div>
        )}
      </section>
    </div>
  );
}

/** An explain card does not come back: its answer was just read, so writing it again would be copying. */
function returns(card: DrillCard, result: CardMark["result"]): boolean {
  return card.kind !== "explain" && result === "wrong";
}
