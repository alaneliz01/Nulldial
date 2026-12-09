import { FormEvent, useCallback, useEffect, useState } from "react";
import Devices from "./Devices";
import Nox, { NoxMood } from "./Nox";
import { Alias, api, connectEvents, getToken, Handshake, LogEntry, Rule, setToken, Stats, Unauthorized } from "./api";

type Tab = "handshakes" | "aliases" | "rules" | "audit";

const TABS: { id: Tab; label: string }[] = [
  { id: "handshakes", label: "Handshakes" },
  { id: "aliases", label: "Alias" },
  { id: "rules", label: "Reglas" },
  { id: "audit", label: "Auditoría" },
];

const fmt = (iso: string) => new Date(iso).toLocaleString("es-MX", { dateStyle: "short", timeStyle: "short" });

export default function App() {
  const [token, setTok] = useState(getToken());
  const [tab, setTab] = useState<Tab>("handshakes");
  const [aliases, setAliases] = useState<Alias[]>([]);
  const [rules, setRules] = useState<Rule[]>([]);
  const [handshakes, setHandshakes] = useState<Handshake[]>([]);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [error, setError] = useState("");
  const [live, setLive] = useState(false);

  const logout = () => {
    setToken("");
    setTok("");
  };

  const guard = useCallback(async (fn: () => Promise<unknown>) => {
    setError("");
    try {
      await fn();
    } catch (e) {
      if (e instanceof Unauthorized) logout();
      else setError((e as Error).message);
    }
  }, []);

  const refresh = useCallback(
    () =>
      guard(async () => {
        const [a, r, h, l, s] = await Promise.all([api.aliases(), api.rules(), api.handshakes(), api.logs(), api.stats()]);
        setAliases(a);
        setRules(r);
        setHandshakes(h);
        setLogs(l);
        setStats(s);
      }),
    [guard],
  );

  useEffect(() => {
    if (!token) return;
    refresh();
    const stop = connectEvents(setLive, (event) => {
      if (event === "handshake.new" && "Notification" in window && Notification.permission === "granted") {
        new Notification("NullDial", { body: "Nox vio a alguien en la puerta", icon: "/icon.svg" });
      }
      refresh();
    });
    return () => {
      stop();
      setLive(false);
    };
  }, [token, refresh]);

  if (!token) return <Login onLogin={(t) => (setToken(t), setTok(t))} />;

  const mood: NoxMood = !live ? "sleep" : handshakes.length > 0 ? "alert" : "watch";
  const aliasName = (id: number | null) => aliases.find((a) => a.id === id)?.label ?? "Global";

  return (
    <div className="shell">
      <header className="top">
        <div className="brand">
          <Nox mood={mood} size={36} />
          <span>NullDial</span>
        </div>
        <nav>
          {TABS.map((t) => (
            <button key={t.id} className={tab === t.id ? "active" : ""} onClick={() => setTab(t.id)}>
              {t.label}
              {t.id === "handshakes" && handshakes.length > 0 && <span className="badge">{handshakes.length}</span>}
            </button>
          ))}
        </nav>
        <button className="ghost" onClick={logout}>
          Salir
        </button>
      </header>

      {error && <div className="error">{error}</div>}

      <main>
        {tab === "handshakes" && (
          <Handshakes items={handshakes} aliasName={aliasName} onResolve={(id, action) => guard(() => api.resolve(id, action).then(refresh))} />
        )}
        {tab === "aliases" && (
          <Aliases
            items={aliases}
            onCreate={(data) => guard(() => api.createAlias(data).then(refresh))}
            onBurn={(a) => {
              if (confirm(`¿Quemar el alias "${a.label}"? Dejará de existir para todos.`)) guard(() => api.burnAlias(a.id).then(refresh));
            }}
          />
        )}
        {tab === "rules" && (
          <Rules
            items={rules}
            aliases={aliases}
            aliasName={aliasName}
            onCreate={(data) => guard(() => api.createRule(data).then(refresh))}
            onDelete={(id) => guard(() => api.deleteRule(id).then(refresh))}
          />
        )}
        {tab === "audit" && <Audit logs={logs} stats={stats} />}
      </main>
    </div>
  );
}

function Login({ onLogin }: { onLogin: (token: string) => void }) {
  const [value, setValue] = useState("");
  return (
    <div className="login">
      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault();
          if (value.trim()) onLogin(value.trim());
        }}
      >
        <Nox mood="happy" size={128} />
        <h1>NullDial</h1>
        <p className="muted">Nox vigila tu línea. Ingresa tu token de administrador.</p>
        <input type="password" value={value} onChange={(e) => setValue(e.target.value)} placeholder="ADMIN_TOKEN" autoFocus />
        <button type="submit">Entrar</button>
      </form>
    </div>
  );
}

