import { dayLabel, duration, Night, QUALITY, signedDuration, todayIso } from "./api";

export default function Result({ night, onHistory }: { night: Night; onHistory: () => void }) {
  const gap = night.gap_minutes;
  const gapText =
    gap < 0 ? `You slept ${duration(-gap)} more than it felt` : gap > 0 ? `You slept ${duration(gap)} less than it felt` : "Your sense of sleep matched your device";
  const quality = night.entry.sleep_quality;
  const tallest = Math.max(...night.trend.flatMap((n) => [n.felt ?? 0, n.device ?? 0]), 1);

  return (
    <section className="card">
      <h1>
        {night.diary_date === todayIso() ? "Last night" : "Night before"} · {dayLabel(night.diary_date)}
      </h1>
      <p className="muted">Diary saved and matched with your device</p>

      <div className="tiles">
        <div className="tile">
          <span className="muted">You felt</span>
          <strong>{duration(night.perceived_sleep_minutes)}</strong>
        </div>
        <div className="tile">
          <span className="muted">Device measured</span>
          <strong>{duration(night.device_sleep_minutes)}</strong>
        </div>
      </div>

      <div className="callout">
        <strong>{gapText}</strong>
        <span>
          You rated it {QUALITY[quality - 1]} ({quality} of 5)
        </span>
      </div>

      <h2>Last 14 nights (hours asleep)</h2>
      <div className="legend">
        <span className="felt">You felt</span>
        <span className="device">Device</span>
      </div>
      <div className="bars" aria-label="Felt versus device sleep for the last 14 nights">
        {night.trend.map((n) => (
          <div key={n.date} className="pair" title={dayLabel(n.date)}>
            {n.felt !== null && <i className="felt" style={{ height: `${(n.felt / tallest) * 100}%` }} />}
            {n.device !== null && <i className="device" style={{ height: `${(n.device / tallest) * 100}%` }} />}
          </div>
        ))}
      </div>

      <dl>
        <dt>Average gap</dt>
        <dd>{signedDuration(night.average_gap_minutes)}</dd>
        <dt>Nights within 30 min</dt>
        <dd>
          {night.nights_within_30} of {night.nights_with_data}
        </dd>
        <dt>Quality rating tracks device</dt>
        <dd>{night.quality_tracks_device ?? "Needs 5+ nights"}</dd>
      </dl>
      <p className="muted small">A self-awareness tool, not a diagnosis</p>

      <button className="secondary" onClick={onHistory}>
        View sleep history
      </button>
    </section>
  );
}
