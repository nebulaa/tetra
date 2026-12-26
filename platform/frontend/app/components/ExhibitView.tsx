"use client";
import { useRef, useState } from "react";
import type { Exhibit } from "../lib/types";

interface Props {
  exhibit: Exhibit;
  /** Given when the learner can mark lines. */
  marks?: Set<number>;
  onToggle?: (line: number) => void;
  /** Given once the question is closed. */
  spotted?: { found: number[]; missed: number[]; wrong: number[] } | null;
}

const RESULT = {
  found: { row: "bg-emerald-500/15", sign: "✓", tone: "text-emerald-400", label: "Found" },
  missed: { row: "bg-amber-500/15", sign: "✗", tone: "text-amber-400", label: "Missed" },
  wrong: { row: "bg-red-500/10", sign: "–", tone: "text-red-400", label: "Marked, but fine" },
};

/** Lines holding only brackets cannot be marked. The server applies the same rule. */
const markable = (line: string) => /[\p{L}\p{N}_]/u.test(line);

/** The policy, workflow, log or code a question is about. */
export default function ExhibitView({ exhibit, marks, onToggle, spotted }: Props) {
  const lines = exhibit.text.split("\n");
  const choices = lines.map((line, i) => (markable(line) ? i + 1 : 0)).filter(Boolean);
  const [active, setActive] = useState(choices[0]);
  const rows = useRef(new Map<number, HTMLDivElement>());

  function move(from: number, key: string) {
    const at = choices.indexOf(from);
    const to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: choices.length - 1 }[key];
    if (to === undefined || !choices[to]) return;
    setActive(choices[to]);
    rows.current.get(choices[to])?.focus();
  }

  const result = (line: number) =>
    spotted?.found.includes(line) ? RESULT.found : spotted?.missed.includes(line) ? RESULT.missed : spotted?.wrong.includes(line) ? RESULT.wrong : null;

  const content = lines.map((line, index) => {
    const number = index + 1;
    const cells = (sign: string, tone: string) => (
      <>
        <span aria-hidden="true" className={`w-4 shrink-0 text-center ${tone}`}>{sign}</span>
        <span aria-hidden="true" className="w-6 shrink-0 select-none text-right text-neutral-500">{number}</span>
        <code className="whitespace-pre">{line || " "}</code>
      </>
    );
    if (marks && onToggle && markable(line)) {
      const on = marks.has(number);
      return (
        <div
          key={number}
          ref={(el) => {
            if (el) rows.current.set(number, el);
            else rows.current.delete(number);
          }}
          role="option"
          aria-selected={on}
          aria-label={`Line ${number}: ${line.trim()}`}
          tabIndex={number === active ? 0 : -1}
          onClick={() => {
            setActive(number);
            onToggle(number);
          }}
          onKeyDown={(e) => {
            if (e.key === " " || (e.key === "Enter" && !e.ctrlKey && !e.metaKey)) {
              e.preventDefault();
              onToggle(number);
            } else if (["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key)) {
              e.preventDefault();
              move(number, e.key);
            }
          }}
          className={`flex cursor-pointer gap-3 px-3 outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent-400 ${on ? "bg-red-500/20 text-neutral-100" : "hover:bg-neutral-800/70"}`}
        >
          {cells(on ? "●" : "", "text-red-400")}
        </div>
      );
    }
    const mark = result(number);
    return (
      <div key={number} role={marks ? "presentation" : undefined} className={`flex gap-3 px-3 ${mark?.row ?? ""}`}>
        {mark && <span className="sr-only">{mark.label}, line {number}: </span>}
        {cells(mark?.sign ?? "", mark?.tone ?? "")}
      </div>
    );
  });

  return (
    <figure className="overflow-hidden rounded-xl border border-neutral-800 bg-neutral-950">
      <figcaption className="border-b border-neutral-800 px-4 py-2 text-sm text-neutral-400">{exhibit.title}</figcaption>
      <div className="overflow-x-auto py-2 font-mono text-[13px] leading-6 text-neutral-300">
        <div className="w-max min-w-full" {...(marks ? { role: "listbox", "aria-multiselectable": true, "aria-label": `Lines of ${exhibit.title}` } : {})}>
          {content}
        </div>
      </div>
    </figure>
  );
}
