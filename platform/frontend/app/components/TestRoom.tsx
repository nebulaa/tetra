"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ClosedQuestion, Fight, FightResult } from "../lib/types";
import { useSpeechToText } from "../lib/useSpeechToText";
import DictateButton from "./DictateButton";
import Fold from "./Fold";
import Stars from "./Stars";
import ExhibitView from "./ExhibitView";
import TestButton from "./TestButton";
import GrowthPanel from "./GrowthPanel";

const KIND = { topic: "Topic test", module: "Module test", track: "Final test", review: "Review", capstone: "Capstone" };

const VERDICT = {
  understood: { title: "Understood", tone: "text-emerald-300" },
  shaky: { title: "Shaky", tone: "text-amber-300" },
  not_yet: { title: "Not yet", tone: "text-red-300" },
};

function reviewVerdict(fight: Fight) {
  const kept = fight.history.filter((q) => q.score >= fight.pass_score).length;
  const all = fight.history.length;
  return { title: `${kept} of ${all} held up`, tone: kept === all ? "text-emerald-300" : kept > 0 ? "text-amber-300" : "text-red-300" };
}

function scoreTone(score: number, pass: number): string {
  return score >= pass ? "text-emerald-300" : "text-red-300";
}

function clock(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

function toggled(set: Set<number>, value: number): Set<number> {
  const next = new Set(set);
  if (!next.delete(value)) next.add(value);
  return next;
}

function Rubric({ question }: { question: ClosedQuestion }) {
  return (
    <ul className="mt-2 space-y-1.5 text-sm">
      {question.rubric.map((point, index) => {
        const hit = question.hit.includes(index);
        const half = question.partial.includes(index);
        return (
          <li key={index} className={`flex gap-2 ${hit ? "text-neutral-300" : "text-neutral-400"}`}>
            <span aria-hidden="true" className={hit ? "text-emerald-400" : half ? "text-amber-400" : "text-red-400"}>{hit ? "✓" : half ? "~" : "✗"}</span>
            <span><span className="sr-only">{hit ? "Covered: " : half ? "Partly covered: " : "Missed: "}</span>{point}</span>
          </li>
        );
      })}
      {question.missed > question.rubric.length - question.hit.length && (
        <li className="flex gap-2 text-neutral-400">
          <span aria-hidden="true" className="text-red-400">✗</span>
          {question.missed} {question.missed === 1 ? "point" : "points"} missed{question.halfway > 0 && `, ${question.halfway} of them partly covered`}. You see {question.missed === 1 ? "it" : "them"} when you pass.
        </li>
      )}
    </ul>
  );
}

function WrongClaims({ claims }: { claims: string[] }) {
  if (claims.length === 0) return null;
  return (
    <div className="mt-2 text-sm">
      <p className="font-medium text-red-300">Not correct</p>
      <ul className="mt-1 space-y-1 text-neutral-200">
        {claims.map((claim) => <li key={claim}>{claim}</li>)}
      </ul>
    </div>
  );
}

/** After a fight: one entry per topic with something missed, and the ideas to work on. */
function reviewList(gaps: FightResult["gaps"]) {
  const topics = new Map<string, { title: string; href: string; spar: boolean; ideas: Set<string> }>();
  for (const gap of gaps) {
    if (!gap.topic) continue;
    const entry = topics.get(gap.topic.href) ?? { ...gap.topic, spar: Boolean(gap.spar), ideas: new Set<string>() };
    gap.ideas?.forEach((idea) => entry.ideas.add(idea));
    topics.set(gap.topic.href, entry);
  }
  return [...topics.values()];
}

export default function TestRoom({ initial }: { initial: Fight }) {
  const router = useRouter();
  const [fight, setFight] = useState(initial);
  const [text, setText] = useState(initial.current?.repair?.text ?? "");
  const [left, setLeft] = useState(initial.seconds_left);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [ticked, setTicked] = useState<Set<number>>(new Set());
  const [marks, setMarks] = useState<Set<number>>(new Set());
  const box = useRef<HTMLTextAreaElement>(null);
  const speech = useSpeechToText((phrase) => setText((current) => (current ? `${current} ${phrase}` : phrase)));

  const answering = fight.phase === "answer";
  const spotting = fight.current?.move === "spot";
  const repair = fight.current?.repair;

  const apply = useCallback(
    (next: Fight) => {
      setFight(next);
      setLeft(next.seconds_left);
      setText(next.current?.repair?.text ?? "");
      setTicked(new Set());
      setMarks(new Set());
      if (next.phase === "done") router.refresh();
    },
    [router],
  );

  const post = useCallback(
    async (path: string, body: object) => {
      setBusy(true);
      setError("");
      try {
        const res = await fetch(`/api/boss/${fight.id}/${path}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail ?? "The examiner did not respond.");
        apply(data as Fight);
      } catch (err) {
        setError(err instanceof Error ? err.message : "The examiner did not respond.");
      } finally {
        setBusy(false);
      }
    },
    [apply, fight.id],
  );

  const submit = useCallback(() => {
    speech.stop();
    post("answer", spotting ? { marks: [...marks] } : { text });
  }, [marks, post, speech, spotting, text]);

  // The clock runs only while the learner can type. It stops while the answer is scored.
  useEffect(() => {
    if (!answering || busy || left === null) return;
    if (left <= 0) {
      // A failed submit leaves an error on screen; do not retry it in a loop.
      if (!error) submit();
      return;
    }
    const timer = setTimeout(() => setLeft((s) => (s === null ? s : s - 1)), 1000);
    return () => clearTimeout(timer);
  }, [answering, busy, error, left, submit]);

  useEffect(() => {
    if (answering && !busy) box.current?.focus();
  }, [answering, busy, fight.idx, fight.current?.exchange.length]);

  const done = fight.phase === "done" && fight.result;
  const verdict = fight.result && (fight.tier === "review" ? reviewVerdict(fight) : VERDICT[fight.result.verdict]);
  const review = done ? reviewList(done.gaps) : [];
  const last = fight.history[fight.history.length - 1];
  const points = fight.hp_max - fight.hp;
  const pct = Math.round((points / fight.hp_max) * 100);
  const urgent = left !== null && left <= 15;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <header>
        <p className="flex justify-between gap-4 text-sm text-neutral-500">
          {KIND[fight.tier]}
          {fight.shields_max > 0 && !done && <span>{fight.shields} {fight.shields === 1 ? "miss" : "misses"} left</span>}
        </p>
        {fight.title !== KIND[fight.tier] && <h1 className="mt-1 page-title">{fight.title}</h1>}
        {fight.tier !== "review" && !done && (
            <div title={`${points} of ${fight.hp_max} points to pass`} className="mt-4 h-1.5 overflow-hidden rounded-full bg-neutral-800" role="progressbar" aria-label="Points towards a pass" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
              <div className="h-full rounded-full bg-emerald-500 transition-all duration-700" style={{ width: `${pct}%` }} />
            </div>
        )}
      </header>

      {fight.notice && <p className="rounded-lg border border-amber-900/50 bg-amber-950/20 px-4 py-3 text-sm text-amber-200">{fight.notice}</p>}

      {!done && last && (
        <section className="border-l-2 border-neutral-700 pl-4" aria-live="polite">
          <p className="text-sm text-neutral-300">
            <span className="sr-only">Last answer: </span>
            <span className={`mr-2 font-semibold tabular-nums ${scoreTone(last.score, fight.pass_score)}`}>{last.score}</span>
            {last.feedback}
          </p>
          <WrongClaims claims={last.wrong_claims} />
          {last.spotted && last.hit.length > 0 && <Rubric question={last} />}
        </section>
      )}

      {!done && fight.current && (
        <section className="space-y-4">
          <div className="flex items-baseline justify-between gap-4">
            <h2 className="text-sm text-neutral-400">
              Question {fight.idx + 1} of {fight.total}
              {fight.current.is_followup && (repair ? " second try" : " follow-up")}
            </h2>
            {answering && left !== null && (
              <span className={`text-2xl font-semibold tabular-nums ${urgent ? "text-red-400" : "text-neutral-100"}`} role="timer" aria-label="Time left">
                {clock(Math.max(0, left))}
              </span>
            )}
          </div>
          {answering && left !== null && (
            <div className="h-1 overflow-hidden rounded-full bg-neutral-800" aria-hidden="true">
              <div className={`h-full ${urgent ? "bg-red-500" : "bg-accent-400"} transition-all duration-1000 ease-linear`} style={{ width: `${(Math.max(0, left) / fight.seconds) * 100}%` }} />
            </div>
          )}

          <div className="space-y-3">
            {fight.current.exchange.map((turn, index) =>
              turn.role === "boss" ? (
                <p key={index} className="whitespace-pre-line rounded-xl rounded-tl-sm border border-neutral-800 bg-neutral-900 p-4 text-lg leading-7 text-neutral-100">{turn.text}</p>
              ) : (
                <p key={index} className="ml-8 whitespace-pre-line rounded-xl rounded-tr-sm bg-accent-950/50 p-4 text-sm leading-6 text-neutral-200">{turn.text}</p>
              ),
            )}
          </div>

          {fight.current.exhibit && !repair && (
            <ExhibitView
              key={fight.idx}
              exhibit={fight.current.exhibit}
              {...(spotting && answering
                ? {
                    marks,
                    onToggle: (line: number) => {
                      if (!busy) setMarks((prev) => toggled(prev, line));
                    },
                  }
                : {})}
            />
          )}

          {repair && (
            <div className="panel p-4 text-sm">
              <p className="font-medium text-neutral-200">Must keep working</p>
              <ul className="mt-1.5 list-disc space-y-1 pl-5 text-neutral-300">
                {repair.must_work.map((item) => <li key={item}>{item}</li>)}
              </ul>
              <p className="mt-3 text-neutral-400">
                And it must refuse {repair.must_stop} {repair.must_stop === 1 ? "request" : "requests"} you do not see.
              </p>
            </div>
          )}

          {answering && spotting ? (
            <div>
              <p className="text-sm text-neutral-400" aria-live="polite">
                {fight.current.to_find} {fight.current.to_find === 1 ? "problem" : "problems"}, one line each. {marks.size} marked. Wrong marks cost points.
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-3">
                <button type="button" onClick={submit} disabled={busy || marks.size === 0} className="btn-primary">Answer</button>
                {!fight.interview && (
                  <button type="button" onClick={() => post("answer", { marks: [] })} disabled={busy} className="btn-quiet">Skip</button>
                )}
                <span className="sr-only">Use the arrow keys and Space to mark lines.</span>
              </div>
            </div>
          ) : answering ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                submit();
              }}
            >
              <label htmlFor="answer" className={repair ? "mb-2 block text-sm text-neutral-400" : "sr-only"}>{repair ? fight.current.exhibit?.title : "Your answer"}</label>
              <textarea
                id="answer"
                ref={box}
                rows={repair ? Math.min(30, text.split("\n").length + 2) : 7}
                spellCheck={!repair}
                wrap={repair ? "off" : "soft"}
                value={text}
                disabled={busy}
                onChange={(e) => setText(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && (e.metaKey || e.ctrlKey) && text.trim()) submit();
                }}
                placeholder="In your own words"
                className={`field resize-y leading-6 ${repair ? "font-mono text-[13px]" : "text-[15px]"}`}
              />
              <div className="mt-3 flex flex-wrap items-center gap-3">
                <button type="submit" title="Ctrl+Enter" disabled={busy || !text.trim()} className="btn-primary">
                  {repair ? "Try it" : busy ? "Scoring…" : "Answer"}
                </button>
                {!fight.interview && (
                  <button type="button" onClick={() => post("answer", { text: "" })} disabled={busy} className="btn-quiet">Skip</button>
                )}
                {repair && (
                  <button type="button" onClick={() => setText(fight.current?.exhibit?.text ?? "")} disabled={busy} className="btn-quiet">Start over</button>
                )}
                {!repair && <DictateButton speech={speech} disabled={busy} />}
              </div>
            </form>
          ) : (
            fight.current.rubric && (
              <div className="panel p-5">
                <h3 className="font-medium text-neutral-100">Tick what you covered</h3>
                <ul className="mt-4 space-y-3">
                  {fight.current.rubric.map((point, index) => (
                    <li key={index}>
                      <label className="flex cursor-pointer gap-3 text-sm text-neutral-200">
                        <input
                          type="checkbox"
                          className="mt-1 h-4 w-4 accent-accent-500"
                          checked={ticked.has(index)}
                          onChange={() => setTicked((prev) => toggled(prev, index))}
                        />
                        <span>{point}</span>
                      </label>
                    </li>
                  ))}
                </ul>
                <button onClick={() => post("grade", { hit: [...ticked] })} disabled={busy} className="btn-primary mt-5">
                  Save
                </button>
              </div>
            )
          )}
          {error && <p role="alert" className="text-sm text-red-400">{error}</p>}
        </section>
      )}

      {done && fight.result && verdict && (
        <section className="space-y-6" aria-live="polite">
          <div>
            <p className={`text-3xl font-semibold ${verdict.tone}`}>{verdict.title}</p>
            <p className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2 tabular-nums text-neutral-400">
              <span title="Average score">{fight.result.average}/100</span>
              {fight.tier !== "review" && <Stars count={fight.result.stars} />}
              <span title={fight.result.xp_awarded < fight.result.xp_value ? "A replay pays only the improvement over your best" : undefined}>+{fight.result.xp_awarded} XP</span>
              {fight.result.level_after > fight.result.level_before && <span className="text-emerald-300">Level {fight.result.level_after}</span>}
            </p>
            {fight.result.held?.map((topic) => (
              <p key={topic.title} className="mt-3 text-sm text-sky-300">{topic.title} is held.{topic.rank && ` New rank in ${topic.track}: ${topic.rank}.`}</p>
            ))}
            {fight.result.summary && <p className="mt-5 max-w-[68ch] leading-7 text-neutral-200">{fight.result.summary}</p>}
            <div className="mt-6 flex flex-wrap gap-3">
              {fight.next && <Link href={fight.next.href} className="btn-primary">Next: {fight.next.title}</Link>}
              <Link href={fight.back} className={fight.next || (review.length > 0 && !fight.result.won) ? "btn-quiet" : "btn-primary"}>Back</Link>
              {fight.tier !== "review" && <TestButton tier={fight.tier} targetId={fight.target_id} difficulty={fight.difficulty} interview={fight.interview} label="Try again" quiet />}
            </div>
          </div>

          {review.length > 0 && (
            <div>
              <h2 className="font-medium text-neutral-100">Work on</h2>
              <ul className="mt-1">
                {review.map((topic) => (
                  <li key={topic.href} className="flex items-center justify-between gap-4 border-b border-neutral-800 py-3">
                    <div>
                      <p className="text-neutral-200">{topic.title}</p>
                      {topic.ideas.size > 0 && <p className="mt-1 text-sm text-neutral-400">{[...topic.ideas].join(". ")}.</p>}
                    </div>
                    <Link href={topic.spar ? `${topic.href}/spar` : topic.href} className={fight.result!.won ? "btn-quiet" : "btn-primary"}>{topic.spar ? "Practise" : "Read"}</Link>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="border-t border-neutral-800">
            {fight.result.growth && (fight.result.growth.first || fight.result.growth.turned_around.length > 0) && <Fold title="First and best answer"><GrowthPanel growth={fight.result.growth} /></Fold>}
            {fight.history.map((question, index) => (
              <Fold
                key={index}
                title={<span className="line-clamp-1">{question.exchange[0].text}</span>}
                meta={<span className={`font-semibold ${scoreTone(question.score, fight.pass_score)}`}>{question.score}</span>}
              >
                <p className="whitespace-pre-line text-neutral-200">{question.exchange[0].text}</p>
                {question.feedback && <p className="mt-2 text-sm text-neutral-300">{question.feedback}</p>}
                <WrongClaims claims={question.wrong_claims} />
                {question.exhibit && <div className="mt-3"><ExhibitView exhibit={{ ...question.exhibit, text: question.repaired ?? question.exhibit.text }} spotted={question.spotted} /></div>}
                <Rubric question={question} />
                {question.solution && question.exhibit && question.score < 100 && (
                  <details className="mt-3 text-sm">
                    <summary className="cursor-pointer text-neutral-400 hover:text-neutral-200">One policy that works</summary>
                    <div className="mt-2"><ExhibitView exhibit={{ ...question.exhibit, text: question.solution }} /></div>
                  </details>
                )}
                <details className="mt-3 text-sm">
                  <summary className="cursor-pointer text-neutral-400 hover:text-neutral-200">What you said</summary>
                  <div className="mt-2 space-y-2">
                    {question.exchange.slice(1).map((turn, i) => (
                      <p key={i} className={`whitespace-pre-line ${turn.role === "boss" ? "text-neutral-300" : "border-l-2 border-accent-400/40 pl-3 text-neutral-400"}`}>{turn.text}</p>
                    ))}
                  </div>
                </details>
              </Fold>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
