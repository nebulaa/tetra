import type { Growth } from "../lib/types";

function Answer({ label, question, answer, tone }: { label: string; question: string; answer: string; tone: string }) {
  return (
    <div className={`rounded-lg border p-4 ${tone}`}>
      <h3 className="text-sm font-medium text-neutral-200">{label}</h3>
      <p className="mt-2 text-sm leading-6 text-neutral-500">{question}</p>
      <p className="mt-2 whitespace-pre-line text-[15px] leading-7 text-neutral-200">{answer}</p>
    </div>
  );
}

/** What changed between the learner's first answer on a topic and passing its test. */
export default function GrowthPanel({ growth }: { growth: Growth }) {
  return (
    <>
      {growth.first && growth.best && (
        <div className="grid gap-4 md:grid-cols-2">
          <Answer label="First" {...growth.first} tone="border-neutral-800" />
          <Answer label={`Best, ${growth.best.score}/100`} question={growth.best.question} answer={growth.best.answer} tone="border-emerald-700/60" />
        </div>
      )}
      {growth.turned_around.length > 0 && (
        <ul className="mt-4 space-y-3" aria-label="Ideas you had wrong first and right later">
          {growth.turned_around.map((idea) => (
            <li key={idea.title}>
              <details className="text-sm">
                <summary className="cursor-pointer text-neutral-200">Turned around: {idea.title}</summary>
                <p className="mt-3 whitespace-pre-line leading-6 text-neutral-500">{idea.first}</p>
                <p className="mt-3 whitespace-pre-line leading-6 text-neutral-200">{idea.best}</p>
              </details>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
