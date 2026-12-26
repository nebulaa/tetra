"use client";
import Link from "next/link";
import { useEffect, useRef } from "react";
import type { Lesson, PathState, TrackNode } from "../lib/types";

const W = 122;
const H = 66;
const GAP = 18;
const ROW = 74;

interface Props {
  track: TrackNode;
  states: Record<string, PathState>;
  held: string[];
  due: string[];
  /** Topics whose quick check was passed. */
  known: string[];
  current: string | null;
  /** Workshop lessons that hang in this track. */
  lessons: Lesson[];
  /** Ids of everything whose test was passed. */
  passed: string[];
}

interface Node {
  id: string;
  title: string;
  href: string;
  look: string;
  /** Said on hover and to screen readers. */
  note: string;
  children: Node[];
}

const LOCKED = "border-neutral-800 bg-neutral-950 text-neutral-400";
const DONE = "border-emerald-500 bg-emerald-950 text-white";
const OPEN = "border-accent-400 bg-neutral-900 text-neutral-100";
const KNOWN = "border-emerald-500 border-dashed bg-emerald-500/10 text-neutral-100";

/** How many rows a branch takes: one for each of its ends. */
const rows = (node: Node): number => Math.max(1, node.children.reduce((sum, c) => sum + rows(c), 0));
const levels = (node: Node): number => 1 + Math.max(0, ...node.children.map(levels));

/**
 * A mind map: the track in the middle, a branch for each module on either side, and
 * each topic growing from the one it needs. A Workshop lesson grows from its topic,
 * or starts a branch of its own.
 */
