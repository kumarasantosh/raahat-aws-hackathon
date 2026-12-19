"use client";
import { useEffect, useRef, useState } from "react";
import type { Map as GL, Marker, GeoJSONSource } from "maplibre-gl";
import type { Snapshot } from "../lib/contract";
import { MapPin } from "lucide-react";
const key = process.env.NEXT_PUBLIC_MAP_KEY;
type Props = {
  d: Snapshot;
  playback?: number;
  focus: string;
  onPick: (id: string) => void;
  pin?: number[];
  onPin?: (p: number[]) => void;
};
export default function City({
  d,
  playback = 0,
  focus,
  onPick,
  pin,
  onPin,
}: Props) {
  const node = useRef<HTMLDivElement>(null),
    [map, set] = useState<GL>(),
    [err, error] = useState(false),
    last = useRef("");
  useEffect(() => {
    let gone = false,
      m: GL;
    import("maplibre-gl")
      .then((gl) => {
        if (gone || !node.current) return;
        gl.setWorkerUrl("/maplibre-gl-worker.mjs");
        m = new gl.Map({
          container: node.current,
          center: [77.217, 28.644],
          zoom: 11.1,
          style: key
            ? "https://maps.geo.ap-south-1.amazonaws.com/v2/styles/Standard/descriptor?color-scheme=Dark&key=" +
              key
            : "https://tiles.openfreemap.org/styles/fiord",
        });
        m.addControl(new gl.NavigationControl({ showCompass: false }));
        m.on("load", () => {
          if (gone) return;
          m.addSource("paths", {
            type: "geojson",
            data: { type: "FeatureCollection", features: [] },
          });
          m.addLayer({
            id: "paths",
            type: "line",
            source: "paths",
            paint: {
              "line-color": "#66c7fc",
              "line-opacity": 0.75,
              "line-width": 2.6,
              "line-dasharray": [3, 2],
            },
          });
          set(m);
        });
        if (onPin) m.on("click", (e) => onPin([e.lngLat.lng, e.lngLat.lat]));
      })
      .catch(() => error(true));
    return () => {
      gone = true;
      m?.remove();
    };
  }, []);
  useEffect(() => {
    if (!map) return;
    let disposed = false;
    const markers: Marker[] = [];
    const frames = new Set<number>();
    function animate(marker: Marker, path: number[][]) {
      if (
        !playback ||
        path.length < 2 ||
        window.matchMedia("(prefers-reduced-motion: reduce)").matches
      )
        return;
      const dist = [0];
      for (let i = 1; i < path.length; i++)
        dist.push(
          dist[i - 1] +
            Math.hypot(
              0.88 * (path[i][0] - path[i - 1][0]),
              path[i][1] - path[i - 1][1],
            ),
        );
      const total = dist[dist.length - 1];
      if (!total) return;
      const start = performance.now();
      let i = 1,
        frame = 0;
      function tick(t: number) {
        frames.delete(frame);
        if (disposed) return;
        const fraction = Math.min(
          1,
          Math.max(0, ((t - start) * playback) / 60000),
        );
        const position = fraction * total;
        while (i < path.length - 1 && dist[i] <= position) i++;
        const f = (position - dist[i - 1]) / (dist[i] - dist[i - 1] || 1);
        const a = path[i - 1],
          b = path[i];
        marker.setLngLat([a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])]);
        if (fraction < 1) {
          frame = requestAnimationFrame(tick);
          frames.add(frame);
        }
      }
      tick(start);
    }
    import("maplibre-gl").then((gl) => {
      if (disposed) return;
      const points = new Map<string, [number, number]>();
      function mark(
        id: string,
        lng: number | null,
        lat: number | null,
        cls: string,
        label: string,
        title: string,
        size = 0,
      ) {
        if (lng == null || lat == null) return;
        points.set(id, [lng, lat]);
        const el = document.createElement("button");
        el.className = "marker " + cls + (focus === id ? " chosen" : "");
        el.textContent = label;
        el.title = title;
        el.ariaLabel = title;
        if (size) el.style.width = el.style.height = size + "px";
        el.onclick = (e) => {
          e.stopPropagation();
          onPick(id);
        };
        const marker = new gl.Marker({ element: el })
          .setLngLat([lng, lat])
          .addTo(map!);
        markers.push(marker);
        if (cls === "vehicle" && d.movement?.[label])
          animate(marker, d.movement[label]);
      }
      if (pin) mark("pin", pin[0], pin[1], "medical", "+", "Report location");
      else {
        const beds = new Map(d.beds.map((b) => [b.code, b]));
        for (const s of d.shelters) {
          const b = beds.get(s.code)!;
          mark(
            "s" + s.code,
            s.lng,
            s.lat,
            "site " +
              (b.confidence === "reported" && b.freeEstimate ? "" : "stale"),
            "",
            s.name + " · " + b.freeEstimate + " free",
            9 + Math.min(8, Math.sqrt(b.freeEstimate)),
          );
        }
        for (const r of d.reports)
          mark(
            "r" + r.rid,
            r.lng,
            r.lat,
            r.status === "medical"
              ? "medical"
              : (r.risk || 0) >= 1.5
                ? "high"
                : "low",
            r.status === "medical" ? "!" : "",
            r.text,
          );
        for (const v of d.vans)
          mark(
            "v" + v.vanId,
            v.lng,
            v.lat,
            "vehicle",
            v.vanId,
            v.cluster + " · " + v.vanId,
          );
        const routes = d.plan.routes.filter((r) => r.stops.length);
        const selected = routes.find(
          (r) =>
            "v" + r.vanId === focus ||
            r.stops.some(
              (s) =>
                "r" + s.ref === focus ||
                "s" + d.plan.assignments[s.ref] === focus,
            ),
        );
        const paths = selected ? [selected] : routes;
        const source = map.getSource("paths") as GeoJSONSource;
        source?.setData({
          type: "FeatureCollection",
          features: paths.map((route) => ({
            type: "Feature",
            properties: {},
            geometry: {
              type: "LineString",
              coordinates: d.roads?.[route.vanId] ?? [
                points.get("v" + route.vanId)!,
                ...route.stops
                  .slice(0, selected ? undefined : 2)
                  .map((s) =>
                    points.get(
                      s.type === "pickup"
                        ? "r" + s.ref
                        : "s" + d.plan.assignments[s.ref],
                    )!,
                  ),
              ],
            },
          })),
        });
        if (focus !== last.current && points.has(focus))
          map.easeTo({
            center: points.get(focus),
            zoom: Math.max(12, map.getZoom()),
            duration: 500,
          });
        last.current = focus;
      }
    });
    return () => {
      disposed = true;
      frames.forEach((id) => cancelAnimationFrame(id));
      markers.forEach((m) => m.remove());
    };
  }, [map, d, focus, pin, playback]);
  return (
    <div className="city">
      <div ref={node} className="absolute inset-0" />
      {!map && (
        <div className="loading">
          {err ? "Map unavailable • use the lists" : "Loading Delhi map…"}
        </div>
      )}
      {!pin && (
        <div className="legend">
          <MapPin size={14} />
          Delhi <span>◆ Shelter</span>
          <b>● High risk</b>
          <em>● Other</em>
        </div>
      )}
    </div>
  );
}
