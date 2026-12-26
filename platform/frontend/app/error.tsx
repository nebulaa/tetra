"use client";

export default function Error({ reset }: { reset: () => void }) {
  return (
    <div role="alert" className="mx-auto max-w-3xl space-y-4">
      <h1 className="page-title">This page did not load</h1>
      <p className="text-neutral-400">Tetra may still be starting. Your progress is safe.</p>
      <button onClick={reset} className="btn-primary">Try again</button>
    </div>
  );
}
