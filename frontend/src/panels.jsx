import { useEffect, useState } from "react";
import { api } from "./api";
import { Body } from "./shared";

const when = (s) => new Date(s).toLocaleString("en-PK", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Karachi" });

export function Booking() {
  const [list, setList] = useState([]);
  const [id, setId] = useState(sessionStorage.getItem("pickTeacher") || "");
  const [date, setDate] = useState("");
  const [slots, setSlots] = useState([]);
  const [pick, setPick] = useState("");
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState("");
  const teacher = list.find((t) => String(t.id) === id);
  const load = () => id && date && api(`teachers/${id}/slots/?date=${date}`).then(setSlots).catch((e) => setMsg(e.message));
  useEffect(() => { sessionStorage.removeItem("pickTeacher"); api("teachers/").then(setList).catch((e) => setMsg(e.message)); }, []);
  useEffect(() => { setSlots([]); setPick(""); load(); }, [id, date]);
  async function send() {
    try {
      await api("consultations/", { teacher: id, start: pick, reason });
      setMsg("Request sent. The teacher will review it and you will get a notification.");
      setPick(""); setReason(""); load();
      window.dispatchEvent(new Event("booked"));
    } catch (e) { setMsg(e.message); }
  }
  return (
    <section className="card flex flex-col gap-3">
      <h2 className="title">Book a consultation</h2>
      <select className="input" value={id} onChange={(e) => setId(e.target.value)}>
        <option value="">Choose a teacher</option>
        {list.map((t) => <option key={t.id} value={t.id}>{t.name} ({[...new Set(t.subjects)].join(", ")})</option>)}
      </select>
      {teacher && <p className="text-sm">{teacher.days.length ? `Consultation hours: ${teacher.days.join(", ")}` : "This teacher has not set consultation hours yet."}</p>}
      <input type="date" className="input" value={date} onChange={(e) => setDate(e.target.value)} />
      <div className="flex flex-wrap gap-2">
        {slots.map((s) => (
          <button key={s.start} disabled={s.state === "busy"} onClick={() => setPick(s.start)}
            className={`rounded-md px-4 py-2 border border-zab disabled:bg-slate-200 disabled:border-slate-300 disabled:text-slate-500 ${pick === s.start ? "bg-zab text-white" : "bg-white text-zab"}`}>
            {s.start.slice(11, 16)} {s.state === "busy" ? "(busy)" : ""}
          </button>
        ))}
      </div>
      {id && date && !slots.length && <p>No slots on this date. Try one of the consultation hours above.</p>}
      <input className="input" placeholder="Reason for the consultation" value={reason} onChange={(e) => setReason(e.target.value)} />
      <button className="btn self-start disabled:bg-slate-300" disabled={!id || !pick || !reason.trim()} onClick={send}>Send consultation request</button>
      <p role="status">{msg}</p>
    </section>
  );
}

export function Consultations({ role }) {
  const [rows, setRows] = useState([]);
  const [msg, setMsg] = useState("");
  const load = () => api("consultations/").then(setRows).catch((e) => setMsg(e.message));
  useEffect(() => { load(); window.addEventListener("booked", load); return () => window.removeEventListener("booked", load); }, []);
  const decide = (id, status) => api(`consultations/${id}/decide/`, { status }).then(load).catch((e) => setMsg(e.message));
  return (
    <section className="card">
      <h2 className="title">{role === "teacher" ? "Consultation requests" : "My consultations"}</h2>
      {!rows.length && <p>None yet.</p>}
      {rows.map((c) => (
        <div key={c.id} className="border-t border-blue-100 py-3">
          <b>{role === "teacher" ? c.student : c.teacher}</b> · {when(c.start)} · {c.status}
          <p>{c.reason}</p>
          {["pending", "approved"].includes(c.status) && new Date(c.start) > new Date() && (
            <button className="btn-outline mt-2" onClick={() => window.confirm("Cancel this consultation?") && api(`consultations/${c.id}/cancel/`, {}).then(load).catch((e) => setMsg(e.message))}>Cancel consultation</button>
          )}
          {role === "teacher" && c.status === "pending" && (
            <div className="flex gap-2 mt-2">
              <button className="btn" onClick={() => decide(c.id, "approved")}>Approve</button>
              <button className="btn-outline" onClick={() => decide(c.id, "rejected")}>Reject</button>
            </div>
          )}
        </div>
      ))}
      <p role="status">{msg}</p>
    </section>
  );
}

export function Discussions({ role }) {
  const [courses, setCourses] = useState([]);
  const [id, setId] = useState("");
  const [posts, setPosts] = useState([]);
  const [to, setTo] = useState(null);
  const [text, setText] = useState("");
  const [msg, setMsg] = useState("");
  const fail = (e) => setMsg(e.message);
  const load = () => api(`courses/${id}/discussion/`).then(setPosts).catch(fail);
  useEffect(() => { api("courses/").then((c) => { setCourses(c); setId(c[0]?.id || ""); }).catch(fail); }, []);
  useEffect(() => { setPosts([]); setTo(null); if (id) load(); }, [id]);
  const send = () => api(`courses/${id}/discussion/`, { body: text, reply_to: to }).then(() => { setText(""); setTo(null); setMsg(""); load(); }).catch(fail);
  const edit = (pid, body) => api(`posts/${pid}/edit/`, { body }).then(load).catch(fail);
  const del = (pid) => api(`posts/${pid}/delete/`, {}).then(load).catch(fail);
  const props = (p) => ({ item: p, canEdit: p.mine, canDelete: p.mine || role === "teacher", onEdit: (b) => edit(p.id, b), onDelete: () => del(p.id) });
  return (
    <section className="card flex flex-col gap-3">
      <h2 className="title">Course discussions</h2>
      <select className="input" value={id} onChange={(e) => setId(e.target.value)}>
        {courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
      </select>
      {posts.map((p) => (
        <div key={p.id} className="border-t border-blue-100 pt-3">
          <b>{p.author}</b>
          <Body {...props(p)} />
          {p.replies.map((r) => <div key={r.id} className="ml-5 mt-2"><b>{r.author}:</b><Body {...props(r)} /></div>)}
          <button className="text-zab font-semibold cursor-pointer mt-1" onClick={() => setTo(p.id)}>Reply</button>
        </div>
      ))}
      {to && <p>Replying to a question <button className="text-zab underline" onClick={() => setTo(null)}>cancel</button></p>}
      {!courses.length && <p>You are not in any course yet. Request access from the Teachers page.</p>}
      <textarea className="input" placeholder={to ? "Your answer" : "Ask a question"} value={text} onChange={(e) => setText(e.target.value)} />
      <button className="btn self-start disabled:bg-slate-300" disabled={!id || !text.trim()} onClick={send}>{to ? "Send reply" : "Post question"}</button>
      <p role="status">{msg}</p>
    </section>
  );
}
