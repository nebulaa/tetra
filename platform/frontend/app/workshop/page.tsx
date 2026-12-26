import WorkshopBench from "../components/WorkshopBench";
import { getAiStatus, getLessons, getPlayer } from "../lib/api";

export const dynamic = "force-dynamic";
export const metadata = { title: "Workshop" };

export default async function WorkshopPage() {
  const [{ lessons }, ai, player] = await Promise.all([getLessons(), getAiStatus(), getPlayer()]);
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <h1 className="page-title">Workshop</h1>
      <WorkshopBench initial={lessons} available={ai.available} cleared={Object.keys(player.cleared)} />
    </div>
  );
}
