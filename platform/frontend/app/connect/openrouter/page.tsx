import OpenRouterReturn from "../../components/OpenRouterReturn";
import { getPlayer } from "../../lib/api";

export const dynamic = "force-dynamic";

// OpenRouter sends the Learner back here with a one-time code.
export default async function OpenRouterPage({ searchParams }: { searchParams: Promise<{ code?: string }> }) {
  const [{ code }, player] = await Promise.all([searchParams, getPlayer()]);
  return <OpenRouterReturn code={code ?? ""} next={player.setup_done ? "/settings#ai" : "/setup?step=start"} retry={player.setup_done ? "/settings#ai" : "/setup?step=model"} />;
}
