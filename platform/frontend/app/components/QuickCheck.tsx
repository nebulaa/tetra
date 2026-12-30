"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Quiz } from "../lib/types";
import TestButton from "./TestButton";

interface Props {
  topicId: string;
  questions: Quiz["questions"];
  /** Where Practice is, when a model is connected. */
  practise: string | null;
  drill: string | null;
}

interface Mark { right: boolean; answer: string; why: string }

interface Result { correct: number; total: number; passed: boolean; can_test: boolean }

/** One question at a time: is this topic already known? */
export default function QuickCheck({ topicId, questions, practise, drill }: Props) {
  const router = useRouter();
  const [answers, setAnswers] = useState<string[]>([]);
  /** For the question on screen, once it is answered. */
  const [mark, setMark] = useState<Mark | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");

  async function submit(all: string[]) {
    setError("");
    try {
      const res = await fetch(`/api/quiz/${topicId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers: all }),
      });
      if (!res.ok) throw new Error();
      const data: Result = await res.json();
      setResult(data);
      return true;
    } catch {
      setError("That did not save. Try again.");
      return false;
    }
  }

  async function choose(option: string) {
    setError("");
    setBusy(true);
    try {
      const res = await fetch(`/api/quiz/${topicId}/${answers.length}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answer: option }),
      });
      if (!res.ok) throw new Error();
      setMark(await res.json());
      setAnswers([...answers, option]);
    } catch {
      setError("That did not send. Try again.");
    } finally {
      setBusy(false);
    }
  }

  async function next() {
    if (answers.length < questions.length || (await submit(answers))) setMark(null);
  }

  async function skip() {
    if (await submit([])) router.refresh();
  }

  if (result && !mark) {
    return (
      <div role="status">
        <p className="text-neutral-200">
          {result.correct} of {result.total}. {!result.passed ? "Worth learning." : result.can_test ? "You know this. Test to check it off." : "You know this."}
        </p>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          {result.passed && result.can_test && <TestButton tier="topic" targetId={topicId} label="Take the test" />}
          {!result.passed && practise && <Link href={practise} className="btn-primary">Practise</Link>}
          {!result.passed && drill && <Link href={drill} className={practise ? "btn-quiet" : "btn-primary"}>Drill</Link>}
          <button onClick={() => router.refresh()} className="btn-quiet">Read</button>
        </div>
      </div>
    );
  }

  // Once answered, the question stays up until "Next".
  const at = mark ? answers.length - 1 : answers.length;
  const question = questions[Math.min(at, questions.length - 1)];
  const chosen = answers[at];
  return (
    <div>
      <div className="flex items-center gap-3 text-sm text-neutral-500">
        <p>Know this already? {at + 1} of {questions.length}</p>
        <span className="flex gap-1" aria-hidden="true">
          {questions.map((_, i) => <span key={i} className={`h-1.5 w-6 rounded-full ${i < answers.length ? "bg-neutral-500" : i === at ? "bg-accent-400" : "bg-neutral-800"}`} />)}
        </span>
      </div>
      <fieldset key={at} disabled={busy || Boolean(mark)} className="mt-3 space-y-2">
        <legend className="mb-4 text-lg text-neutral-100">{question.q}</legend>
        {question.options.map((option) => {
          const good = mark?.answer === option;
          const bad = mark && !good && chosen === option;
          return (
            <button
              key={option}
              onClick={() => choose(option)}
              className={`btn-quiet w-full !justify-start !py-3 text-left ${mark ? "disabled:!opacity-100" : ""} ${good ? "!border-emerald-400 !bg-emerald-400/10" : bad ? "!border-red-400 !bg-red-400/10" : "bg-neutral-900 hover:!border-accent-400"}`}
            >
              {option}
              <span aria-hidden="true" className={`ml-auto w-4 shrink-0 text-right ${good ? "text-emerald-400" : "text-red-400"}`}>{good ? "✓" : bad ? "✗" : ""}</span>
            </button>
          );
        })}
      </fieldset>
      {mark ? (
        <>
          <p role="status" className="mt-4 leading-7 text-neutral-300">
            <span className={`font-semibold ${mark.right ? "text-emerald-400" : "text-red-400"}`}>{mark.right ? "Correct." : "Wrong."}</span> {mark.why}
          </p>
          <button onClick={next} autoFocus className="btn-primary mt-4">{answers.length === questions.length ? "Finish" : "Next"}</button>
        </>
      ) : (
        <div className="mt-5 flex justify-between gap-4 text-sm text-neutral-500">
          <button onClick={() => choose("")} disabled={busy} className="hover:text-neutral-200">I don't know</button>
          <button onClick={skip} disabled={busy} className="hover:text-neutral-200">Skip</button>
        </div>
      )}
      {error && <p role="alert" className="mt-3 text-sm text-red-400">{error}</p>}
    </div>
  );
}
