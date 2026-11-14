import { FormEvent, ReactNode, useEffect, useState } from "react";
import { api, ApiError, dayLabel, Night, QUALITY, TAGS, todayIso } from "./api";

type Props = {
  name: string;
  date: string;
  onDateChange: (date: string) => void;
  onSaved: (night: Night) => void;
};

const EMPTY = {
  into_bed_time: "",
  tried_to_sleep_time: "",
  minutes_to_fall_asleep: "",
  awakening_count: "",
  minutes_awake_overnight: "",
  final_awakening_time: "",
  out_of_bed_time: "",
};

export default function CheckIn({ name, date, onDateChange, onSaved }: Props) {
  const [fields, setFields] = useState(EMPTY);
  const [quality, setQuality] = useState<number | null>(null);
  const [tags, setTags] = useState<string[]>([]);
  const [comment, setComment] = useState("");
  const [notesOpen, setNotesOpen] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // if this night was already logged, load it for editing
  useEffect(() => {
    api<Night>("GET", `/entries/${date}`)
      .then(({ entry }) => {
        setFields({
          into_bed_time: entry.into_bed_time.slice(0, 5),
          tried_to_sleep_time: entry.tried_to_sleep_time.slice(0, 5),
          minutes_to_fall_asleep: String(entry.minutes_to_fall_asleep),
          awakening_count: String(entry.awakening_count),
          minutes_awake_overnight: String(entry.minutes_awake_overnight),
          final_awakening_time: entry.final_awakening_time.slice(0, 5),
          out_of_bed_time: entry.out_of_bed_time.slice(0, 5),
        });
        setQuality(entry.sleep_quality);
        setTags(entry.context_tags);
        setComment(entry.comment);
        setNotesOpen(entry.context_tags.length > 0 || entry.comment !== "");
      })
      .catch((problem) => {
        if (!(problem instanceof ApiError && problem.status === 404)) setError(problem.message);
      });
  }, [date]);

  const set = (field: keyof typeof EMPTY) => (value: string) => setFields({ ...fields, [field]: value });
  const wokeUp = Number(fields.awakening_count) > 0;

  async function save(event: FormEvent) {
    event.preventDefault();
    if (quality === null) return setError("Rate how well you slept.");
    setBusy(true);
    setError("");
    try {
      const night = await api<Night>("PUT", `/entries/${date}`, {
        ...fields,
        minutes_to_fall_asleep: Number(fields.minutes_to_fall_asleep),
        awakening_count: Number(fields.awakening_count),
        minutes_awake_overnight: wokeUp ? Number(fields.minutes_awake_overnight) : 0,
        sleep_quality: quality,
        context_tags: tags,
        comment,
      });
      onSaved(night);
    } catch (problem) {
      setError((problem as Error).message);
      setBusy(false);
    }
  }

  const isToday = date === todayIso();

  return (
    <form className="card" onSubmit={save}>
      <h1>Good morning, {name}</h1>
      <label className="muted date-pick">
        {isToday ? "Log last night" : "Log the night before"} · <u>{dayLabel(date)}</u>
        <input
          type="date"
          value={date}
          max={todayIso()}
          required
          onClick={(e) => {
            try {
              e.currentTarget.showPicker();
            } catch {
              // older browsers fall back to their own date input behavior
            }
          }}
          onChange={(e) => e.target.value && onDateChange(e.target.value)}
        />
      </label>
      <hr />

      <Row label="Got into bed">
        <input className="box" type="time" required value={fields.into_bed_time} onChange={(e) => set("into_bed_time")(e.target.value)} />
      </Row>
      <Row label="Tried to sleep">
        <input className="box" type="time" required value={fields.tried_to_sleep_time} onChange={(e) => set("tried_to_sleep_time")(e.target.value)} />
      </Row>
      <Row label="Time to fall asleep">
        <Minutes value={fields.minutes_to_fall_asleep} max={240} onChange={set("minutes_to_fall_asleep")} />
      </Row>
      <Row label="Times you woke up">
        <span className="box">
          <input type="number" required min={0} max={20} value={fields.awakening_count} onChange={(e) => set("awakening_count")(e.target.value)} style={fitWidth(fields.awakening_count)} />
        </span>
      </Row>
      {wokeUp && (
        <Row label="Time awake overnight">
          <Minutes value={fields.minutes_awake_overnight} onChange={set("minutes_awake_overnight")} />
        </Row>
      )}
      <Row label="Final wake-up">
        <input className="box" type="time" required value={fields.final_awakening_time} onChange={(e) => set("final_awakening_time")(e.target.value)} />
      </Row>
      <Row label="Got out of bed">
        <input className="box" type="time" required value={fields.out_of_bed_time} onChange={(e) => set("out_of_bed_time")(e.target.value)} />
      </Row>

      <h2>How well did you sleep?</h2>
      <div className="quality">
        {QUALITY.map((label, index) => (
          <button type="button" key={label} className={quality === index + 1 ? "selected" : ""} onClick={() => setQuality(index + 1)} aria-label={label}>
            {index + 1}
          </button>
        ))}
      </div>
      <div className="quality-labels">
        {QUALITY.map((label, index) => {
          const shown = index === 0 || index === 4 || quality === index + 1;
          return (
            <span key={label} className={quality === index + 1 ? "picked" : ""}>
              {shown ? label : ""}
            </span>
          );
        })}
      </div>

      {notesOpen ? (
        <div className="notes">
          <p>Anything that might have affected last night's sleep?</p>
          <div className="tags">
            {TAGS.map((tag) => (
              <label key={tag}>
                <input
                  type="checkbox"
                  checked={tags.includes(tag)}
                  onChange={(e) => setTags(e.target.checked ? [...tags, tag] : tags.filter((t) => t !== tag))}
                />
                {tag}
              </label>
            ))}
          </div>
          <label className="stacked">
            Comments
            <textarea className="box wide" maxLength={500} rows={3} value={comment} onChange={(e) => setComment(e.target.value)} />
          </label>
        </div>
      ) : (
        <button type="button" className="link" onClick={() => setNotesOpen(true)}>
          + Add notes: caffeine, alcohol, naps, stress
        </button>
      )}

      {error && <p className="error">{error}</p>}
      <button className="primary" disabled={busy}>
        {busy ? "Saving…" : "Save check-in"}
      </button>
    </form>
  );
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="row">
      <span>{label}</span>
      {children}
    </label>
  );
}

function Minutes({ value, max, onChange }: { value: string; max?: number; onChange: (value: string) => void }) {
  return (
    <span className="box">
      <input type="number" required min={0} max={max} value={value} onChange={(e) => onChange(e.target.value)} style={fitWidth(value)} />
      min
    </span>
  );
}

// number inputs don't shrink to their content, so size them to the digits typed
const fitWidth = (value: string) => ({ width: `${Math.max(value.length, 1) + 1}ch` });
