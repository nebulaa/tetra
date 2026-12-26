import { getTopic } from "../../../../lib/api";
import TopicView from "../../../../components/TopicView";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ trackId: string; moduleId: string; topicId: string }> }) {
  const { trackId, moduleId, topicId } = await params;
  const topic = await getTopic(`${trackId}.${moduleId}.${topicId}`).catch(() => null);
  return topic ? { title: topic.title } : {};
}

export default async function TopicPage({ params }: { params: Promise<{ trackId: string; moduleId: string; topicId: string }> }) {
  const { trackId, moduleId, topicId } = await params;
  return <TopicView id={`${trackId}.${moduleId}.${topicId}`} />;
}
