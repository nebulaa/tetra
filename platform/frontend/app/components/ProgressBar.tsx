interface Props {
  pct: number;
  className?: string;
}

export default function ProgressBar({ pct, className = "" }: Props) {
  return (
    <div className={`h-1.5 w-full rounded-full bg-neutral-800 overflow-hidden ${className}`}>
      <div
        className="h-full rounded-full bg-emerald-500 transition-all duration-300"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}
