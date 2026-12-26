import Link from "next/link";
import { notFound } from "next/navigation";
import { getCurriculum, getLessons, getPlayer, trackProgress } from "../../lib/api";
import Stars from "../../components/Stars";
import TestButton from "../../components/TestButton";
import TrackGraph from "../../components/TrackGraph";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ trackId: string }> }) {
  const { trackId } = await params;
  const track = (await getCurriculum().catch(() => [])).find((t) => t.id === trackId);
  return track ? { title: track.title } : {};
}

/** The track as a mind map of topics, with the module tests and the final test under it. */
export default async function TrackPage({ params }: { params: Promise<{ trackId: string }> }) {
  const { trackId } = await params;
  const [tracks, player, { lessons }] = await Promise.all([getCurriculum(), getPlayer(), getLessons()]);
  const track = tracks.find((t) => t.id === trackId);
  if (!track || track.status !== "live") notFound();

  const { path, done, topics, rank, next_rank, held, rusty } = trackProgress(track, player);
  const finalDone = path.final === "done";
  const passed = (id: string) => path.topics[id] === "done";

  return (
    <div>
      <header className="mx-auto mb-6 flex max-w-2xl items-baseline justify-between gap-4">
        <h1 className="page-title">{track.title}</h1>
        <span className="shrink-0 text-sm tabular-nums text-neutral-500" title={next_rank ? `Next rank: ${next_rank.name}. Topics still to hold: ${next_rank.needs}.` : undefined}>
          {rank && <span className="mr-3 text-sky-300">{rank}</span>}
          {done}/{topics}
        </span>
      </header>

      <TrackGraph track={track} states={path.topics} held={held} due={rusty} known={path.known} current={path.current}
        lessons={lessons.filter((l) => l.status === "ready" && l.track === track.id)}
        passed={Object.keys(player.cleared).map((key) => key.slice(key.indexOf(":") + 1))}
      />
      <p className="mt-3 text-center text-sm">
        <Link href="/workshop" className="link">Plan a new lesson</Link>
      </p>

      <div className="mx-auto max-w-2xl">
      <h2 className="mb-1 mt-10 text-lg font-semibold text-neutral-100">Module tests</h2>
      <ul>
        {track.modules.map((module) => {
          const count = module.topics.filter((t) => passed(t.id)).length;
          const state = path.bosses[module.id];
          const result = player.cleared[`module:${module.id}`];
          const skipping = count < module.topics.length;
          return (
            <li key={module.id} id={`test-${module.id}`} className="flex items-center justify-between gap-4 border-b border-neutral-800 py-2">
              <span className="flex items-center gap-3 text-neutral-300">
                {module.title}
                <span className="text-sm tabular-nums text-neutral-500">{count}/{module.topics.length}</span>
                {result && <Stars count={result.stars} />}
              </span>
              {state === "later" ? (
                <span className="py-2 text-sm text-neutral-500">Later</span>
              ) : (
                <span title={state === "open" && skipping ? "Know this already? A pass checks off every topic here." : undefined}>
                  <TestButton tier="module" targetId={module.id} label={result ? "Again" : "Start"} quiet={state !== "open" || skipping} />
                </span>
              )}
            </li>
          );
        })}
      </ul>

      <div className="flex items-center justify-between gap-4 py-4">
        <span className="flex items-center gap-3 font-medium text-neutral-200">
          Final test
          {finalDone && <Stars count={player.cleared[`track:${track.id}`].stars} />}
        </span>
        {path.final === "later" ? (
          <span className="py-2 text-sm text-neutral-500">After the module tests</span>
        ) : (
          <TestButton tier="track" targetId={track.id} label={finalDone ? "Again" : "Start"} quiet={path.final !== "open"} />
        )}
      </div>
      {track.id === "ai" && (
        <div className="flex items-center justify-between gap-4 border-t border-neutral-800 py-4">
          <span className="font-medium text-neutral-200">Break an assistant</span>
          <Link href="/range" className="btn-quiet">Open</Link>
        </div>
      )}
      </div>
    </div>
  );
}