export default function TrackGraph({ track, states, held, due, known, current, lessons, passed }: Props) {
  const scroller = useRef<HTMLDivElement>(null);
  // On a narrow screen, start at the middle.
  useEffect(() => {
    const el = scroller.current;
    if (el) el.scrollLeft = (el.scrollWidth - el.clientWidth) / 2;
  }, [track.id]);

  const everything = track.modules.flatMap((m) => m.topics);
  const title = Object.fromEntries(everything.map((t) => [t.id, t.title]));
  const byId: Record<string, Node> = {};

  const branches: Node[] = track.modules.map((module) => {
    const count = module.topics.filter((t) => states[t.id] === "done").length;
    const branch: Node = {
      id: module.id,
      title: module.title,
      href: `#test-${module.id}`,
      look: `font-semibold ${count === module.topics.length ? DONE : "border-transparent bg-neutral-800 text-neutral-100"}`,
      note: `${count} of ${module.topics.length} checked off. Go to its module test`,
      children: [],
    };
    for (const topic of module.topics) {
      const state = states[topic.id];
      const isHeld = held.includes(topic.id);
      const isDue = due.includes(topic.id);
      const isKnown = state !== "done" && known.includes(topic.id);
      const word = isDue ? "Review due" : isHeld ? "Held" : isKnown ? "Quick check passed" : { done: "Checked off", open: "Open", later: "Later" }[state];
      const look = isDue
        ? "border-amber-400 bg-neutral-900 text-neutral-100"
        : isHeld
          ? "border-violet-400 bg-violet-500/20 text-neutral-100"
          : state === "done"
            ? DONE
            : state === "open"
              ? `${isKnown ? KNOWN : OPEN} ${topic.id === current ? "shadow-glow ring-2 ring-accent-400 ring-offset-2 ring-offset-neutral-950" : ""}`
              : LOCKED;
      const needs = topic.needs.map((n) => title[n]).join(", ");
      const node: Node = {
        id: topic.id,
        title: isKnown ? `✓ ${topic.title}` : topic.title,
        href: `/track/${track.id}/${module.slug}/${topic.slug}`,
        look,
        note: needs ? `${word}. Needs ${needs}` : word,
        children: [],
      };
      byId[topic.id] = node;
      // It grows from what it needs in its own module. Needs elsewhere are only named.
      const parent = topic.needs.find((n) => module.topics.some((t) => t.id === n));
      (parent ? byId[parent] : branch).children.push(node);
    }
    return branch;
  });

  for (const lesson of lessons) {
    const node: Node = {
      id: lesson.id,
      title: lesson.title,
      href: `/workshop/${lesson.slug}`,
      look: `border-dashed ${passed.includes(lesson.id) ? DONE : OPEN}`,
      note: "Your lesson",
      children: [],
    };
    if (byId[lesson.under]) byId[lesson.under].children.push(node);
    else branches.push(node);
  }

  // A track of one module needs no module node: its topics grow from the middle.
  if (track.modules.length === 1) branches.splice(0, 1, ...branches[0].children);

  // Branches read down the right side, then down the left, with the two about level.
  const total = branches.reduce((sum, b) => sum + rows(b), 0);
  const sides: [Node[], Node[]] = [[], []];
  let used = 0;
  for (const branch of branches) {
    sides[used + rows(branch) / 2 <= total / 2 ? 0 : 1].push(branch);
    used += rows(branch);
  }
  const [right, left] = sides;
  const tall = (side: Node[]) => side.reduce((sum, b) => sum + rows(b), 0);
  const deep = (side: Node[]) => Math.max(0, ...side.map(levels));
  const height = Math.max(tall(right), tall(left), 1) * ROW;
  const middle = deep(left) * (W + GAP);
  const width = middle + W + deep(right) * (W + GAP);
  const centre = { x: middle, y: (height - H) / 2 };

  const placed: { node: Node; x: number; y: number }[] = [];
  const lines: { id: string; d: string; done: boolean }[] = [];
  function place(node: Node, way: 1 | -1, level: number, top: number, from: { x: number; y: number }) {
    const x = middle + way * level * (W + GAP);
    const y = top + (rows(node) * ROW - H) / 2;
    const x1 = from.x + (way > 0 ? W : 0);
    const x2 = x + (way > 0 ? 0 : W);
    const bend = (x1 + x2) / 2;
    lines.push({ id: node.id, d: `M ${x1} ${from.y + H / 2} C ${bend} ${from.y + H / 2}, ${bend} ${y + H / 2}, ${x2} ${y + H / 2}`, done: node.look.includes(DONE) });
    placed.push({ node, x, y });
    let next = top;
    for (const child of node.children) {
      place(child, way, level + 1, next, { x, y });
      next += rows(child) * ROW;
    }
  }
  for (const [side, way] of [[right, 1], [left, -1]] as const) {
    let top = (height - tall(side) * ROW) / 2;
    for (const branch of side) {
      place(branch, way, 1, top, centre);
      top += rows(branch) * ROW;
    }
  }

  /** The same tree as an indented list, for screens too narrow for the map. */
  const list = (nodes: Node[]) => (
    <ul className="space-y-2">
      {nodes.map((node) => (
        <li key={node.id}>
          <Link href={node.href} className={`block rounded-lg border px-3 py-2 text-sm ${node.look}`}>
            {node.title}
            <span className="sr-only">. {node.note}</span>
          </Link>
          {node.children.length > 0 && <div className="ml-3 mt-2 border-l border-neutral-800 pl-3">{list(node.children)}</div>}
        </li>
      ))}
    </ul>
  );

  return (
    <>
    <div className="mx-auto max-w-2xl md:hidden">{list(branches)}</div>
    {/* Wider than the page column: a mind map needs room on both sides. */}
    <div ref={scroller} className="relative left-1/2 hidden w-[calc(100vw-2rem)] -translate-x-1/2 overflow-x-auto py-2 md:block">
      <div className="relative mx-auto" style={{ width, height }}>
        <svg className="absolute inset-0" width={width} height={height} aria-hidden="true">
          {lines.map((line) => (
            <path key={line.id} d={line.d} fill="none" strokeWidth={1.5} className={line.done ? "stroke-emerald-500/70" : "stroke-neutral-700"} />
          ))}
        </svg>
        <div
          className="absolute flex items-center justify-center rounded-full border-2 border-accent-400 bg-neutral-900 px-2 text-center text-sm font-bold leading-4 text-neutral-100"
          style={{ left: centre.x, top: centre.y, width: W, height: H }}
        >
          {track.title}
        </div>
        <ul>
          {placed.map(({ node, x, y }) => (
            <li key={node.id} className="absolute" style={{ left: x, top: y, width: W, height: H }}>
              <Link href={node.href} title={`${node.title} · ${node.note}`} className={`flex h-full items-center justify-center rounded-lg border px-1.5 text-center transition-colors hover:border-neutral-300 ${node.look}`}>
                <span className="line-clamp-4 text-xs leading-[15px]">{node.title}</span>
                <span className="sr-only">. {node.note}</span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
    {known.some((id) => states[id] !== "done") && (
      <p className="mt-2 text-center text-sm text-neutral-500">✓ Quick check passed. Take the topic&apos;s test to check it off.</p>
    )}
    {Object.values(states).includes("later") && (
      <p className="mt-2 text-center text-sm text-neutral-500">Open any topic. A dimmed one can be tested after the topic before it.</p>
    )}
    </>
  );
}
