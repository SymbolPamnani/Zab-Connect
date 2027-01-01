import { useEffect, useState } from "react";
import { api } from "./api";

export function MyCourses() {
  const [rows, setRows] = useState([]);
  const [title, setTitle] = useState("");
  const [open, setOpen] = useState(null);
  const [msg, setMsg] = useState("");
  const fail = (e) => setMsg(e.message);
  const load = () => api("my-courses/").then(setRows).catch(fail);
  useEffect(() => { load(); }, []);
  async function create(e) {
    e.preventDefault();
    try { await api("courses/", { title }); setTitle(""); setMsg("Course created. Students can now request access to it."); load(); } catch (err) { fail(err); }
  }
  const remove = (course, s) => window.confirm(`Remove ${s.name} from ${course.title}?`) && api(`my-courses/${course.id}/remove/`, { student: s.id }).then(load).catch(fail);
  const rename = (c) => { const t = window.prompt("New course title", c.title); if (t && t.trim()) api(`my-courses/${c.id}/rename/`, { title: t }).then(load).catch(fail); };
  const del = (c) => window.confirm(`Delete ${c.title}? This cannot be undone.`) && api(`my-courses/${c.id}/delete/`, {}).then(load).catch(fail);
  return (
    <>
      <section className="card flex flex-col gap-3">
        <h2 className="title">Create a course</h2>
        <form onSubmit={create} className="flex flex-wrap gap-2">
          <input className="input !w-80" placeholder="Course title, for example Software Engineering" value={title} onChange={(e) => setTitle(e.target.value)} required />
          <button className="btn">Create course</button>
        </form>
        <p role="status">{msg}</p>
      </section>
      <section className="card">
        <h2 className="title">My courses</h2>
        {!rows.length && <p>You have no courses yet. Create one above.</p>}
        {rows.map((c) => (
          <div key={c.id} className="border-t border-blue-100 py-3">
            <div className="flex flex-wrap items-center gap-3">
              <b className="mr-auto">{c.title} · {c.students.length} enrolled</b>
              <button className="text-zab underline" onClick={() => rename(c)}>Rename</button>
              <button className="text-zab underline" onClick={() => del(c)}>Delete</button>
              <button className={open === c.id ? "btn" : "btn-outline"} onClick={() => setOpen(open === c.id ? null : c.id)}>{open === c.id ? "Hide students" : "View students"}</button>
            </div>
            {open === c.id && (
              <div className="mt-2">
                {!c.students.length && <p>No students enrolled yet. Approve access requests under Requests.</p>}
                {c.students.map((s) => (
                  <div key={s.id} className="flex flex-wrap items-center gap-3 py-1">
                    <span className="mr-auto">{s.name} <span className="text-slate-500">({s.email})</span></span>
                    <button className="text-zab underline" onClick={() => remove(c, s)}>Remove</button>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </section>
    </>
  );
}
