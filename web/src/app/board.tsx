"use client";
import { useEffect, useState, useRef } from "react";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";
// Apple-style default: critically damped spring, no overshoot (apple-design skill)
const spring = { type: "spring", bounce: 0, duration: 0.35 } as const;
import {
  Pause,
  Play,
  Radio,
  Plus,
  Truck,
  House,
  ArrowUpRight,
  TriangleAlert,
  Thermometer,
  ArrowLeft,
  Minus,
  ChevronRight,
  MapPin,
  ChevronDown,
} from "lucide-react";
import Segmented from "./segmented";
import Brand from "./brand";
import City from "./map";
import { call, session, load, ws, api, type Session } from "../lib/api";
import type { Snapshot, ReportFields } from "../lib/contract";
import summary from "../../public/snapshot.json";
import runs from "../../../bench/results.json";
const fmt = (m: number) =>
  new Date((1320 + m) * 60000).toISOString().slice(11, 16);
const time = (s: string) => s.slice(11, 16);
const total = (
  k: "raahat" | "baseline",
  m: "highRiskReached" | "unreachedBefore4am" | "vanKm",
) => runs.reduce((a, x) => a + x[k][m], 0);
const n = (k: "raahat" | "baseline") => total(k, "highRiskReached");
const pct = (a: number, b: number) => Math.round(Math.abs(a / b - 1) * 100);
function Comparison({ d }: { d: Snapshot }) {
  const [tab, change] = useState(0);
  const result = runs.find((x) => x.seed === d.seed)!;
  const rows =
    tab === 0
      ? [
          [
            "High risk reached",
            d.projected.high,
            d.plan.metrics.baseline?.high,
          ],
          [
            "Median min",
            d.projected.minutes || "—",
            d.plan.metrics.baseline?.minutes || "—",
          ],
          ["Unreached", d.projected.left, d.plan.metrics.baseline?.left],
        ]
      : (
          [
            ["High risk reached", "highRiskReached"],
            ["Median min", "medianMinutesToShelter"],
            ["Unreached", "unreachedBefore4am"],
            ["Van km", "vanKm"],
          ] as const
        ).map(([name, k]) => [name, result.raahat[k], result.baseline[k]]);
  return (
    <section className="compare">
      <div className="bar">
        <h3>Raahat vs baseline</h3>
        <Segmented
          small
          label="Comparison scope"
          options={["Now", "Full night"] as const}
          value={tab ? "Full night" : "Now"}
          onChange={(v) => change(v === "Now" ? 0 : 1)}
        />
      </div>
      <p className="muted">
        {tab
          ? "Benchmark · seed " + d.seed + " · 5°C"
          : "Projected for current queue"}
      </p>
      <table>
        <thead>
          <tr>
            <th>Metric</th>
            <th>Raahat</th>
            <th>FIFO</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row[0]}>
              {row.map((v, i) => (
                <td key={i}>
                  {typeof v === "number"
                    ? v >= 100
                      ? Math.round(v).toLocaleString("en-IN")
                      : Number.isInteger(v)
                        ? v
                        : v.toFixed(1)
                    : v}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="proof">
        Across {runs.length} simulated nights, Raahat left{" "}
        <b>
          {pct(
            total("raahat", "unreachedBefore4am"),
            total("baseline", "unreachedBefore4am"),
          )}
          % fewer people in the cold
        </b>{" "}
        at 4 AM, reached {((n("raahat") / n("baseline") - 1) * 100).toFixed(1)}%
        more high-risk people and drove{" "}
        {pct(total("raahat", "vanKm"), total("baseline", "vanKm"))}% fewer
        van-km. Approximate travel · 5°C.
      </p>
    </section>
  );
}
function ReportForm({
  d,
  s,
  submit,
}: {
  d: Snapshot;
  s: Session;
  submit: (e: object) => void;
}) {
  const [pin, move] = useState([77.2286, 28.6675]),
    [text, write] = useState(""),
    [notice, tell] = useState("");
  const [fields, edit] = useState<ReportFields>({
    ageGroup: "unknown",
    gender: "unknown",
    count: 1,
    wet: false,
    noBlanket: false,
    unresponsive: false,
    notes: null,
  });
  async function extract() {
    tell("Reading…");
    try {
      const r = await call("/parse", s, { text, nightId: s.nightId });
      edit(r.fields);
      tell(
        r.provider === "local-rules"
          ? "Local rules · Review all fields · " +
              (r.sourceQuotes.join(" · ") || "No matches")
          : "Bedrock · " +
              Math.round(r.confidence * 100) +
              "% confidence · " +
              r.sourceQuotes.join(" · "),
      );
    } catch {
      tell("AI unavailable, fill fields by hand");
    }
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        submit({ type: "report", text, fields, lat: pin[1], lng: pin[0] });
      }}
    >
      <h2>New simulated report</h2>
      <p className="muted">
        Use fictional details only. Do not include names or phone numbers.
      </p>
      <textarea
        required
        placeholder="Describe the location and what you see…"
        value={text}
        maxLength={1000}
        onChange={(e) => write(e.target.value)}
      />
      <button
        type="button"
        className="outline"
        disabled={!text.trim()}
        onClick={extract}
      >
        Extract fields
      </button>
      <p role="status">{notice}</p>
      <div className="bar">
        {(["ageGroup", "gender"] as const).map((k) => (
          <label key={k}>
            {k === "ageGroup" ? "Age" : "Gender"}
            <select
              value={fields[k]}
              onChange={(e) => edit({ ...fields, [k]: e.target.value })}
            >
              {(k === "gender"
                ? ["unknown", "female", "male"]
                : ["unknown", "adult", "child", "elderly"]
              ).map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
        ))}
        <label>
          People
          <input
            min={1}
            max={100}
            type="number"
            required
            value={fields.count}
            onChange={(e) => edit({ ...fields, count: +e.target.value })}
          />
        </label>
      </div>
      <div className="switches">
        {(
          [
            ["wet", "Wet clothes"],
            ["noBlanket", "No blanket"],
            ["unresponsive", "Unresponsive"],
          ] as const
        ).map(([k, name]) => (
          <button
            type="button"
            key={k}
            role="switch"
            aria-checked={fields[k]}
            className={k === "unresponsive" ? "danger" : ""}
            onClick={() => edit({ ...fields, [k]: !fields[k] })}
          >
            <span>{name}</span>
            <i aria-hidden />
          </button>
        ))}
      </div>
      {fields.unresponsive && <p className="alert">Call 102 / 112 now</p>}
      <p className="muted">
        Tap to place pin · {pin[1].toFixed(4)}, {pin[0].toFixed(4)}
      </p>
      <City d={d} pin={pin} focus="" onPick={() => {}} onPin={move} />
      <button className="primary" disabled={!text.trim()}>
        Confirm simulated report
      </button>
    </form>
  );
}
export default function Board({ mode }: { mode: string }) {
  const calm = useReducedMotion();
  // Popovers materialize from their anchor (bottom-right) and leave the same way
  const pop = calm
    ? { initial: { opacity: 0 }, animate: { opacity: 1 }, exit: { opacity: 0 } }
    : {
        initial: { opacity: 0, scale: 0.94, filter: "blur(6px)" },
        animate: { opacity: 1, scale: 1, filter: "blur(0px)" },
        exit: { opacity: 0, scale: 0.94, filter: "blur(6px)" },
        transition: spring,
      };
  const [d, set] = useState<Snapshot>(),
    [error, fail] = useState(""),
    [focus, pick] = useState(""),
    [speed, rate] = useState(60),
    [playing, play] = useState(false),
    [busy, wait] = useState(false),
    [seek, scrub] = useState<number>(),
    [msg, tell] = useState(""),
    [filter, show] = useState("All");
  const auth = useRef<Session | null>(null),
    running = useRef(false);
  const control = mode === "control";
  async function update(action = "", body?: object) {
    if (!auth.current || running.current) return;
    running.current = true;
    wait(true);
    try {
      const s = auth.current;
      if (action) await call("/nights/" + s.nightId + "/" + action, s, body);
      const next = await load(s);
      set(next);
      fail("");
      if (next.minute >= 360) play(false);
      if (action === "events") {
        tell("Update saved");
        localStorage.setItem("raahatRefresh", String(Date.now()));
        if (mode === "report") location.href = "/control/";
      }
    } catch {
      fail("Could not update the night. Check the API and retry.");
      play(false);
    } finally {
      running.current = false;
      wait(false);
    }
  }
  useEffect(() => {
    let alive = true,
      socket: WebSocket | undefined;
    const q = new URLSearchParams(location.search);
    session()
      .then(async (s) => {
        if (!alive) return;
        auth.current = s;
        const p = q.has("play");
        play(p);
        pick(
          mode === "van"
            ? "v" + (q.get("id") || "V01")
            : mode === "shelter"
              ? "s" + (q.get("code") || "")
              : "",
        );
        if (ws) {
          socket = new WebSocket(
            ws + "?nightId=" + s.nightId + "&token=" + s.token,
          );
          socket.onmessage = () => update();
        }
        await update(
          p ? "start" : "",
          p ? { minute: 220, speed: 60 } : undefined,
        );
      })
      .catch(() =>
        fail("Connection unavailable. Start the Raahat API and retry."),
      );
    const sync = (e: StorageEvent) => {
      if (e.key === "raahatRefresh") update();
    };
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("storage", sync);
      alive = false;
      socket?.close();
    };
  }, []);
  useEffect(() => {
    if (!d || !playing || seek !== undefined) return;
    const t = setInterval(
      () => (api ? update() : update("start", { minute: d.minute + 1, speed })),
      api ? 4000 : 60000 / speed,
    );
    return () => clearInterval(t);
  }, [playing, d, speed, seek]);
  if (!d)
    return (
      <main className="loading">
        <Brand />
        <p>{error || "Preparing the Delhi night shift…"}</p>
        {error && <button onClick={() => location.reload()}>Retry</button>}
      </main>
    );
  const reports = [...d.reports].sort(
    (a, b) =>
      Number(b.status === "medical") - Number(a.status === "medical") ||
      (b.risk || 0) - (a.risk || 0),
  );
  const v = d.vans.find((v) => "v" + v.vanId === focus) || d.vans[0],
    route = d.plan.routes.find((r) => r.vanId === v.vanId),
    stop = route?.stops[0];
  const site = d.shelters.find((s) => "s" + s.code === focus) || d.shelters[0],
    bed = d.beds.find((b) => b.code === site.code)!;
  const submit = (body: object) => {
    tell("");
    update("events", body);
  };
  const crew = (type: string) =>
    submit({
      type,
      vanId: v.vanId,
      rid: stop?.ref,
      code: stop ? d.plan.assignments[stop.ref] : undefined,
    });
  const shelter = (code: string) =>
    d.shelters.find((s) => s.code === code)?.name;
  const locationOf = (rid: string) =>
    d.reports.find((r) => r.rid === rid)?.text.split(" ke paas ")[0] || rid;
  const selected = reports.find((r) => "r" + r.rid === focus);
  const dispatch = (m: number, p = playing, x = speed) => {
    play(p);
    update("start", { minute: m, speed: p ? x : 0 });
  };
  return (
    <main className={control ? "board" : "field"}>
      <div className="bar top">
        <Brand />
        <div className="sim">
          <Radio size={17} /> SIMULATED NIGHT <span>· Seed {d.seed}</span>
        </div>
        {control ? (
          <>
            <div className="muted stamp">
              DUSIB ·{" "}
              {new Date(
                d.snapshot?.updatedAt || summary.updatedAt,
              ).toLocaleString("en-GB", {
                timeZone: "Asia/Kolkata",
                day: "numeric",
                month: "short",
                hour: "2-digit",
                minute: "2-digit",
              })}{" "}
              IST
            </div>
            <span
              className="flexrow temp"
              title={
                d.weather
                  ? "Open-Meteo · Delhi · " +
                    d.weather.time +
                    " IST · Air " +
                    d.weather.temperature_2m +
                    "°C · Wind " +
                    d.weather.wind_speed_10m +
                    " km/h"
                  : "Weather unavailable or disabled. Using scenario temperature."
              }
            >
              <Thermometer size={17} />
              {d.temp}°C {d.weather ? "feels like · Open-Meteo" : "assumed"}
            </span>
            <a href="/report/" className="primary">
              <Plus size={17} />
              Report
            </a>
          </>
        ) : (
          <a href="/control/">
            <ArrowLeft size={17} />
            Control room
          </a>
        )}
      </div>
      {error && (
        <button className="alert" onClick={() => update()}>
          {error} Retry
        </button>
      )}
      {control ? (
        <>
          <div className="work">
            <aside className="queue">
              <div className="pad">
                <div className="bar">
                  <h2>Report queue</h2>
                  <b>{reports.length}</b>
                </div>
                <Segmented
                  label="Filter reports"
                  options={["All", "High risk", "Unassigned"] as const}
                  value={filter as "All"}
                  onChange={(x) => show(x)}
                />
              </div>
              {!reports.length && (
                <p className="pad">
                  No reports yet. Start playback or add a report.
                </p>
              )}
              {reports
                .filter(
                  (r) =>
                    r.status === "medical" ||
                    filter === "All" ||
                    (filter === "High risk"
                      ? (r.risk || 0) >= 1.5
                      : r.status === "open"),
                )
                .map((r) => {
                  const med = r.status === "medical",
                    high = (r.risk || 0) >= 1.5;
                  return (
                    <article
                      className={
                        (med ? "urgent " : "") +
                        (selected === r ? "selected" : "")
                      }
                      key={r.rid}
                    >
                      <button
                        className="entry"
                        aria-expanded={selected === r}
                        onClick={() => pick(selected === r ? "" : "r" + r.rid)}
                      >
                        {med && (
                          <span className="alert">
                            <TriangleAlert size={16} /> Call 102 / 112 now
                          </span>
                        )}
                        <div className="bar">
                          <b>{locationOf(r.rid)}</b>
                          <small>{time(r.t)}</small>
                        </div>
                        <div className="tags">
                          <span className={med || high ? "alert" : "cool"}>
                            {med ? "Medical" : high ? "High risk" : "Standard"}
                          </span>{" "}
                          · {r.fields.ageGroup} · {r.fields.count}{" "}
                          {r.fields.count === 1 ? "person" : "people"}{" "}
                          {r.fields.noBlanket ? " · No blanket" : ""}
                          {r.fields.wet ? " · Wet" : ""}
                        </div>
                        <div className="bar muted">
                          <span>
                            {r.rid} · {r.status}
                          </span>
                          <motion.span
                            className="disclose"
                            aria-hidden
                            animate={{ rotate: selected === r ? 180 : 0 }}
                            transition={spring}
                          >
                            <ChevronDown size={16} />
                          </motion.span>
                        </div>
                      </button>
                      <AnimatePresence initial={false}>
                        {selected === r && (
                          <motion.div
                            key="why"
                            initial={{ opacity: 0, height: 0, y: -6 }}
                            animate={{ opacity: 1, height: "auto", y: 0 }}
                            exit={{ opacity: 0, height: 0, y: -6 }}
                            transition={spring}
                            style={{
                              overflow: "hidden",
                              transformOrigin: "top",
                            }}
                            className="why"
                          >
                            <p>{r.text}</p>
                            <p>{d.plan.reasons[r.rid]}</p>
                            {d.plan.assignments[r.rid] && (
                              <a
                                href={
                                  "/shelter/?code=" +
                                  encodeURIComponent(d.plan.assignments[r.rid])
                                }
                              >
                                Manage shelter <ArrowUpRight size={16} />
                              </a>
                            )}
                            {r.clusterId === r.rid && (
                              <button
                                onClick={() =>
                                  submit({ type: "split", rid: r.rid })
                                }
                              >
                                Split cluster
                              </button>
                            )}
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </article>
                  );
                })}
            </aside>
            <div className="mapzone">
              <City
                d={d}
                playback={playing ? speed : 0}
                focus={focus}
                onPick={pick}
              />
              <div className="info">
                <span>{d.completed} sheltered</span> · {d.plan.solveMs} ms ·{" "}
                <span title="Local OSRM uses OpenStreetMap streets and typical driving speeds. Shelter pins are approximate area centers.">
                  {d.routing === "osrm"
                    ? "OSRM streets"
                    : d.routing === "mixed"
                      ? "Mixed estimates"
                      : d.approx
                        ? "Approx. travel"
                        : "Road matrix"}
                </span>{" "}
                ·{" "}
                {d.audit?.ok === true ? (
                  <b
                    className="audit"
                    title="Checked seats, bed eligibility, pickups, drops and cutoff"
                  >
                    ✓ Plan audited
                  </b>
                ) : d.audit?.ok === false ? (
                  <b className="audit bad" title={String(d.audit.errors)}>
                    Audit failed
                  </b>
                ) : (
                  <b>Audit unavailable</b>
                )}
              </div>
              <AnimatePresence>
                {focus.startsWith("s") && (
                  <motion.a
                    key={"s" + site.code}
                    {...pop}
                    className="popup"
                    href={"/shelter/?code=" + encodeURIComponent(site.code)}
                  >
                    <House />
                    {site.name} · {bed.freeEstimate} free · {bed.confidence}
                    <ChevronRight />
                  </motion.a>
                )}
                {focus.startsWith("v") && (
                  <motion.a
                    key={"v" + v.vanId}
                    {...pop}
                    className="popup"
                    href={"/van/?id=" + v.vanId}
                  >
                    <Truck />
                    {v.vanId} · Open crew view
                    <ChevronRight />
                  </motion.a>
                )}
              </AnimatePresence>
            </div>
            <aside className="fleet">
              <Comparison d={d} />
              <div className="bar pad">
                <h2>Rescue vans</h2>
                <b>{d.vans.length}</b>
              </div>
              {d.vans.map((van) => {
                const next = d.plan.routes.find((r) => r.vanId === van.vanId)
                  ?.stops[0];
                return (
                  <button
                    key={van.vanId}
                    className={
                      "entry " + (focus === "v" + van.vanId ? "selected" : "")
                    }
                    onClick={() => pick("v" + van.vanId)}
                  >
                    <div className="bar">
                      <span className="flexrow">
                        <Truck size={18} />
                        {van.vanId}
                      </span>
                      {(() => {
                        const aboard = van.onboard.reduce(
                          (a, id) =>
                            a +
                            (d.reports.find((r) => r.rid === id)?.fields
                              .count || 0),
                          0,
                        );
                        return (
                          <span
                            className="seats"
                            aria-label={
                              aboard + " of " + van.capacity + " seats taken"
                            }
                            title={aboard + " / " + van.capacity + " aboard"}
                          >
                            {Array.from({ length: van.capacity }, (_, i) => (
                              <i
                                key={i}
                                className={i < aboard ? "taken" : ""}
                              />
                            ))}
                          </span>
                        );
                      })()}
                    </div>
                    <div className="bar muted">
                      <span>
                        {next
                          ? next.type === "pickup"
                            ? locationOf(next.ref)
                            : shelter(d.plan.assignments[next.ref])
                          : "Idle"}
                      </span>
                      {next && <b>{time(next.eta)}</b>}
                    </div>
                  </button>
                );
              })}
            </aside>
          </div>
          <div className="timeline">
            <button
              className="primary"
              aria-label={playing ? "Pause" : "Play"}
              onClick={() =>
                dispatch(d.minute === 360 ? 0 : d.minute, !playing)
              }
            >
              {playing ? <Pause size={18} /> : <Play size={18} />}
            </button>
            <strong>{fmt(seek ?? d.minute)}</strong>
            <Segmented
              small
              label="Replay speed"
              options={[1, 30, 60] as const}
              value={speed as 1}
              format={(x) => x + "×"}
              onChange={(x) => {
                rate(x);
                dispatch(d.minute, playing, x);
              }}
            />
            <span>22:00</span>
            <input
              aria-label="Night timeline"
              type="range"
              min="0"
              max="360"
              value={seek ?? d.minute}
              style={
                {
                  "--p": ((seek ?? d.minute) / 360) * 100 + "%",
                } as React.CSSProperties
              }
              onChange={(e) => scrub(+e.target.value)}
              onPointerUp={(e) => {
                dispatch(+e.currentTarget.value, false);
                scrub(undefined);
              }}
              onKeyUp={(e) => {
                dispatch(+e.currentTarget.value, false);
                scrub(undefined);
              }}
            />
            <span>04:00</span>
            <a href="/shelter/">
              <House size={17} />
              Beds
            </a>
          </div>
        </>
      ) : (
        <section className="phone">
          {mode === "report" ? (
            <ReportForm d={d} s={auth.current!} submit={submit} />
          ) : mode === "shelter" ? (
            <>
              <h2>Shelter desk</h2>
              <select
                aria-label="Shelter"
                value={site.code}
                onChange={(e) => {
                  pick("s" + e.target.value);
                  tell("");
                }}
              >
                {d.shelters.map((s) => (
                  <option value={s.code} key={s.code}>
                    {s.name} · {s.code}
                  </option>
                ))}
              </select>
              <p>
                {site.tags.join(" · ")} · {bed.source} · {bed.confidence}
              </p>
              <strong className="big">{bed.freeEstimate}</strong>
              <p>Estimated free beds of {site.capacity}</p>
              <div className="bar">
                {[-1, 1].map((k) => (
                  <button
                    key={k}
                    className="outline"
                    disabled={
                      busy ||
                      bed.freeEstimate + k < 0 ||
                      bed.freeEstimate + k > site.capacity
                    }
                    onClick={() =>
                      submit({
                        type: "bed",
                        code: site.code,
                        free: bed.freeEstimate + k,
                      })
                    }
                  >
                    {k < 0 ? <Minus /> : <Plus />}1 bed
                  </button>
                ))}
              </div>
              <button
                className="primary"
                disabled={busy || !bed.freeEstimate}
                onClick={() =>
                  submit({ type: "bed", code: site.code, free: 0 })
                }
              >
                Mark full
              </button>
            </>
          ) : (
            <>
              <h2>Van crew</h2>
              <select
                aria-label="Van"
                value={v.vanId}
                onChange={(e) => {
                  pick("v" + e.target.value);
                  tell("");
                }}
              >
                {d.vans.map((x) => (
                  <option key={x.vanId} value={x.vanId}>
                    {x.vanId} · {x.cluster}
                  </option>
                ))}
              </select>
              {stop ? (
                <>
                  <h3>
                    <MapPin />
                    {stop.type} · {time(stop.eta)} IST
                  </h3>
                  <p>{d.reports.find((r) => r.rid === stop.ref)?.text}</p>
                  <p>Drop at {shelter(d.plan.assignments[stop.ref])}</p>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() =>
                      crew(stop.type === "pickup" ? "picked" : "dropped")
                    }
                  >
                    {stop.type === "pickup" ? "Picked up" : "Dropped"}
                  </button>
                  {stop.type === "pickup" && (
                    <button
                      className="outline"
                      disabled={busy}
                      onClick={() => crew("not_found")}
                    >
                      Not found
                    </button>
                  )}
                </>
              ) : (
                <p>No scheduled stops</p>
              )}
            </>
          )}
          <p role="status">{msg}</p>
          <p className="muted">
            DUSIB · {summary.night} · {fmt(d.minute)} IST simulation
          </p>
        </section>
      )}
      <div className="disclaim">
        Simulation only · Heuristic priority · Six seats assumed · Not an
        emergency service
      </div>
    </main>
  );
}
