import { notFound } from "next/navigation";
import { ApiError, getFight } from "../../lib/api";
import TestRoom from "../../components/TestRoom";

export const dynamic = "force-dynamic";
export const metadata = { title: "Test" };

export default async function TestPage({ params }: { params: Promise<{ fightId: string }> }) {
  const { fightId } = await params;
  const fight = await getFight(fightId).catch((err) => {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  });
  return <TestRoom key={fight.id} initial={fight} />;
}
