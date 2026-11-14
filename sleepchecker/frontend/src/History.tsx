import { useEffect, useState } from "react";
import { api, dayLabel, duration, HistoryRow, Night, signedDuration } from "./api";

export default function History({ onOpen }: { onOpen: (night: Night) => void }) {
  const [rows, setRows] = useState<HistoryRow[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<HistoryRow[]>("GET", "/entries").then(setRows, (problem) => setError(problem.message));
  }, []);

  const open = (date: string) => api<Night>("GET", `/entries/${date}`).then(onOpen, (problem) => setError(problem.message));

  return (
    <section className="card">
      <h1>Sleep history</h1>
      <p className="muted">Tap a night to see its comparison</p>
      <hr />
      {error && <p className="error">{error}</p>}
      {rows?.length === 0 && <p className="muted">No nights logged yet.</p>}
      {rows?.map((row) => (
        <button key={row.diary_date} className="history-row" onClick={() => open(row.diary_date)}>
          <span>
            <strong>{dayLabel(row.diary_date)}</strong>
            <span className="muted small">
              Felt {duration(row.perceived_sleep_minutes)} · Device {duration(row.device_sleep_minutes)}
            </span>
          </span>
          <strong>{signedDuration(row.gap_minutes)}</strong>
        </button>
      ))}
    </section>
  );
}
