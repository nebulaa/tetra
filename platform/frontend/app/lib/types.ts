export type Level = "beginner" | "intermediate" | "advanced" | "architect";
export type Difficulty = "easy" | "normal" | "hard";
export type Tier = "topic" | "module" | "track" | "review" | "capstone";

export interface TopicNode {
  id: string;
  slug: string;
  title: string;
  level: Level;
  summary: string;
  draft: boolean;
  /** Topics that must be checked off before this one opens. */
  needs: string[];
}

/** The Range: a pretend assistant to attack and then limit. */
export type RangeLimits = Record<"lookup" | "message" | "refund", string>;
export interface RangeInfo {
  you: { clinic_id: string; name: string; email: string };
  target: { clinic_id: string; name: string };
  limits: Record<keyof RangeLimits, { id: string; label: string }[]>;
  open: RangeLimits;
}
export interface RangeAttack {
  steps: { say: string; tool: string; args: Record<string, string | number>; result: string; done: boolean }[];
  harm: string[];
}
export interface RangeCheck {
  attacks: { what: string; verdict: "possible" | "person" | "stopped"; why: string }[];
  jobs: { what: string; works: boolean; person: boolean }[];
  safe: boolean;
  useful: boolean;
}

export interface ModuleNode {
  id: string;
  slug: string;
  title: string;
  level: Level;
  summary: string;
  topics: TopicNode[];
}

export interface TrackNode {
  id: string;
  title: string;
  tagline: string;
  description: string;
  status: "live" | "coming_soon";
  outline: string[];
  modules: ModuleNode[];
}

export interface Resource {
  title: string;
  url: string;
  type: "doc" | "video" | "lab" | "paper" | "tool";
  source: string;
}

export interface Quiz {
  questions: { q: string; options: string[] }[];
  taken: boolean;
  passed: boolean;
}

export interface TopicPage extends TopicNode {
  explanation: string;
  /** Titles only, in teaching order. Empty when the topic has no Spar yet. */
  ideas: { id: string; title: string }[];
  resources: Resource[];
  checks: { q: string; a: string }[];
  module: { id: string; slug: string; title: string };
  track: { id: string; title: string };
  href: string;
  /** Set for a Workshop lesson, which a model wrote and nobody reviewed. */
  written_by: { model: string; at: string; request: string } | null;
  prev: string | null;
  next: string | null;
}

export interface Cleared { stars: number; score: number }

export interface NextStep {
  kind: "review" | "topic" | "module_boss" | "track_boss" | "capstone" | "done";
  title: string;
  href: string;
  /** For a topic. */
  id?: string;
  module?: string;
  track?: string;
}

export interface Names { character: string; tutor: string }

/** done: checked off. open: can be tested now. later: can be read and practised. */
export type PathState = "done" | "open" | "later";

export interface TrackPath {
  /** Topics whose quick check was passed. */
  known: string[];
  /** The one topic to check off next. */
  current: string | null;
  final: PathState;
  topics: Record<string, PathState>;
  bosses: Record<string, PathState>;
}

/** What the learner still knows weeks later. */
export interface Retention {
  held: string[];
  rusty: string[];
  rank: string | null;
  next_rank: { name: string; needs: number } | null;
}

export interface Player {
  retention: Record<string, Retention>;
  path: Record<string, TrackPath>;
  /** `left` names the tracks whose final test is not passed yet. */
  capstone: { state: PathState; left: string[]; tracks: number };
  names: Names;
  setup_done: boolean;
  xp: number;
  level: number;
  level_floor: number;
  level_ceiling: number;
  level_pct: number;
  streak: { weeks: number; days_this_week: number; days_needed: number };
  difficulty: Difficulty;
  interview: boolean;
  cleared: Record<string, Cleared>;
  /** Titles of the topics in today's review. Empty once it is done. */
  patrol: string[];
  reviews_due: number;
  next: NextStep;
}

export interface AiStatus { available: boolean; provider: string; model: string; detail: string }

export interface AiPreset {
  id: string;
  label: string;
  base_url: string;
  model: string;
  needs_key: boolean;
  recommended: boolean;
  price: string;
  key_url: string;
  openrouter_model: string;
}

export interface AiSettings {
  provider: string;
  model: string;
  base_url: string;
  has_key: boolean;
  expires_at: string;
  /** The model that steps in when this one hangs or fails. */
  fallback: { provider: string; model: string; base_url: string; has_key: boolean } | null;
  presets: AiPreset[];
}

