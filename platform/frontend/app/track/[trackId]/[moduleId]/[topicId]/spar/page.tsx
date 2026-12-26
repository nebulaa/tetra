import { getTopic } from "../../../../../lib/api";
import SparView from "../../../../../components/SparView";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ trackId: string; moduleId: string; topicId: string }> }) {
  const { trackId, moduleId, topicId } = await params;
  const topic = await getTopic(`${trackId}.${moduleId}.${topicId}`).catch(() => null);
  return topic ? { title: `Practise: ${topic.title}` } : {};
}

export default async function SparPage({ params }: { params: Promise<{ trackId: string; moduleId: string; topicId: string }> }) {
  const { trackId, moduleId, topicId } = await params;
  return <SparView id={`${trackId}.${moduleId}.${topicId}`} />;
}
