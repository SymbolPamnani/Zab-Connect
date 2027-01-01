import { useEffect, useState } from "react";
import { api } from "./api";

export function Directory() {
  const [list, setList] = useState([]);
  const [msg, setMsg] = useState("");
  const load = () => api("teachers/").then(setList).catch((e) => setMsg(e.message));
  useEffect(() => { load(); }, []);
  const ask = (id) => api(`courses/${id}/request-access/`, {}).then(() => { setMsg("Request sent. The teacher will review it."); load(); }).catch((e) => setMsg(e.message));
  const book = (id) => { sessionStorage.setItem("pickTeacher", String(id)); location.hash = "consultations"; };
  const label = { enrolled: "You have access", pending: "Request pending", rejected: "Request declined" };
  return (
    <section className="card flex flex-col gap-3 lg:col-span-2">
      <h2 className="title">Teachers ({list.length})</h2>
      <p>Anyone can ask for a consultation. To watch lectures, join classes and submit work for a subject, request access and wait for the teacher to approve.</p>
      <div className="grid gap-3 md:grid-cols-2">
        {list.map((t) => (
          <div key={t.id} className="border border-blue-100 rounded-lg p-3">
            <b>{t.name}</b>
            {t.courses.map((c) => (
              <p key={c.id} className="flex flex-wrap items-center gap-2 mt-1">
                {c.title}
                {c.state === "none" || c.state === "rejected"
                  ? <button className="btn-outline !py-1 text-sm" onClick={() => ask(c.id)}>{c.state === "rejected" ? "Ask again" : "Request access"}</button>
                  : <i>{label[c.state]}</i>}
              </p>
            ))}
            {t.days.length > 0 && <p className="text-sm mt-1">Consultation hours: {t.days.join(", ")}</p>}
            <button className="btn mt-2" onClick={() => book(t.id)}>Book consultation</button>
          </div>
        ))}
      </div>
      <p role="status">{msg}</p>
    </section>
  );
}

export function AccessRequests() {
  const [rows, setRows] = useState([]);
  const [msg, setMsg] = useState("");
  const load = () => api("access-requests/").then(setRows).catch((e) => setMsg(e.message));
  useEffect(() => { load(); }, []);
  const decide = (id, status) => api(`access-requests/${id}/decide/`, { status }).then(load).catch((e) => setMsg(e.message));
  return (
    <section className="card">
      <h2 className="title">Course access requests</h2>
      {!rows.length && <p>No pending requests.</p>}
      {rows.map((r) => (
        <div key={r.id} className="border-t border-blue-100 py-3 flex flex-wrap items-center gap-2">
          <span className="mr-auto"><b>{r.student}</b> · {r.course}</span>
          <button className="btn" onClick={() => decide(r.id, "approved")}>Approve</button>
          <button className="btn-outline" onClick={() => decide(r.id, "rejected")}>Reject</button>
        </div>
      ))}
      <p role="status">{msg}</p>
    </section>
  );
}
