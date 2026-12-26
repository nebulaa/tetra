import type { Metadata } from "next";
import AskRoom from "../components/AskRoom";
import { getAiStatus, getPlayer } from "../lib/api";

export const metadata: Metadata = { title: "Ask" };

export default async function AskPage() {
  const [ai, player] = await Promise.all([getAiStatus(), getPlayer()]);
  return <AskRoom name={player.names.tutor} available={ai.available} />;
}
