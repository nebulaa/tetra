import { notFound } from "next/navigation";
import DrillRoom from "../../../../../components/DrillRoom";
import { ApiError, getAiStatus, getDrill, getPlayer, getTopic } from "../../../../../lib/api";

export const dynamic = "force-dynamic";

interface Props { params: Promise<{ trackId: string; moduleId: string; topicId: string }> }

async function topicId({ params }: Props) {
  const { trackId, moduleId, topicId } = await params;
  return `${trackId}.${moduleId}.${topicId}`;
}

export async function generateMetadata(props: Props) {
  const topic = await getTopic(await topicId(props)).catch(() => null);
  return topic ? { title: `Drill: ${topic.title}` } : {};
}

export default async function DrillPage(props: Props) {
  const id = await topicId(props);
  const drill = await getDrill(id).catch((err) => {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  });
  const [topic, player, ai] = await Promise.all([getTopic(id), getPlayer(), getAiStatus()]);
  return (
    <div className="mx-auto max-w-2xl">
      <DrillRoom initial={drill} practise={ai.available && topic.ideas.length > 0 ? `${drill.href}/spar` : null} canTest={player.path[topic.track.id]?.topics[id] !== "later"} />
    </div>
  );
}