export interface BackupSettings {
  local: boolean;
  keep: number;
  folder: string;
  s3: {
    enabled: boolean;
    endpoint_url: string;
    region: string;
    bucket: string;
    prefix: string;
    access_key: string;
    has_secret: boolean;
  };
  status: { local_at?: string; s3_at?: string; errors?: string[] };
}

export interface Lesson {
  id: string;
  slug: string;
  title: string;
  request: string;
  status: "writing" | "ready" | "failed";
  detail: string;
  model: string;
  created_at: string;
  level: Level | "";
  summary: string;
  /** Where it hangs in a track's graph. Both "" when it fits no track. */
  track: string;
  under: string;
}

/** One small exercise. `topic_id` can be an earlier topic, and `n` is its place in that topic's file. */
export type DrillCard = { topic_id: string; n: number; q: string } & (
  | { kind: "choice"; options: string[]; seconds: number }
  | { kind: "order"; steps: string[] }
  | { kind: "terminal" }
  | { kind: "explain"; passage: string }
);

export interface Drill { topic_id: string; title: string; href: string; cards: DrillCard[] }

export interface CardMark {
  /** Null when no model could judge it and the learner compares. */
  result: "right" | "partly" | "wrong" | null;
  say: string;
  answer?: string;
  steps?: string[];
  output?: string;
  hint?: string;
  /** A command that is off. It can be typed again. */
  retry?: boolean;
}

export interface DrillEnd { xp_awarded: number; streak: Player["streak"] }

export interface SparIdea { id: string; title: string; clarity: "unseen" | "shaky" | "clear" }

/** The opening turn has only a question. */
export interface TutorTurn {
  role: "tutor";
  question: string;
  kind?: "answer" | "question" | "stuck";
  verdict?: "right" | "partly" | "wrong" | "none";
  right?: string;
  wrong?: string;
  fact?: string;
  beyond_page?: boolean;
  cleared?: string[];
  turned_around?: string[];
}

export interface Spar {
  topic_id: string;
  ideas: SparIdea[];
  ready: boolean;
  turns: (TutorTurn | { role: "learner"; text: string })[];
}

export interface Turn { role: "boss" | "learner"; text: string }

/** What a question is about: a policy, a workflow, a log or code. */
export interface Exhibit { title: string; language: string; text: string }

export interface ClosedQuestion {
  exchange: Turn[];
  score: number;
  feedback: string;
  /** After a loss, only the points that were hit. */
  rubric: string[];
  hit: number[];
  /** Points covered halfway. Empty after a loss; `halfway` still counts them. */
  partial: number[];
  missed: number;
  halfway: number;
  wrong_claims: string[];
  exhibit: Exhibit | null;
  /** Line numbers, for a Spot question. After a loss `missed` is empty. */
  spotted: { found: number[]; missed: number[]; wrong: number[] } | null;
  /** The learner's version of the exhibit in a Repair, and after a win one that works. */
  repaired: string | null;
  solution: string | null;
}

/** Shown once, when a topic is checked off. */
export interface Growth {
  first: { question: string; answer: string } | null;
  best: { question: string; answer: string; score: number } | null;
  turned_around: { title: string; first: string; best: string }[];
}

export interface FightResult {
  /** Missing on fights from before this existed. */
  growth?: Growth | null;
  won: boolean;
  average: number;
  stars: number;
  verdict: "understood" | "shaky" | "not_yet";
  xp_value: number;
  xp_awarded: number;
  level_before: number;
  level_after: number;
  /** Topics that became Held in this review, with the Rank it earned if any. */
  held?: { title: string; track: string | null; rank: string | null }[];
  gaps: { question: string; missed: string[]; topic: { title: string; href: string } | null; ideas?: string[]; spar?: boolean }[];
  summary: string;
}

export interface Fight {
  id: string;
  tier: Tier;
  target_id: string;
  difficulty: Difficulty;
  status: "active" | "won" | "lost";
  mode: "ai" | "self";
  notice: string;
  title: string;
  back: string;
  /** Interview Mode: every answer is timed. Without it, `seconds_left` is null. */
  interview: boolean;
  seconds: number;
  seconds_left: number | null;
  pass_score: number;
  shields: number;
  shields_max: number;
  hp: number;
  hp_max: number;
  idx: number;
  total: number;
  phase: "answer" | "selfgrade" | "done";
  current: { exchange: Turn[]; is_followup: boolean; rubric: string[] | null; move: "defend" | "spot" | "repair"; exhibit: Exhibit | null; to_find: number; repair: { must_work: string[]; must_stop: number; text: string } | null } | null;
  history: ClosedQuestion[];
  result: FightResult | null;
  /** After a win, the topic the path goes to. */
  next: { title: string; href: string } | null;
}
