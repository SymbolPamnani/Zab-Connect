import { useEffect, useState } from "react";
import { api } from "./api";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export function Hours() {
  const [rows, setRows] = useState([]);
  const [msg, setMsg] = useState("");
  const fail = (e) => setMsg(e.message);
  const load = () => api("availability/").then(setRows).catch(fail);
  useEffect(() => { load(); }, []);
  async function add(e) {
    e.preventDefault();
    try { await api("availability/", Object.fromEntries(new FormData(e.target))); setMsg("Consultation hours added."); load(); } catch (err) { fail(err); }
  }
  const remove = (id) => api(`availability/${id}/delete/`, {}).then(load).catch(fail);
  return (
    <section className="card flex flex-col gap-3">
      <h2 className="title">My consultation hours</h2>
      <p>Students can book 30-minute slots inside these hours.</p>
      <form onSubmit={add} className="flex flex-wrap gap-2 items-center">
        <select name="weekday" className="input !w-44">{DAYS.map((d, i) => <option key={d} value={i}>{d}</option>)}</select>
        <input name="start" type="time" className="input !w-36" required />
        <span>to</span>
        <input name="end" type="time" className="input !w-36" required />
        <button className="btn">Add hours</button>
      </form>
      {!rows.length && <p>No hours set yet, so students cannot book you.</p>}
      {rows.map((r) => (
        <div key={r.id} className="flex flex-wrap items-center gap-3 border-t border-blue-100 pt-2">
          <span className="mr-auto">{r.day}, {r.start} to {r.end}</span>
          <button className="btn-outline" onClick={() => remove(r.id)}>Remove</button>
        </div>
      ))}
      <p role="status">{msg}</p>
    </section>
  );
}

export function Profile({ role }) {
  const [p, setP] = useState(null);
  const [msg, setMsg] = useState("");
  const [pmsg, setPmsg] = useState("");
  useEffect(() => { api("profile/").then(setP).catch((e) => setMsg(e.message)); }, []);
  async function save(e) {
    e.preventDefault();
    try { setP(await api("profile/", Object.fromEntries(new FormData(e.target)))); setMsg("Profile saved. Refresh the page to see your new name at the top."); } catch (err) { setMsg(err.message); }
  }
  async function password(e) {
    e.preventDefault();
    const form = e.target;
    try { await api("profile/password/", Object.fromEntries(new FormData(form))); form.reset(); setPmsg("Password changed."); } catch (err) { setPmsg(err.message); }
  }
  if (!p) return <p>{msg || "Loading…"}</p>;
  return (
    <>
      <section className="card">
        <h2 className="title">My profile</h2>
        <form onSubmit={save} className="flex flex-col gap-3 max-w-md">
          <p>Email: <b>{p.email}</b> (cannot be changed)</p>
          <input name="first_name" className="input" defaultValue={p.first_name} placeholder="First name" required />
          <input name="last_name" className="input" defaultValue={p.last_name} placeholder="Last name" />
          {role === "student" && <input name="section" className="input" defaultValue={p.section} placeholder="Class, for example BSCS7 B" />}
          <button className="btn self-start">Save profile</button>
          <p role="status">{msg}</p>
        </form>
      </section>
      <section className="card">
        <h2 className="title">Change password</h2>
        <form onSubmit={password} className="flex flex-col gap-3 max-w-md">
          <input name="current" type="password" className="input" placeholder="Current password" required />
          <input name="new" type="password" className="input" placeholder="New password (at least 8 characters)" required />
          <button className="btn self-start">Change password</button>
          <p role="status">{pmsg}</p>
        </form>
      </section>
    </>
  );
}
