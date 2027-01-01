import { useEffect, useState } from "react";
import { LiveKitRoom, VideoConference, useIsRecording } from "@livekit/components-react";
import "@livekit/components-styles";
import { api } from "./api";

function Banner() {
  return useIsRecording() ? <p className="bg-red-600 text-white text-center py-1">This class is being recorded.</p> : null;
}

function Room({ session, meeting, onLeave }) {
  const [msg, setMsg] = useState("");
  const act = (path, body) => api(`meetings/${meeting.id}/${path}/`, body).then(() => setMsg(path === "end" ? "Class ended." : "Done.")).catch((e) => setMsg(e.message));
  return (
    <div className="fixed inset-0 z-50 bg-white flex flex-col">
      <div className="bg-zab text-white p-2 flex flex-wrap gap-3 items-center">
        <b className="mr-auto">{meeting.title}</b>
        {session.observer && <span>Admin observer (hidden)</span>}
        {session.host && <>
          <button className="underline" onClick={() => act("record", { action: "start" })}>Start recording</button>
          <button className="underline" onClick={() => act("record", { action: "stop" })}>Stop recording</button>
          <button className="underline" onClick={() => act("end", {}).then(onLeave)}>End class for everyone</button>
        </>}
        <span role="status">{msg}</span>
        <button className="underline" onClick={onLeave}>Leave</button>
      </div>
      <LiveKitRoom data-lk-theme="default" className="flex-1" serverUrl={session.url} token={session.token} connect video={!session.observer} audio={!session.observer} onDisconnected={onLeave}>
        <Banner />
        <VideoConference />
      </LiveKitRoom>
    </div>
  );
}

export function Meetings({ role }) {
  const [rows, setRows] = useState([]);
  const [courses, setCourses] = useState([]);
  const [agree, setAgree] = useState(false);
  const [live, setLive] = useState(null);
  const [video, setVideo] = useState("");
  const [msg, setMsg] = useState("");
  const fail = (e) => setMsg(e.message);
  const load = () => api("meetings/").then(setRows).catch(fail);
  useEffect(() => { load(); if (role === "teacher") api("courses/").then(setCourses).catch(fail); }, []);
  async function join(m) {
    try { setLive({ meeting: m, session: await api(`meetings/${m.id}/join/`, { consent: agree }) }); setMsg(""); } catch (e) { fail(e); }
  }
  async function play(id) {
    try {
      await api("me/");
      const res = await fetch(`/api/recordings/${id}/file/`, { headers: { Authorization: `Bearer ${sessionStorage.getItem("access")}` } });
      if (!res.ok) throw new Error("Recording is not ready yet. Try again in a minute.");
      setVideo(URL.createObjectURL(await res.blob()));
    } catch (e) { fail(e); }
  }
  async function create(e) {
    e.preventDefault();
    try { await api("meetings/", Object.fromEntries(new FormData(e.target))); e.target.reset(); load(); } catch (err) { fail(err); }
  }
  if (live) return <Room {...live} onLeave={() => { setLive(null); load(); }} />;
  return (
    <section className="card flex flex-col gap-3">
      <h2 className="title">Live classes</h2>
      {role === "teacher" && (
        <form onSubmit={create} className="flex flex-wrap gap-2">
          <select name="course" className="input !w-48">{courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}</select>
          <input name="title" className="input !w-56" placeholder="Class title" required />
          <button className="btn">Start class</button>
        </form>
      )}
      {role !== "teacher" && <label className="flex gap-2"><input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} />{role === "admin" ? "I understand I am observing." : "I agree that this class may be recorded and monitored by the administration."}</label>}
      {!rows.length && <p>No classes yet.</p>}
      {rows.map((m) => (
        <div key={m.id} className="border-t border-blue-100 pt-3">
          <b>{m.title}</b> · {m.course} · {m.ended ? "ended" : "live"}
          {!m.ended && <button className="btn ml-3" onClick={() => join(m)}>Join</button>}
          {m.recordings.map((r, i) => r.stopped && <button key={r.id} className="text-zab underline ml-3" onClick={() => play(r.id)}>Watch recording {i + 1}</button>)}
        </div>
      ))}
      {video && <video src={video} controls className="w-full rounded" />}
      <p role="status">{msg}</p>
    </section>
  );
}
