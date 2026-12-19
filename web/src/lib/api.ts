import type { Snapshot } from "./contract";
export const api = process.env.NEXT_PUBLIC_API_URL || "";
export const ws = process.env.NEXT_PUBLIC_WS_URL;
export type Session = { nightId: string; token: string };
export async function call(path: string, s?: Session, body?: object) {
  const r = await fetch(api + path, {
    method: body ? "POST" : "GET",
    headers: {
      ...(s ? { Authorization: "Bearer " + s.token } : {}),
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  if (!r.ok) throw Error(String(r.status));
  return r.json();
}
export async function session() {
  let s: Session = JSON.parse(localStorage.raahat || "null");
  if (s)
    try {
      await call("/nights/" + s.nightId, s);
      return s;
    } catch {}
  s = await call("/nights", undefined, { mode: "simulated", seed: 7 });
  localStorage.raahat = JSON.stringify(s);
  await call("/nights/" + s.nightId + "/start", s, { minute: 220, speed: 0 });
  return s;
}
export async function load(s: Session): Promise<Snapshot> {
  for (let i = 0; i < 20; i++) {
    const d = await call("/nights/" + s.nightId, s);
    if (!d.pending) return d;
    await new Promise((r) => setTimeout(r, 700));
  }
  throw Error("Plan pending");
}
