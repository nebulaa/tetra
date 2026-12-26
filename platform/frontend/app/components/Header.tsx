import Link from "next/link";
import { getPlayer } from "../lib/api";
import Hud from "./Hud";
import NavLinks from "./NavLinks";
import ThemeToggle from "./ThemeToggle";

export default async function Header() {
  // The header must render even when the API is still starting.
  const player = await getPlayer().catch(() => null);
  return (
    <header className="sticky top-0 z-50 border-b border-neutral-800 bg-neutral-950/90 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-1 px-3 sm:gap-4 sm:px-5">
        <div className="flex items-center gap-1">
          <Link href="/" aria-label="Tetra, home" className="mr-1 flex items-center gap-2 text-lg font-semibold tracking-tight text-neutral-100 sm:mr-3">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/icon.svg" alt="" width={32} height={32} />
            Tetra
          </Link>
          <NavLinks />
        </div>
        <div className="flex items-center gap-2">
          {player && <Hud player={player} />}
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
