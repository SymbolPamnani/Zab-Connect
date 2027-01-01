import { useEffect, useState } from "react";
import { api } from "./api";

export function Accounts() {
  const [rows, setRows] = useState([]);
  const [msg, setMsg] = useState("");
  const fail = (e) => setMsg(e.message);
  const load = () => api("admin/users/").then(setRows).catch(fail);
  useEffect(() => { load(); }, []);
  const update = (id, body) => api(`admin/users/${id}/update/`, body).then(load).catch(fail);
  return (
    <section className="card">
      <h2 className="title">Accounts ({rows.length})</h2>
      <p>Approve new accounts and choose whether each person is a student or a teacher. Accounts waiting for approval are listed first.</p>
      <p role="status">{msg}</p>
      {rows.map((u) => (
        <div key={u.id} className="flex flex-wrap items-center gap-3 border-t border-blue-100 py-2">
          <span className="mr-auto"><b>{u.name}</b> <span className="text-slate-500">({u.email})</span>{!u.verified && <i> · email not verified</i>}</span>
          <select className="input !w-32" value={u.role} onChange={(e) => update(u.id, { role: e.target.value })}>
            <option value="student">Student</option>
            <option value="teacher">Teacher</option>
          </select>
          {u.active
            ? <button className="btn-outline" onClick={() => window.confirm(`Deactivate ${u.name}?`) && update(u.id, { active: false })}>Deactivate</button>
            : <button className="btn" onClick={() => update(u.id, { active: true })}>Approve</button>}
        </div>
      ))}
    </section>
  );
}

export function Activity() {
  const [rows, setRows] = useState([]);
  const [msg, setMsg] = useState("");
  useEffect(() => { api("admin/activity/").then(setRows).catch((e) => setMsg(e.message)); }, []);
  return (
    <section className="card">
      <h2 className="title">Recent activity</h2>
      <p role="status">{msg}</p>
      {rows.map((r, i) => (
        <p key={i} className="border-t border-blue-100 py-1">
          <span className="text-slate-500">{new Date(r.at).toLocaleString("en-PK", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Karachi" })}</span> · <b>{r.user}</b> · {r.action}
        </p>
      ))}
    </section>
  );
}
