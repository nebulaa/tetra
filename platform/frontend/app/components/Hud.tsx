import type { Player } from "../lib/types";

export default function Hud({ player }: { player: Player }) {
  const { weeks, days_this_week, days_needed } = player.streak;
  return (
    <span
      className="hidden whitespace-nowrap sm:inline text-xs tabular-nums text-neutral-500"
      title={`${player.xp} XP, ${player.level_ceiling - player.xp} more to level ${player.level + 1}. Streak: ${weeks} ${weeks === 1 ? "week" : "weeks"}. This week: ${days_this_week} of ${days_needed} days.`}
    >
      Level {player.level}
    </span>
  );
}
