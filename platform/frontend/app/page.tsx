import Link from "next/link";
import { redirect } from "next/navigation";
import { getAiStatus, getCurriculum, getPlayer, getSpar, trackProgress } from "./lib/api";
import type { AiStatus, Player, Spar, TrackNode } from "./lib/types";
import IdeaDots from "./components/IdeaDots";
import TestButton from "./components/TestButton";

export const dynamic = "force-dynamic";

const TITLE = "mt-1 text-2xl font-semibold tracking-tight text-neutral-100 lg:text-3xl";
const ACTIONS = "mt-6 flex flex-wrap items-center gap-3";

/** The next topic, with one dot for each idea in it. */
function NextTopic({ player, spar, ai }: { player: Player; spar: Spar; ai: AiStatus }) {
  const { next } = player;
  const practise = `${next.href}/spar`;
  return (
    <>
      <h2 className={TITLE}>{next.title}</h2>
      <div className="mt-4"><IdeaDots ideas={spar.ideas} /></div>
      <div className={ACTIONS}>
        {spar.ready && <TestButton tier="topic" targetId={spar.topic_id} label="Take the test" />}
        {ai.available ? (
          <Link href={practise} className={spar.ready ? "btn-quiet" : "btn-primary"}>Practise</Link>
        ) : (
          <Link href={next.href} className={spar.ready ? "btn-quiet" : "btn-primary"}>Learn</Link>
        )}
        <Link href={`${next.href}/drill`} className="btn-quiet">Drill</Link>
        <Link href={ai.available ? next.href : "/settings#ai"} className="btn-quiet">{ai.available ? "Read" : "Connect a model"}</Link>
      </div>
    </>
  );
}

/** Everything without practice: a review, a test that is ready, a topic to read and test, or nothing left. */
function NextOther({ player }: { player: Player }) {
  const { next, patrol } = player;
  const title = {
    review: `Review ${patrol.length} ${patrol.length === 1 ? "topic" : "topics"}`,
    done: "All done",
  }[next.kind as string] ?? next.title;
  return (
    <>
      <h2 className={TITLE}>{title}</h2>
      {next.kind !== "done" && (
        <div className={ACTIONS}>
          {next.kind === "review" ? (
            <TestButton tier="review" targetId="patrol" label="Start" />
          ) : next.kind === "capstone" ? (
            <TestButton tier="capstone" targetId="capstone" label="Start" />
          ) : (
            <Link href={next.href} className="btn-primary">{{ topic: "Start", track_boss: "Final test" }[next.kind as string] ?? "Module test"}</Link>
          )}
        </div>
      )}
    </>
  );
}

function TrackRow({ track, player }: { track: TrackNode; player: Player }) {
  const { path, done, topics, rusty } = trackProgress(track, player);
  const known = path.known.filter((id) => path.topics[id] !== "done").length;
  return (
    <li>
      <Link href={`/track/${track.id}`} className="-mx-3 block rounded-lg px-3 py-1.5 transition-colors hover:bg-white/5 lg:py-3">
        <span className="flex items-baseline justify-between gap-4">
          <span className="font-medium text-neutral-200">{track.title}</span>
          <span className="shrink-0 text-sm tabular-nums text-neutral-500">
            {rusty.length > 0 && <span className="mr-3 text-amber-400">{rusty.length} due</span>}
            {known > 0 && <span className="mr-3 text-emerald-400">✓ {known} quick {known === 1 ? "check" : "checks"}</span>}
            {done}/{topics}
          </span>
        </span>
        <span className="mt-2 flex gap-1" aria-hidden="true">
          {track.modules.map((module) => (
            <span key={module.id} title={module.title} className="h-1.5 flex-1 overflow-hidden rounded-full bg-neutral-800">
              <span className="block h-full bg-emerald-400" style={{ width: `${(module.topics.filter((t) => path.topics[t.id] === "done").length / module.topics.length) * 100}%` }} />
            </span>
          ))}
        </span>
      </Link>
    </li>
  );
}

/** One screen: what Tetra is, what to learn now, and where everything stands. */
export default async function Home() {
  const [tracks, player, ai] = await Promise.all([getCurriculum(), getPlayer(), getAiStatus()]);
  if (!player.setup_done) redirect("/setup");
  // A topic without ideas cannot be practised, and has no practice to fetch.
  const spar = player.next.kind === "topic" && player.next.id ? await getSpar(player.next.id).catch(() => null) : null;
  const { state, left, tracks: needed } = player.capstone;

  return (
    <div className="-mb-24 -mt-8 grid min-h-[calc(100dvh-57px)] content-center gap-4 py-2 lg:grid-cols-[minmax(0,1fr)_24rem] lg:items-center lg:gap-16">
      <section aria-label="Next">
        <h1 className="flex items-center gap-3 text-3xl font-semibold tracking-tight text-neutral-100 lg:text-5xl">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/icon.svg" alt="" className="h-10 w-10 lg:h-16 lg:w-16" />
          Tetra
        </h1>
        <p className="mt-2 text-lg text-neutral-200 lg:text-2xl">Agentic cybersecurity learning.</p>
        <p className="mt-2 max-w-md text-neutral-500">A place to practise and learn security. Start anywhere: check what you know, practise with an AI tutor, then test.</p>
        {/* The one raised surface on the screen: what to learn now. */}
        <div className="relative mt-6 max-w-xl overflow-hidden rounded-2xl border border-neutral-800 bg-neutral-900 p-5 lg:mt-10 lg:p-7">
          <span aria-hidden="true" className="stripe absolute inset-x-0 top-0 h-1" />
          <p className="text-sm text-neutral-500">Next</p>
          {spar ? <NextTopic player={player} spar={spar} ai={ai} /> : <NextOther player={player} />}
        </div>
      </section>
      <nav aria-label="Tracks" className="border-neutral-800 pt-1 lg:border-l lg:pl-10 lg:pt-0">
        <ul>
          {tracks.filter((t) => t.status === "live").map((track) => <TrackRow key={track.id} track={track} player={player} />)}
        </ul>
        <div className="mt-2 flex min-h-8 items-center justify-between gap-4 border-t border-neutral-800 pt-3 text-sm text-neutral-500">
          <span>Capstone</span>
          {state === "later" || player.next.kind === "capstone" ? <span className="tabular-nums">{needed - left.length}/{needed} final tests</span> : <TestButton tier="capstone" targetId="capstone" label={state === "done" ? "Take it again" : "Start"} quiet />}
        </div>
      </nav>
    </div>
  );
}
