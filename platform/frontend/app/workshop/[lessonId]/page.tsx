import TopicView from "../../components/TopicView";

export const dynamic = "force-dynamic";

export default async function Page({ params }: { params: Promise<{ lessonId: string }> }) {
  return <TopicView id={`workshop.${(await params).lessonId}`} />;
}
