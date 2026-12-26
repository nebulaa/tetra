import type { SparIdea } from "../lib/types";

const LOOK = {
  unseen: { mark: "", word: "Not reached yet", ring: "border-neutral-700", text: "text-neutral-500" },
  shaky: { mark: "~", word: "Shaky", ring: "border-amber-500/70 text-amber-300", text: "text-neutral-300" },
  clear: { mark: "✓", word: "Clear", ring: "border-emerald-500 bg-emerald-500/15 text-emerald-300", text: "text-neutral-100" },
};

/** The ideas of a topic, in teaching order, with how clear each one is. */
export default function IdeaList({ ideas }: { ideas: SparIdea[] }) {
  return (
    <ol className="space-y-3">
      {ideas.map((idea) => {
        const look = LOOK[idea.clarity];
        return (
          <li key={idea.id} className="flex gap-3 text-sm">
            <span aria-hidden="true" className={`grid h-5 w-5 shrink-0 place-items-center rounded-full border text-xs font-semibold transition-colors duration-500 ${look.ring}`}>{look.mark}</span>
            <span className={look.text}>
              {idea.title}
              <span className={idea.clarity === "unseen" ? "sr-only" : "block text-xs text-neutral-500"}>{look.word}</span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}
