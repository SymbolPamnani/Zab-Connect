import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import { api, loggedIn, logout } from "./api";
import { Booking, Consultations, Discussions } from "./panels";
import { Assignments } from "./assignments";
import { Calendar, Notifications } from "./calendar";
import { Meetings } from "./meetings";
import { Lectures } from "./lectures";
import { Directory, AccessRequests } from "./access";
import { MyCourses } from "./courses";
import { Hours, Profile } from "./hours";
import { Accounts, Activity } from "./admin";
import "./index.css";

function SignIn() {
  const [join, setJoin] = useState(false);
  const [msg, setMsg] = useState("");
  async function submit(e) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    try {
      if (join) return setMsg((await api("register/", { email: f.username, password: f.password })).detail);
      const t = await api("login/", f);
      sessionStorage.setItem("access", t.access);
      sessionStorage.setItem("refresh", t.refresh);
      location.reload();
    } catch (err) { setMsg(err.message); }
  }
  return (
    <div className="min-h-screen flex flex-wrap">
      <div className="flex-1 basis-96 bg-zab text-white p-12 flex flex-col justify-center">
        <h1 className="text-6xl font-bold">ZabConnect</h1>
        <p className="text-xl mt-4">Courses, live classes and teacher consultations for SZABIST.</p>
      </div>
      <form onSubmit={submit} className="flex-1 basis-96 flex flex-col gap-4 justify-center max-w-md mx-auto p-8">
        <img src="/logo.jpg" alt="SZABIST logo" className="w-52 self-center" />
        <input name="username" className="input" required placeholder="1234123@lrk.szabist.edu.pk" />
        <input name="password" type="password" className="input" required placeholder="Password" />
        <button className="btn">{join ? "Request account" : "Sign in"}</button>
        <button type="button" className="text-zab" onClick={() => { setJoin(!join); setMsg(""); }}>{join ? "Back to sign in" : "Request an account"}</button>
        <p role="status">{msg}</p>
      </form>
    </div>
  );
}

const PAGES = {
  student: [["home", "Home"], ["teachers", "Teachers"], ["consultations", "Consultations"], ["live", "Live classes"], ["lectures", "Lectures"], ["assignments", "Assignments"], ["discussions", "Discussions"], ["profile", "Profile"]],
  teacher: [["home", "Home"], ["courses", "My courses"], ["requests", "Requests"], ["live", "Live classes"], ["lectures", "Lectures"], ["assignments", "Assignments"], ["discussions", "Discussions"], ["profile", "Profile"]],
  admin: [["home", "Admin"], ["accounts", "Accounts"], ["activity", "Activity"], ["live", "Live classes"], ["lectures", "Lectures"]],
};

function Page({ id, me }) {
  const r = me.role;
  if (id === "teachers") return <Directory />;
  if (id === "courses") return <MyCourses />;
  if (id === "profile") return <Profile role={r} />;
  if (id === "accounts") return <Accounts />;
  if (id === "activity") return <Activity />;
  if (id === "consultations") return <><Booking /><Consultations role={r} /></>;
  if (id === "requests") return <><Consultations role={r} /><Hours /><AccessRequests /></>;
  if (id === "live") return <Meetings role={r} />;
  if (id === "lectures") return <Lectures role={r} />;
  if (id === "assignments") return <Assignments role={r} />;
  if (id === "discussions") return <Discussions role={r} />;
  if (r === "admin") return (
    <section className="card">
      <h2 className="title">Administration</h2>
      <p className="mb-3">Manage accounts, courses, bookings and the activity log.</p>
      <a className="btn inline-block" href="http://127.0.0.1:8000/admin/">Open admin panel</a>
    </section>
  );
  return <><h1 className="text-2xl font-bold text-zab">Welcome, {me.name}</h1><Calendar /></>;
}

function App() {
  const [me, setMe] = useState(null);
  const [error, setError] = useState("");
  const [page, setPage] = useState(location.hash.slice(1) || "home");
  useEffect(() => { if (loggedIn()) api("me/").then(setMe).catch((e) => setError(e.message)); }, []);
  useEffect(() => {
    const go = () => { setPage(location.hash.slice(1) || "home"); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", go);
    return () => window.removeEventListener("hashchange", go);
  }, []);
  if (!loggedIn()) return <SignIn />;
  if (!me) return <p className="p-8">{error || "Loading…"} <button className="text-zab" onClick={logout}>Sign out</button></p>;
  const pages = PAGES[me.role];
  const current = pages.some((p) => p[0] === page) ? page : "home";
  return (
    <>
      <header className="bg-zab text-white flex flex-wrap items-center gap-3 px-6 py-3">
        <img src="/logo.jpg" alt="SZABIST logo" className="h-12 bg-white rounded p-1" />
        <b className="text-2xl mr-auto">ZabConnect</b>
        <Notifications />
        <span>{me.name} ({me.role})</span>
        <button className="underline cursor-pointer" onClick={logout}>Sign out</button>
      </header>
      <nav className="flex flex-wrap gap-1 px-6 border-b border-blue-100 bg-white sticky top-0 z-10">
        {pages.map(([id, label]) => (
          <a key={id} href={`#${id}`} className={`px-4 py-3 font-semibold border-b-4 ${current === id ? "border-zab text-zab" : "border-transparent text-slate-600"}`}>{label}</a>
        ))}
      </nav>
      <main className="p-6 max-w-5xl mx-auto flex flex-col gap-6">
        <Page id={current} me={me} />
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
