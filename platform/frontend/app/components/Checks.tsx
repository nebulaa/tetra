/** Sample questions. The answer stays hidden until the learner opens it. */
export default function Checks({ checks }: { checks: { q: string; a: string }[] }) {
  return (
    <ol className="space-y-1">
      {checks.map((check, index) => (
        <li key={index}>
          <details className="group/check py-2">
            <summary className="flex cursor-pointer list-none items-baseline justify-between gap-4 leading-7 text-neutral-200 [&::-webkit-details-marker]:hidden">
              {check.q}
              <span aria-hidden="true" className="text-neutral-500 transition-transform group-open/check:rotate-90">›</span>
            </summary>
            <p className="mt-2 max-w-[72ch] border-l-2 border-emerald-500/50 pl-3 text-sm leading-6 text-neutral-300">{check.a}</p>
          </details>
        </li>
      ))}
    </ol>
  );
}
