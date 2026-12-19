"use client";
import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowUpRight, ChevronRight, Play } from "lucide-react";
import Brand from "./brand";
import initial from "../../public/snapshot.json";
import runs from "../../../bench/results.json";
import { api } from "../lib/api";
import shelters from "../../../data/shelters.json";

type Row = (typeof shelters)[number];
type Area = {
  lat: number;
  lng: number;
  beds: number;
  used: number;
  reported: number;
  count: number;
};

/* One bubble per approximate area: size = beds, fill = last night's use */
const areas: Area[] = Object.values(
  (shelters as Row[]).reduce<Record<string, Area>>((acc, s) => {
    if (s.lat == null || s.lng == null) return acc;
    const k = s.lat + "," + s.lng;
    const a = (acc[k] ??= {
      lat: s.lat,
      lng: s.lng,
      beds: 0,
      used: 0,
      reported: 0,
      count: 0,
    });
    a.count++;
    a.beds += s.capacity;
    if (s.reportedLastNight && s.lastNightOccupancy != null) {
      a.reported += s.capacity;
      a.used += s.lastNightOccupancy;
    }
    return acc;
  }, {}),
).sort((a, b) => b.beds - a.beds);

const box = { w: 520, h: 560, lat: [28.47, 28.82], lng: [76.98, 77.34] };
const x = (lng: number) =>
  ((lng - box.lng[0]) / (box.lng[1] - box.lng[0])) * box.w;
const y = (lat: number) =>
  box.h - ((lat - box.lat[0]) / (box.lat[1] - box.lat[0])) * box.h;
const places: [string, number, number][] = [
  ["Rohini", 28.736, 77.08],
  ["Kashmere Gate", 28.667, 77.228],
  ["Connaught Place", 28.632, 77.219],
  ["Anand Vihar", 28.647, 77.316],
  ["Dwarka", 28.585, 77.048],
  ["Nizamuddin", 28.589, 77.251],
  ["Okhla", 28.53, 77.27],
];

const sum = (
  k: "raahat" | "baseline",
  m: "highRiskReached" | "unreachedBefore4am" | "vanKm",
) => runs.reduce((a, r) => a + r[k][m], 0);
const fewerLeft = Math.round(
  (1 -
    sum("raahat", "unreachedBefore4am") /
      sum("baseline", "unreachedBefore4am")) *
    100,
);
const fewerKm = Math.round(
  (1 - sum("raahat", "vanKm") / sum("baseline", "vanKm")) * 100,
);
const moreHigh = (
  (sum("raahat", "highRiskReached") / sum("baseline", "highRiskReached") - 1) *
  100
).toFixed(1);
const perNight = (k: "raahat" | "baseline") =>
  (sum(k, "unreachedBefore4am") / runs.length).toFixed(1);

function ShelterMap() {
  const calm = useReducedMotion();
  const [hot, setHot] = useState<Area | null>(null);
  return (
    <figure className="atlas">
      <svg
        viewBox={`0 0 ${box.w} ${box.h}`}
        role="img"
        aria-label="Approximate map of Delhi's night shelter areas, sized by beds and filled by last night's occupancy"
      >
        {[1, 2, 3, 4, 5].map((i) => (
          <line
            key={"h" + i}
            x1="0"
            x2={box.w}
            y1={(box.h / 6) * i}
            y2={(box.h / 6) * i}
            className="grid"
          />
        ))}
        {[1, 2, 3, 4].map((i) => (
          <line
            key={"v" + i}
            y1="0"
            y2={box.h}
            x1={(box.w / 5) * i}
            x2={(box.w / 5) * i}
            className="grid"
          />
        ))}
        {areas.map((a, i) => {
          const r = 3 + Math.sqrt(a.beds) * 0.62;
          const share = a.reported ? Math.min(1, a.used / a.reported) : 0;
          const grow = calm
            ? {}
            : {
                initial: { scale: 0, opacity: 0 },
                animate: { scale: 1, opacity: 1 },
                transition: {
                  type: "spring" as const,
                  bounce: 0,
                  duration: 0.6,
                  delay: 0.15 + Math.min(0.9, i * 0.008),
                },
              };
          return (
            <motion.g
              key={a.lat + "," + a.lng}
              {...grow}
              style={{ transformBox: "fill-box", transformOrigin: "center" }}
              className={hot === a ? "hot" : ""}
              onPointerEnter={() => setHot(a)}
              onPointerLeave={() => setHot(null)}
            >
              <circle
                cx={x(a.lng)}
                cy={y(a.lat)}
                r={r}
                className={a.reported ? "area" : "area silent"}
              />
              {a.reported > 0 && (
                <circle
                  cx={x(a.lng)}
                  cy={y(a.lat)}
                  r={Math.max(1.5, r * Math.sqrt(share))}
                  className="used"
                />
              )}
            </motion.g>
          );
        })}
        {places.map(([name, lat, lng]) => {
          const right = x(lng) > box.w * 0.8;
          return (
            <text
              key={name}
              x={x(lng) + (right ? -7 : 7)}
              y={y(lat) - 7}
              textAnchor={right ? "end" : "start"}
              className="place"
            >
              {name}
            </text>
          );
        })}
      </svg>
      <figcaption>
        {hot ? (
          <span className="readout">
            <b>
              {hot.count} shelter{hot.count > 1 ? "s" : ""} ·{" "}
              {hot.beds.toLocaleString("en-IN")} beds
            </b>
            {hot.reported
              ? `${hot.used} people where reported last night`
              : "No report last night"}
          </span>
        ) : (
          <>
            <span>
              <i className="k-beds" /> Beds in an area
            </span>
            <span>
              <i className="k-used" /> People there last night
            </span>
            <span>
              <i className="k-silent" /> Didn’t report
            </span>
          </>
        )}
        <small>Positions are approximate area centres, not addresses.</small>
      </figcaption>
    </figure>
  );
}