function Handshakes({
  items,
  aliasName,
  onResolve,
}: {
  items: Handshake[];
  aliasName: (id: number) => string;
  onResolve: (id: number, action: "allow_once" | "whitelist" | "block") => void;
}) {
  if (items.length === 0)
    return (
      <>
        <Devices />
        <Empty mascot text="Nadie está tocando la puerta. Nox sigue vigilando." />
      </>
    );
  return (
    <section className="list">
      <Devices />
      {items.map((h) => (
        <article key={h.id} className="card handshake">
          <div>
            <div className="mono big">{h.from_number}</div>
            <div className="muted">
              {h.channel === "call" ? "Llamada" : "SMS"} a <strong>{aliasName(h.alias_id)}</strong> · {fmt(h.created_at)} · código{" "}
              <span className="mono">{h.code}</span>
            </div>
            {h.body && <pre className="sms">{h.body}</pre>}
          </div>
          <div className="actions">
            <button onClick={() => onResolve(h.id, "allow_once")}>Permitir una vez</button>
            <button className="ok" onClick={() => onResolve(h.id, "whitelist")}>
              Whitelist
            </button>
            <button className="danger" onClick={() => onResolve(h.id, "block")}>
              Bloquear
            </button>
          </div>
        </article>
      ))}
    </section>
  );
}

function Aliases({ items, onCreate, onBurn }: { items: Alias[]; onCreate: (d: Partial<Alias> & { expires_in_hours?: number | null }) => void; onBurn: (a: Alias) => void }) {
  const [form, setForm] = useState({ label: "", category: "general", number: "", allow_calls: true, allow_sms: true, window_start: "", window_end: "", expires_in_hours: "" });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    onCreate({
      label: form.label,
      category: form.category,
      number: form.number,
      allow_calls: form.allow_calls,
      allow_sms: form.allow_sms,
      window_start: form.window_start || null,
      window_end: form.window_end || null,
      expires_in_hours: form.expires_in_hours ? Number(form.expires_in_hours) : null,
    });
    setForm({ ...form, label: "", number: "" });
  };

  return (
    <>
      <form className="card form" onSubmit={submit}>
        <h2>Nuevo alias</h2>
        <div className="grid">
          <label>Nombre<input required value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} placeholder="Entregas" /></label>
          <label>Categoría
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {["general", "conocidos", "entregas", "redes", "tramites"].map((c) => <option key={c}>{c}</option>)}
            </select>
          </label>
          <label>Número virtual (E.164)<input required pattern="^\+[1-9]\d{6,14}$" value={form.number} onChange={(e) => setForm({ ...form, number: e.target.value })} placeholder="+528112345678" /></label>
          <label>Expira en (horas)<input type="number" min={1} value={form.expires_in_hours} onChange={(e) => setForm({ ...form, expires_in_hours: e.target.value })} placeholder="48" /></label>
          <label>Desde<input type="time" value={form.window_start} onChange={(e) => setForm({ ...form, window_start: e.target.value })} /></label>
          <label>Hasta<input type="time" value={form.window_end} onChange={(e) => setForm({ ...form, window_end: e.target.value })} /></label>
        </div>
        <div className="checks">
          <label><input type="checkbox" checked={form.allow_calls} onChange={(e) => setForm({ ...form, allow_calls: e.target.checked })} /> Llamadas</label>
          <label><input type="checkbox" checked={form.allow_sms} onChange={(e) => setForm({ ...form, allow_sms: e.target.checked })} /> SMS</label>
        </div>
        <button type="submit">Crear alias</button>
      </form>

      <section className="list">
        {items.length === 0 && <Empty mascot text="Aún no tienes alias. Crea el primero y Nox lo cuidará." />}
        {items.map((a) => (
          <article key={a.id} className={`card alias ${a.status}`}>
            <div>
              <div className="row">
                <strong>{a.label}</strong>
                <span className="tag">{a.category}</span>
                {a.status === "burned" && <span className="tag danger">quemado</span>}
              </div>
              <div className="mono">{a.number}</div>
              <div className="muted">
                {[a.allow_calls && "llamadas", a.allow_sms && "SMS"].filter(Boolean).join(" + ") || "nada"}
                {a.window_start && a.window_end && ` · ${a.window_start.slice(0, 5)}–${a.window_end.slice(0, 5)}`}
                {a.expires_at && ` · expira ${fmt(a.expires_at)}`}
              </div>
            </div>
            {a.status === "active" && (
              <button className="danger" onClick={() => onBurn(a)}>
                Kill Switch
              </button>
            )}
          </article>
        ))}
      </section>
    </>
  );
}

