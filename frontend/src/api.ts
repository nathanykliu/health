// shared types, the fetch wrapper, and small formatting helpers

export type Answers = {
  into_bed_time: string;
  tried_to_sleep_time: string;
  minutes_to_fall_asleep: number;
  awakening_count: number;
  minutes_awake_overnight: number;
  final_awakening_time: string;
  out_of_bed_time: string;
  sleep_quality: number;
  context_tags: string[];
  comment: string;
};

export type Night = {
  diary_date: string;
  entry: Answers;
  perceived_sleep_minutes: number;
  device_sleep_minutes: number;
  gap_minutes: number;
  trend: { date: string; felt: number | null; device: number | null }[];
  average_gap_minutes: number;
  nights_within_30: number;
  nights_with_data: number;
  quality_tracks_device: string | null;
};

export type HistoryRow = {
  diary_date: string;
  perceived_sleep_minutes: number;
  device_sleep_minutes: number;
  gap_minutes: number;
  sleep_quality: number;
};

export type Session = { token: string; name: string };

export const TAGS = ["Late caffeine", "Alcohol", "Nap", "Stress"];
export const QUALITY = ["Very poor", "Poor", "Fair", "Good", "Very good"];

// ---- session, kept in the browser between visits ----

const SESSION_KEY = "sleepchecker-session";
let session: Session | null = null;
let onLoggedOut = () => {};

export function loadSession(): Session | null {
  try {
    session = JSON.parse(localStorage.getItem(SESSION_KEY) ?? "null");
  } catch {
    session = null;
  }
  return session;
}

export function saveSession(next: Session | null) {
  session = next;
  try {
    if (next) localStorage.setItem(SESSION_KEY, JSON.stringify(next));
    else localStorage.removeItem(SESSION_KEY);
  } catch {
    // storage blocked (private window); the session still lasts for this tab
  }
}

export function whenLoggedOut(handler: () => void) {
  onLoggedOut = handler;
}

// ---- requests ----

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(session ? { Authorization: `Bearer ${session.token}` } : {}),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => null);
  if (response.status === 401 && session) {
    saveSession(null);
    onLoggedOut();
  }
  if (!response.ok) {
    const message = typeof data?.detail === "string" ? data.detail : "Something went wrong. Check your answers and try again.";
    throw new ApiError(message, response.status);
  }
  return data as T;
}

// ---- formatting ----

/** 350 -> "5 h 50 min", 45 -> "45 min" */
export function duration(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  return hours ? `${hours} h ${minutes % 60} min` : `${minutes} min`;
}

/** -38 -> "−38 min", 12 -> "+12 min" */
export function signedDuration(minutes: number): string {
  const sign = minutes < 0 ? "−" : minutes > 0 ? "+" : "";
  return sign + duration(Math.abs(minutes));
}

/** today's date in the user's own time zone, as YYYY-MM-DD */
export function todayIso(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

/** "2026-11-09" -> "Mon, Nov 9" */
export function dayLabel(iso: string): string {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
}
