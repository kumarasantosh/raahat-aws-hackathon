"use strict";
const el = (id) => document.getElementById(id);
const form = el("entry"),
  fields = form.elements;
let key = "",
  current,
  busy = false,
  expiry;
const clock = (t) =>
  new Date(t).toLocaleTimeString("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
  });
function add(parent, tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  parent.append(node);
  return node;
}
function changeKind() {
  const report = fields.kind.value === "reports";
  el("details").hidden = !report;
  el("category").hidden = fields.kind.value !== "shelters";
  el("available").hidden = report;
  fields.available.required = !report;
  fields.available.disabled = report;
  fields.count.disabled = !report;
}
function render(data) {
  current = data;
  el("login").hidden = true;
  el("room").hidden = false;
  el("nova").hidden = !data.bedrock;
  el("shift").textContent =
    "Shift " + data.shift + " · synced " + clock(data.time) + " IST";
  const records = el("records");
  records.replaceChildren();
  for (const [kind, rows] of Object.entries(data.state)) {
    add(records, "h3", kind.toUpperCase() + " · " + Object.keys(rows).length);
    for (const [id, row] of Object.entries(rows)) {
      const line = add(records, "div", "");
      line.className = "row";
      const info = row.fields
        ? row.fields.count +
          " people" +
          (row.fields.unresponsive ? " · EMERGENCY" : "")
        : (row.tag || "van") +
          " · " +
          row.available +
          " free" +
          (Date.parse(data.time) - Date.parse(row.updated) > 1800000
            ? " · EXPIRED"
            : "");
      add(
        line,
        "span",
        id +
          " · " +
          info +
          " · " +
          clock(row.updated) +
          " · " +
          row.lat +
          ", " +
          row.lng,
      );
      add(line, "button", "Remove").onclick = () => {
        if (confirm("Remove " + id + " from this shift?"))
          send("remove", { kind, id });
      };
    }
  }
  const out = el("plan"),
    plan = data.plan;
  clearTimeout(expiry);
  out.replaceChildren();
  if (!plan) return;
  expiry = setTimeout(
    () => {
      out.textContent =
        "Proposal expired. Reconfirm availability and recalculate.";
    },
    Math.max(0, Date.parse(plan.expiresAt) - Date.parse(data.time)),
  );
  add(
    out,
    "p",
    clock(plan.createdAt) +
      " IST · " +
      plan.routing +
      " · " +
      plan.temperature +
      "°C",
  );
  for (const route of plan.routes) {
    if (!route.stops.length) continue;
    add(out, "h3", route.vanId);
    for (const stop of route.stops) {
      add(
        out,
        "div",
        clock(stop.eta) +
          " · " +
          stop.type +
          " " +
          stop.ref +
          " · " +
          stop.people +
          " people" +
          (stop.type === "drop" ? " at " + plan.assignments[stop.ref] : ""),
      );
    }
  }
  for (const [id, reason] of Object.entries(plan.reasons))
    add(out, "p", id + " · " + reason);
  for (const id of Object.keys(data.state.reports)) {
    if (!plan.assignments[id] && !plan.reasons[id])
      add(out, "p", id + " · Review possible duplicate manually");
  }
}
async function send(action, body = {}) {
  if (busy) return;
  busy = true;
  el("notice").textContent = "Updating…";
  try {
    const response = await fetch("/dispatch", {
      method: "POST",
      headers: {
        Authorization: "Bearer " + key,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        action,
        shift: current?.shift,
        revision: current?.revision,
        ...body,
      }),
    });
    const data = await response.json();
    if (!response.ok)
      throw Error(
        data.error || data.detail || "Unable to update. Refresh the register.",
      );
    el("notice").textContent = "";
    if (action === "parse") {
      for (const name of ["count", "gender", "ageGroup"])
        fields[name].value = data.fields[name];
      for (const name of ["wet", "noBlanket", "unresponsive"])
        fields[name].checked = data.fields[name];
      el("notice").textContent =
        "Amazon Bedrock suggestions · Verify every field before saving.";
      return;
    }
    render(data);
    if (action === "save") {
      form.reset();
      changeKind();
    }
  } catch (error) {
    el("notice").textContent = error.message;
    el("plan").replaceChildren();
  } finally {
    busy = false;
  }
}
el("login").onsubmit = (e) => {
  e.preventDefault();
  key = e.target.elements.key.value;
  e.target.reset();
  send("read");
};
el("refresh").onclick = () => send("read");
el("exit").onclick = () => location.reload();
fields.kind.onchange = changeKind;
el("compute").onsubmit = (e) => {
  e.preventDefault();
  send("plan", { temperature: Number(e.target.elements.temperature.value) });
};
el("extract").onclick = () => send("parse", { text: fields.text.value });
form.onsubmit = (e) => {
  e.preventDefault();
  const entry = {
    kind: fields.kind.value,
    id: fields.namedItem("id").value,
    lat: Number(fields.lat.value),
    lng: Number(fields.lng.value),
  };
  if (entry.kind === "reports") {
    entry.fields = {
      ageGroup: fields.ageGroup.value,
      gender: fields.gender.value,
      count: Number(fields.count.value),
      wet: fields.wet.checked,
      noBlanket: fields.noBlanket.checked,
      unresponsive: fields.unresponsive.checked,
    };
  } else {
    entry.available = Number(fields.available.value);
    if (entry.kind === "shelters") entry.tag = fields.tag.value;
  }
  send("save", { entry });
};
changeKind();
