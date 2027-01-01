import { useEffect, useState } from "react";
import { api } from "./api";
import { Body } from "./shared";

function Thread({ lecture, role }) {
  const [posts, setPosts] = useState([]);
  const [to, setTo] = useState(null);
  const [text, setText] = useState("");
  const [msg, setMsg] = useState("");
  const fail = (e) => setMsg(e.message);
  const load = () => api(`lectures/${lecture.id}/comments/`).then(setPosts).catch(fail);
  useEffect(() => { load(); }, []);
  const send = () => api(`lectures/${lecture.id}/comments/`, { body: text, reply_to: to }).then(() => { setText(""); setTo(null); setMsg(""); load(); }).catch(fail);
  const pin = (id) => api(`comments/${id}/moderate/`, { action: "pin" }).then(load).catch(fail);
  const edit = (id, body) => api(`lecture-comments/${id}/edit/`, { body }).then(load).catch(fail);
  const del = (id) => api(`lecture-comments/${id}/delete/`, {}).then(load).catch(fail);
  const props = (c) => ({ item: c, canEdit: c.mine, canDelete: c.mine || lecture.mine || role === "admin", onEdit: (b) => edit(c.id, b), onDelete: () => del(c.id) });
  return (
    <div className="mt-3 flex flex-col gap-2">
      {posts.map((p) => (
        <div key={p.id} className="border-t border-blue-100 pt-2">
          <b>{p.pinned && "📌 "}{p.author}</b>
          {lecture.mine && <button className="text-zab underline text-sm ml-3" onClick={() => pin(p.id)}>{p.pinned ? "Unpin" : "Pin"}</button>}
          <Body {...props(p)} />
          {p.replies.map((r) => <div key={r.id} className="ml-5 mt-1"><b>{r.author}:</b><Body {...props(r)} /></div>)}
          {role !== "admin" && <button className="text-zab font-semibold cursor-pointer" onClick={() => setTo(p.id)}>Reply</button>}
        </div>
      ))}
      {role !== "admin" && <>
        {to && <p>Replying to a question <button className="text-zab underline" onClick={() => setTo(null)}>cancel</button></p>}
        <textarea className="input" placeholder={to ? "Your answer" : "Ask a question"} value={text} onChange={(e) => setText(e.target.value)} />
        <button className="btn self-start disabled:bg-slate-300" disabled={!text.trim()} onClick={send}>{to ? "Send reply" : "Post question"}</button>
      </>}
      <p role="status">{msg}</p>
    </div>
  );
}

export function Lectures({ role }) {
  const [rows, setRows] = useState([]);
  const [courses, setCourses] = useState([]);
  const [watch, setWatch] = useState(null);
  const [src, setSrc] = useState("");
  const [msg, setMsg] = useState("");
  const fail = (e) => setMsg(e.message);
  const load = () => api("lectures/").then(setRows).catch(fail);
  useEffect(() => { load(); if (role === "teacher") api("courses/").then(setCourses).catch(fail); }, []);
  async function open(l) {
    try { setSrc((await api(`lectures/${l.id}/link/`)).url); setWatch(l.id); setMsg(""); } catch (e) { fail(e); }
  }
  async function upload(e) {
    e.preventDefault();
    const form = e.target;
    setMsg("Uploading…");
    try { await api("lectures/", new FormData(form)); form.reset(); setMsg("Lecture uploaded. Publish it when ready."); load(); } catch (err) { fail(err); }
  }
  const publish = (l) => api(`lectures/${l.id}/publish/`, { published: !l.published }).then(load).catch(fail);
  return (
    <section className="card flex flex-col gap-3 lg:col-span-2">
      <h2 className="title">Recorded lectures</h2>
      {role === "teacher" && (
        <form onSubmit={upload} className="flex flex-wrap gap-2">
          <select name="course" className="input !w-44">{courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}</select>
          <input name="number" type="number" min="1" className="input !w-24" placeholder="No." required />
          <input name="title" className="input !w-56" placeholder="Title" required />
          <input name="topic" className="input !w-44" placeholder="Topic" />
          <input name="description" className="input !w-64" placeholder="Description" />
          <input name="video" type="file" accept="video/mp4,video/webm" required />
          <button className="btn">Upload</button>
        </form>
      )}
      {!rows.length && <p>{role === "student" ? "No lectures yet. If a teacher's lectures are missing, request access to their course from the Teachers list." : "No lectures yet."}</p>}
      {rows.map((l) => (
        <div key={l.id} className="border-t border-blue-100 pt-3">
          <b>{l.course} · Lecture {l.number}: {l.title}</b> {l.topic && `· ${l.topic}`} {l.mine && (l.published ? "(published)" : "(draft)")}
          <p>{l.description}</p>
          <button className="btn mr-2" onClick={() => open(l)}>Watch</button>
          {l.mine && <button className="text-zab underline" onClick={() => publish(l)}>{l.published ? "Unpublish" : "Publish"}</button>}
          {watch === l.id && <><video src={src} controls className="w-full rounded mt-3" /><Thread lecture={l} role={role} /></>}
        </div>
      ))}
      <p role="status">{msg}</p>
    </section>
  );
}
