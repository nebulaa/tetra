"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  ["/ask", "Ask"],
  ["/workshop", "Workshop"],
  ["/settings", "Settings"],
];

/** The header's links. Left out during setup, which has one way forward. */
export default function NavLinks() {
  const path = usePathname();
  if (path === "/setup") return null;
  const tabs = LINKS.map(([href, label]) => {
    const here = path.startsWith(href);
    return (
      <Link key={href} href={href} aria-current={here ? "page" : undefined}
        className={`relative rounded-md px-1.5 py-1.5 text-sm transition-colors hover:bg-white/5 hover:text-neutral-100 sm:px-3 ${here ? "text-neutral-100" : "text-neutral-400"}`}>
        {label}
        {here && <span aria-hidden="true" className="stripe absolute inset-x-1.5 -bottom-[11px] h-[3px] rounded-full sm:inset-x-3" />}
      </Link>
    );
  });
  return <>{tabs}</>;
}
