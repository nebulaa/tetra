import type { SparIdea } from "../lib/types";

const CLARITY: Record<SparIdea["clarity"], string> = {
  clear: "bg-emerald-400",
  shaky: "bg-amber-400",
  unseen: "bg-neutral-700",
};

/** One dot for each idea of a topic: grey, amber or green. */
export default function IdeaDots({ ideas }: { ideas: SparIdea[] }) {
  const clear = ideas.filter((idea) => idea.clarity === "clear").length;
  return (
    <span className="inline-flex flex-wrap items-center gap-2">
      {ideas.map((idea) => <span key={idea.id} aria-hidden="true" title={idea.title} className={`h-2.5 w-2.5 rounded-full transition-colors duration-500 ${CLARITY[idea.clarity]}`} />)}
      <span className="ml-1 text-sm text-neutral-500">{clear} of {ideas.length} ideas clear</span>
    </span>
  );
}
