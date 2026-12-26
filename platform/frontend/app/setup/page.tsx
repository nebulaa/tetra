import { getAiSettings, getAiStatus, getCurriculum, getPlayer } from "../lib/api";
import SetupWizard from "../components/SetupWizard";

export const dynamic = "force-dynamic";
export const metadata = { title: "Welcome" };

export default async function SetupPage({ searchParams }: { searchParams: Promise<{ step?: string }> }) {
  const { step } = await searchParams;
  const [ai, status, player, tracks] = await Promise.all([getAiSettings(), getAiStatus(), getPlayer(), getCurriculum()]);
  const track = tracks.find((t) => t.status === "live")!;
  const [module] = track.modules;
  return (
    <SetupWizard
      ai={ai}
      connected={status.available}
      initialStep={step === "start" || step === "model" ? step : "names"}
      names={player.names}
      first={{ href: `/track/${track.id}/${module.slug}/${module.topics[0].slug}` }}
    />
  );
}
