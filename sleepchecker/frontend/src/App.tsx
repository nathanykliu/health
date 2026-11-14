import { FormEvent, useEffect, useState } from "react";
import { api, loadSession, Night, saveSession, Session, todayIso, whenLoggedOut } from "./api";
import CheckIn from "./CheckIn";
import History from "./History";
import Result from "./Result";

type Screen = { name: "checkin"; date: string } | { name: "result"; night: Night } | { name: "history" };

export default function App() {
  const [session, setSession] = useState<Session | null>(loadSession);
  const [screen, setScreen] = useState<Screen>({ name: "checkin", date: todayIso() });

  useEffect(() => whenLoggedOut(() => setSession(null)), []);

  if (!session) {
    return (
      <Login
        onLoggedIn={(next) => {
          saveSession(next);
          setSession(next);
          setScreen({ name: "checkin", date: todayIso() });
        }}
      />
    );
  }

  const logOut = () => {
    saveSession(null);
    setSession(null);
  };

  return (
    <main>
      {screen.name === "checkin" && (
        <CheckIn
          key={screen.date}
          name={session.name}
          date={screen.date}
          onDateChange={(date) => setScreen({ name: "checkin", date })}
          onSaved={(night) => setScreen({ name: "result", night })}
        />
      )}
      {screen.name === "result" && <Result night={screen.night} onHistory={() => setScreen({ name: "history" })} />}
      {screen.name === "history" && <History onOpen={(night) => setScreen({ name: "result", night })} />}

      <nav>
        <button onClick={() => setScreen({ name: "checkin", date: todayIso() })}>Check-in</button>
        <button onClick={() => setScreen({ name: "history" })}>History</button>
        <button onClick={logOut}>Log out</button>
      </nav>
    </main>
  );
}

function Login({ onLoggedIn }: { onLoggedIn: (session: Session) => void }) {
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = creating ? { name, email, password } : { email, password };
      onLoggedIn(await api<Session>("POST", creating ? "/register" : "/login", body));
    } catch (problem) {
      setError((problem as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <form className="card" onSubmit={submit}>
        <h1>SleepChecker</h1>
        <p className="muted">How you think you slept, next to how you actually slept</p>
        <hr />
        {creating && (
          <label className="stacked">
            Name
            <input className="box wide" value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} />
          </label>
        )}
        <label className="stacked">
          Email
          <input className="box wide" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label className="stacked">
          Password
          <input
            className="box wide"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={creating ? 8 : undefined}
            maxLength={72}
          />
        </label>
        {error && <p className="error">{error}</p>}
        <button className="primary" disabled={busy}>
          {creating ? "Create account" : "Log in"}
        </button>
        <button type="button" className="link" onClick={() => setCreating(!creating)}>
          {creating ? "I already have an account" : "Create an account"}
        </button>
      </form>
    </main>
  );
}
