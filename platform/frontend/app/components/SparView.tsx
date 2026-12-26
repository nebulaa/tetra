import { notFound } from "next/navigation";
import SparRoom from "./SparRoom";
import { ApiError, getAiStatus, getPlayer, getSpar, getTopic } from "../lib/api";

/** A Spar page, for curriculum topics and Workshop lessons. */
export default async function SparView({ id }: { id: string }) {
  const [topic, spar] = await Promise.all([getTopic(id), getSpar(id)]).catch((err) => {
    // 409: the topic exists but has no Spar yet.
    if (err instanceof ApiError && (err.status === 404 || err.status === 409)) notFound();
    throw err;
  });
  const [player, ai] = await Promise.all([getPlayer(), getAiStatus()]);

  return (
    <div className="mx-auto max-w-3xl">
      <SparRoom initial={spar} tutor={player.names.tutor} title={topic.title} topicPage={topic.href} track={topic.written_by ? { title: "Workshop", href: "/workshop" } : { title: topic.track.title, href: `/track/${topic.track.id}` }} available={ai.available} />
    </div>
  );
}