function Rules({
  items,
  aliases,
  aliasName,
  onCreate,
  onDelete,
}: {
  items: Rule[];
  aliases: Alias[];
  aliasName: (id: number | null) => string;
  onCreate: (d: Partial<Rule>) => void;
  onDelete: (id: number) => void;
}) {
  const [form, setForm] = useState({ alias_id: "", number: "", action: "whitelist" as Rule["action"], allow_calls: true, allow_sms: true, window_start: "", window_end: "", note: "" });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    onCreate({
      ...form,
      alias_id: form.alias_id ? Number(form.alias_id) : null,
      window_start: form.window_start || null,
      window_end: form.window_end || null,
    });
    setForm({ ...form, number: "", note: "" });
  };

  return (
    <>
      <form className="card form" onSubmit={submit}>
        <h2>Nueva regla</h2>
        <div className="grid">
          <label>Número<input required pattern="^\+[1-9]\d{6,14}$" value={form.number} onChange={(e) => setForm({ ...form, number: e.target.value })} placeholder="+528112345678" /></label>
          <label>Alias
            <select value={form.alias_id} onChange={(e) => setForm({ ...form, alias_id: e.target.value })}>
              <option value="">Global (todos)</option>
              {aliases.filter((a) => a.status === "active").map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
            </select>
          </label>
          <label>Acción
            <select value={form.action} onChange={(e) => setForm({ ...form, action: e.target.value as Rule["action"] })}>
              <option value="whitelist">Whitelist</option>
              <option value="blacklist">Blacklist</option>
            </select>
          </label>
          <label>Nota<input value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} placeholder="Mamá, paquetería…" /></label>
          <label>Desde<input type="time" value={form.window_start} onChange={(e) => setForm({ ...form, window_start: e.target.value })} /></label>
          <label>Hasta<input type="time" value={form.window_end} onChange={(e) => setForm({ ...form, window_end: e.target.value })} /></label>
        </div>
        <div className="checks">
          <label><input type="checkbox" checked={form.allow_calls} onChange={(e) => setForm({ ...form, allow_calls: e.target.checked })} /> Llamadas</label>
          <label><input type="checkbox" checked={form.allow_sms} onChange={(e) => setForm({ ...form, allow_sms: e.target.checked })} /> SMS</label>
        </div>
        <button type="submit">Agregar regla</button>
      </form>

      <section className="card">
        {items.length === 0 ? (
          <p className="muted">Sin reglas todavía.</p>
        ) : (
          <table>
            <thead>
              <tr><th>Número</th><th>Alias</th><th>Acción</th><th>Permisos</th><th>Nota</th><th /></tr>
            </thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.id}>
                  <td className="mono">{r.number}</td>
                  <td>{aliasName(r.alias_id)}</td>
                  <td><span className={`tag ${r.action === "blacklist" ? "danger" : "ok"}`}>{r.action}</span></td>
                  <td className="muted">
                    {[r.allow_calls && "llamadas", r.allow_sms && "SMS"].filter(Boolean).join(" + ")}
                    {r.window_start && r.window_end && ` · ${r.window_start.slice(0, 5)}–${r.window_end.slice(0, 5)}`}
                  </td>
                  <td className="muted">{r.note}</td>
                  <td><button className="ghost" onClick={() => onDelete(r.id)}>Quitar</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}

function Audit({ logs, stats }: { logs: LogEntry[]; stats: Stats | null }) {
  const max = Math.max(1, ...(stats?.by_hour ?? [0]));
  return (
    <>
      {stats && (
        <section className="stats">
          <Stat label="Intentos (30 días)" value={stats.total} />
          <Stat label="Permitidos" value={stats.by_verdict.allow ?? 0} />
          <Stat label="Bloqueados" value={stats.by_verdict.block ?? 0} tone="danger" />
          <Stat label="Handshakes" value={stats.by_verdict.handshake ?? 0} tone="warn" />
        </section>
      )}

      {stats && (
        <section className="card">
          <h2>Intentos por hora del día</h2>
          <div className="hours">
            {stats.by_hour.map((n, h) => (
              <div key={h} className="hour" title={`${h}:00 — ${n} intentos`}>
                <div className="bar" style={{ height: `${(n / max) * 100}%` }} />
                <span>{h % 6 === 0 ? h : ""}</span>
              </div>
            ))}
          </div>
          {stats.top_blocked.length > 0 && (
            <>
              <h2>Números más bloqueados</h2>
              <ul className="top">
                {stats.top_blocked.map((t) => (
                  <li key={t.number}><span className="mono">{t.number}</span><span>{t.count}</span></li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}

      <section className="card">
        <h2>Bitácora</h2>
        <table>
          <thead>
            <tr><th>Fecha</th><th>Desde</th><th>Alias</th><th>Canal</th><th>Veredicto</th><th>Motivo</th></tr>
          </thead>
          <tbody>
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="muted">{fmt(l.created_at)}</td>
                <td className="mono">{l.from_number}</td>
                <td className="mono">{l.alias_number}</td>
                <td>{l.channel === "call" ? "Llamada" : "SMS"}</td>
                <td><span className={`tag ${l.verdict === "block" ? "danger" : l.verdict === "allow" ? "ok" : "warn"}`}>{l.verdict}</span></td>
                <td className="muted">{l.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}

function Stat({ label, value, tone }: { label: string; value: number; tone?: "danger" | "warn" }) {
  return (
    <div className={`card stat ${tone ?? ""}`}>
      <div className="muted">{label}</div>
      <div className="value">{value}</div>
    </div>
  );
}

function Empty({ text, mascot }: { text: string; mascot?: boolean }) {
  if (!mascot) return <div className="card empty muted">{text}</div>;
  return (
    <div className="card empty nox-say">
      <Nox mood="happy" size={96} />
      <div className="bubble">{text}</div>
    </div>
  );
}
