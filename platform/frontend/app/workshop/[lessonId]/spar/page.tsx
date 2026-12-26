import SparView from "../../../components/SparView";

export const dynamic = "force-dynamic";

export default async function Page({ params }: { params: Promise<{ lessonId: string }> }) {
  return <SparView id={`workshop.${(await params).lessonId}`} />;
}
