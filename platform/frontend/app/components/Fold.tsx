"use client";
import { useEffect, useRef, type ReactNode } from "react";

interface Props {
  title: ReactNode;
  /** What the learner sees at the end of the row while it is closed. */
  meta?: ReactNode;
  /** A link to #id opens the row. */
  id?: string;
  open?: boolean;
  /** Rows that share a group close each other. */
  group?: string;
  /** Shown under the title, open or closed. */
  below?: ReactNode;
  children: ReactNode;
}

/** One row that opens. Pages show titles first and everything else on request. */
export default function Fold({ title, meta, id, open = false, group, below, children }: Props) {
  const row = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    if (!id) return;
    const follow = () => {
      if (window.location.hash !== `#${id}` || !row.current) return;
      row.current.open = true;
      row.current.scrollIntoView({ block: "start" });
    };
    follow();
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, [id]);

  return (
    <details ref={row} id={id} open={open} name={group} className="group/fold scroll-mt-20 border-b border-neutral-800">
      <summary className="-mx-3 cursor-pointer list-none rounded-lg px-3 py-4 transition-colors hover:bg-white/5 [&::-webkit-details-marker]:hidden">
        <span className="flex items-center justify-between gap-4">
          <span className="min-w-0 font-medium text-neutral-200">{title}</span>
          <span className="flex min-w-0 shrink-0 items-center gap-3 text-sm tabular-nums text-neutral-500">
            {meta}
            <span aria-hidden="true" className="transition-transform group-open/fold:rotate-90">›</span>
          </span>
        </span>
        {below}
      </summary>
      <div className="pb-6 pt-2">{children}</div>
    </details>
  );
}
