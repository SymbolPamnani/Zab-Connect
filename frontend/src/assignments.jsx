import { useEffect, useState } from "react";
import { api, download } from "./api";

export function Assignments({ role }) {
  const [rows, setRows] = useState([]);
  const [courses, setCourses] = useState([]);
  const [msg, setMsg] = useState("");
  const fail = (e) => setMsg(e.message);
  const load = () => api("assignments/").then(setRows).catch(fail);
  useEffect(() => { load(); api("courses/").then(setCourses).catch(fail); }, []);
  const send = (path, ok, isFile) => async (e) => {
    e.preventDefault();
    const form = e.target;
    const data = new FormData(form);
    try {
      await api(path, isFile ? data : Object.fromEntries(data));
      form.reset(); setMsg(ok); load();
    } catch (err) { fail(err); }
  };
  const unsubmit = (sid) => api(`submissions/${sid}/unsubmit/`, {}).then(() => { setMsg("Submission withdrawn. You can upload a new file."); load(); }).catch(fail);
  return (
    <section className="card flex flex-col gap-3">
      <h2 className="title">Assignments</h2>
      <p role="status">{msg}</p>
      {role === "teacher" && (
        <form onSubmit={send("assignments/", "Assignment created.")} className="flex flex-col gap-2">
          <select name="course" className="input">{courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}</select>
          <input name="title" className="input" placeholder="Title" required />
          <textarea name="instructions" className="input" placeholder="Instructions" required />
          <input name="due" type="datetime-local" className="input" required />
          <button className="btn self-start">Create assignment</button>
        </form>
      )}
      {!rows.length && <p>No assignments yet.</p>}
      {rows.map((a) => {
        const mine = a.submissions[0];
        const pastDue = new Date(a.due) < new Date();
        return (
          <div key={a.id} className="border-t border-blue-100 pt-3">
            <b>{a.title}</b> · {a.course}
            <p>{a.instructions}</p>
            <p>Due {new Date(a.due).toLocaleString("en-PK", { timeZone: "Asia/Karachi" })}</p>
            {role === "teacher" && a.submissions.map((s) => (
              <div key={s.id} className="ml-4 my-2">
                <button className="text-zab underline" onClick={() => download(s.id, s.file).catch(fail)}>{s.file}</button> {s.student} {s.late && "(late)"} {s.grade && `Grade: ${s.grade}. ${s.feedback}`}
                <form onSubmit={send(`submissions/${s.id}/grade/`, "Grade saved.")} className="flex flex-wrap gap-2 mt-1">
                  <input name="grade" className="input !w-24" placeholder="Grade" required />
                  <input name="feedback" className="input !w-56" placeholder="Feedback" />
                  <button className="btn">Save</button>
                </form>
              </div>
            ))}
            {role === "student" && mine && (
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <b className="text-green-700">{mine.grade ? "Graded" : "Submitted"}{mine.late && " (late)"}</b>
                <button className="text-zab underline" onClick={() => download(mine.id, mine.file).catch(fail)}>{mine.file}</button>
                {mine.grade && <span>Grade: {mine.grade}. {mine.feedback}</span>}
                {mine.can_unsubmit && <button className="btn-outline" onClick={() => unsubmit(mine.id)}>Unsubmit</button>}
              </div>
            )}
            {role === "student" && !mine && (
              <form onSubmit={send(`assignments/${a.id}/submit/`, "Work submitted.", true)} className="flex flex-wrap items-center gap-2 mt-2">
                <span className="font-semibold">{pastDue ? "Missing (deadline passed, late work is marked late)" : "Not submitted"}</span>
                <input type="file" name="file" required />
                <button className="btn">Submit</button>
              </form>
            )}
          </div>
        );
      })}
    </section>
  );
}