function Reveal({
  children,
  className,
  id,
}: {
  children: React.ReactNode;
  className: string;
  id?: string;
}) {
  const calm = useReducedMotion();
  return (
    <motion.section
      id={id}
      className={className}
      initial={calm ? { opacity: 0 } : { opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ type: "spring", bounce: 0, duration: 0.7 }}
    >
      {children}
    </motion.section>
  );
}

export default function Home() {
  const [data, set] = useState(initial);
  useEffect(() => {
    fetch(api + "/snapshot")
      .then((r) => r.json())
      .then((d) => {
        if (d?.capacity && d?.updatedAt) set(d);
      })
      .catch(() => {});
  }, []);
  const when = (s: string, time = false) =>
    new Date(s).toLocaleString("en-GB", {
      timeZone: "Asia/Kolkata",
      day: "numeric",
      month: "long",
      ...(time ? { hour: "2-digit", minute: "2-digit" } : {}),
    });
  const n = (v: number) => v.toLocaleString("en-IN");
  const silent = data.locations - data.reporting;
  return (
    <main className="home">
      <header>
        <div className="wrap bar">
          <Brand />
          <nav>
            <a href="#how">How it works</a>
            <a href="#evidence">Evidence</a>
            <a className="outline" href="/control/">
              Control room <ChevronRight size={16} />
            </a>
          </nav>
        </div>
      </header>

      <section className="wrap lead">
        <div className="copy">
          <p className="eyebrow">
            Delhi · night of {when(data.night + "T12:00:00Z")}
          </p>
          <h1>
            {n(data.occupied)} people slept in Delhi’s night shelters.{" "}
            <span>There was room for {n(data.capacity)}.</span>
          </h1>
          <p className="sub">
            Empty beds don’t help someone asleep under a flyover at 2 AM. A
            rescue van has to find them first, and take them somewhere that can
            actually take them in. Raahat plans those van runs.
          </p>
          <div className="actions">
            <a className="primary" href="/control/?play=1">
              <Play size={17} fill="currentColor" />
              Watch a simulated night
            </a>
            <a className="textlink" href="#how">
              How it works <ChevronRight size={16} />
            </a>
          </div>
          <p className="source">
            Figures from the{" "}
            <a href={data.source} target="_blank" rel="noreferrer">
              DUSIB occupancy report <ArrowUpRight size={13} />
            </a>
            , retrieved {when(data.updatedAt, true)} IST. {n(silent)} of{" "}
            {n(data.locations)} shelters didn’t report, so the true count is
            unknown.
          </p>
        </div>
        <ShelterMap />
      </section>

      <Reveal className="wrap facts">
        <div>
          <strong>{n(data.locations)}</strong>
          <span>night shelters in the DUSIB network</span>
        </div>
        <div>
          <strong>13</strong>
          <span>rescue vans listed for winter 2026–27</span>
        </div>
        <div>
          <strong>10 PM–4 AM</strong>
          <span>the window rescue teams work in</span>
        </div>
        <div>
          <strong>
            {Math.round((100 * data.reporting) / data.locations)}%
          </strong>
          <span>of shelters reported last night</span>
        </div>
      </Reveal>

      <Reveal className="wrap steps" id="how">
        <h2>What Raahat does at 1:40 AM</h2>
        <ol>
          <li>
            <h3>Sorts the calls</h3>
            <p>
              Reports from the helpline and app are merged when they describe
              the same person. Anyone unresponsive is pulled out with “Call 102
              / 112” and never routed to a shelter.
            </p>
          </li>
          <li>
            <h3>Ranks who to reach first</h3>
            <p>
              Priority rises with the cold, waiting time, age, wet clothes and
              no blanket. It’s a rule anyone can read, not a black box, and
              every call shows why it ranked where it did.
            </p>
          </li>
          <li>
            <h3>Routes vans to beds that fit</h3>
            <p>
              Each group gets a shelter that matches (women, families, children)
              and has space. Vans are routed within six seats and the 4 AM
              cutoff. When a caretaker marks a shelter full, routes change in
              seconds.
            </p>
          </li>
        </ol>
        <p className="aside">
          Amazon Bedrock reads free-text reports in Hindi, Hinglish or English
          into fields an operator confirms. It never decides who goes where.
        </p>
      </Reveal>

      <Reveal className="wrap evidence" id="evidence">
        <h2>Against oldest-first dispatch</h2>
        <p className="sub">
          The same simulated calls, run through both policies on {runs.length}{" "}
          seeded nights.
        </p>
        <div className="result">
          <div>
            <strong>{perNight("raahat")}</strong>
            <span>people still outside at 4 AM, per night</span>
          </div>
          <div className="vs">vs</div>
          <div className="muted-num">
            <strong>{perNight("baseline")}</strong>
            <span>with oldest call first, nearest free van</span>
          </div>
        </div>
        <ul className="minor">
          <li>
            <b>{fewerLeft}%</b> fewer people left outside
          </li>
          <li>
            <b>{fewerKm}%</b> fewer van-kilometres
          </li>
          <li>
            <b>+{moreHigh}%</b> more high-risk people reached
          </li>
        </ul>
        <p className="fine">
          Simulated calls, approximate travel times and an assumed 5°C. This
          compares two dispatch policies; it is not an estimate of lives saved.
        </p>
      </Reveal>

      <footer className="wrap end">
        <span>
          Raahat is a simulation built for WeMakeDevs × AWS Winter Hacks. It is
          not an emergency service. In an emergency call 112.
        </span>
        <a href="/control/">
          Open the control room <ChevronRight size={15} />
        </a>
      </footer>
    </main>
  );
}
