import type { AiSettings, AiStatus, BackupSettings, Drill, Fight, Lesson, Player, Quiz, RangeInfo, Spar, TopicPage, TrackNode } from "./types";

const API_BASE = process.env.API_BASE_URL ?? "http://api:8000";

// Server-side only: Server Components call the API directly. Client components go through /api.
export async function serverFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) throw new ApiError(res.status, path);
  return res.json() as Promise<T>;
}

export class ApiError extends Error {
  constructor(public status: number, path: string) {
    super(`API ${status}: ${path}`);
  }
}

export const getCurriculum = () => serverFetch<TrackNode[]>("/api/curriculum");
export const getRange = () => serverFetch<RangeInfo>("/api/range");
export const getPlayer = () => serverFetch<Player>("/api/player");
export const getAiStatus = () => serverFetch<AiStatus>("/api/ai/status");
export const getAiSettings = () => serverFetch<AiSettings>("/api/ai/settings");
export const getBackupSettings = () => serverFetch<BackupSettings>("/api/backup/settings");
export const getTopic = (id: string) => serverFetch<TopicPage>(`/api/topic/${encodeURIComponent(id)}`);
export const getQuiz = (id: string) => serverFetch<Quiz>(`/api/quiz/${encodeURIComponent(id)}`);
export const getLessons = () => serverFetch<{ lessons: Lesson[] }>("/api/workshop");
export const getSpar = (id: string) => serverFetch<Spar>(`/api/spar/${encodeURIComponent(id)}`);
export const getDrill = (id: string) => serverFetch<Drill>(`/api/drill/${encodeURIComponent(id)}`);
export const getFight = (id: string) => serverFetch<Fight>(`/api/boss/${encodeURIComponent(id)}`);

export function trackProgress(track: TrackNode, player: Player) {
  const path = player.path[track.id];
  const topics = track.modules.flatMap((m) => m.topics);
  const at = topics.findIndex((t) => t.id === path.current);
  return {
    path,
    ...player.retention[track.id],
    topics: topics.length,
    done: topics.filter((t) => path.topics[t.id] === "done").length,
    bosses: track.modules.filter((m) => path.bosses[m.id] === "done").length,
    current: at < 0 ? null : topics[at],
    next: at < 0 ? null : (topics.slice(at + 1).find((t) => path.topics[t.id] !== "done") ?? null),
  };
}
