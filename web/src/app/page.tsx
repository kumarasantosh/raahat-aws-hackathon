"use client";
import { useEffect, useState, useRef } from "react";
import {
  Play,
  Moon,
  ArrowUpRight,
  MapPin,
  BedDouble,
  House,
  ClipboardCheck,
  X,
  Clock3,
  Database,
  ChevronRight,
  Route,
  Ambulance,
} from "lucide-react";
import Brand from "./brand";
import initial from "../../public/snapshot.json";
import { api } from "../lib/api";
export default function Home() {
  const [data, set] = useState(initial),
    modal = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    fetch(api + "/snapshot")
      .then((r) => r.json())
      .then((d) => {
        if (d?.capacity && d?.updatedAt) set(d);
      })
      .catch(() => {});
  }, []);
  const date = (s: string, time = false) =>
    new Date(s).toLocaleString("en-GB", {
      timeZone: "Asia/Kolkata",
      day: "numeric",
      month: "short",
      year: "numeric",
      ...(time ? { hour: "2-digit", minute: "2-digit" } : {}),
    });
  return (
    <main className="home">
      <header>
        <div className="wrap bar">
          <Brand />
          <nav>
            <button onClick={() => modal.current?.showModal()}>
              How it works
            </button>
            <a href={data.source} target="_blank" rel="noreferrer">
              Data source <ArrowUpRight size={16} />
            </a>
            <a className="outline" href="/control/">
              Control room <ChevronRight size={16} />
            </a>
          </nav>
        </div>
      </header>
      <section className="hero">
        <div className="art" />
        <div className="wrap intro">
          <div className="eyebrow">
            <Moon size={17} fill="currentColor" /> Delhi winter night rescue
          </div>
          <h1>
            From the cold
            <br />
            to <em>safe shelter.</em>
          </h1>
          <p>
            Raahat helps Delhi’s night teams decide who needs help first, which
            van to send, and where a bed is available.
          </p>
          <a className="primary watch" href="/control/?play=1">
            <Play size={19} fill="currentColor" />
            Watch a simulated night
          </a>
          <div className="note">
            <Clock3 size={15} />
            10 PM – 4 AM IST
            <span /> <MapPin size={15} />
            Delhi, India
          </div>
        </div>
      </section>
      <section className="wrap summary">
        <div className="bar">
          <h2>Delhi shelter snapshot</h2>
          <span className="dated">
            <i /> DUSIB · {date(data.night)}
          </span>
        </div>
        <div className="stats">
          {[
            [BedDouble, "Beds occupied", data.occupied, data.capacity],
            [House, "Shelters reporting", data.reporting, data.locations],
            [
              ClipboardCheck,
              "Reporting coverage",
              Math.round((100 * data.reporting) / data.locations),
              0,
            ],
          ].map(([Icon, label, n, total]: any) => (
            <div className="stat" key={label}>
              <div className="label">
                <Icon size={20} />
                {label}
              </div>
              <strong>
                {n.toLocaleString("en-IN")}
                {total ? (
                  <small> / {total.toLocaleString("en-IN")}</small>
                ) : (
                  "%"
                )}
              </strong>
              {!total && (
                <div className="meter">
                  <div style={{ width: n + "%" }} />
                </div>
              )}
            </div>
          ))}
        </div>
        <footer>
          <Database size={14} />
          Updated {date(data.updatedAt, true)} IST <b>·</b> Occupancy is a
          nightly estimate. Confirm beds before dispatch.
        </footer>
      </section>
      <dialog ref={modal}>
        <div className="bar">
          <h2>How Raahat works</h2>
          <button aria-label="Close" onClick={() => modal.current?.close()}>
            <X />
          </button>
        </div>
        <h3>
          <Moon /> Replay a winter night
        </h3>
        <p>
          Follow simulated calls between 10 PM and 4 AM. A priority score
          considers exposure, age and waiting time. It is a heuristic, not a
          medical assessment.
        </p>
        <h3>
          <Route /> Plan each pickup
        </h3>
        <p>
          The planner matches groups to suitable beds and routes vans within
          their capacity. Mark a shelter full to see the plan change.
        </p>
        <h3>
          <Ambulance /> Keep people in control
        </h3>
        <p>
          All reports are simulated. Shelter figures come from DUSIB. This demo
          cannot dispatch emergency services.
        </p>
        <a className="primary" href="/control/">
          Open control room
        </a>
      </dialog>
    </main>
  );
}
