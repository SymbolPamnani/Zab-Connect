import { useEffect, useState } from "react";
import { api } from "./api";

const day = (d) => new Date(d).toLocaleDateString("en-CA", { timeZone: "Asia/Karachi" });

export function Calendar() {
  const [items, setItems] = useState([]);
  const [view, setView] = useState("month");
  const [date, setDate] = useState(day(Date.now()));
  const [msg, setMsg] = useState("");
  useEffect(() => { api("calendar/").then(setItems).catch((e) => setMsg(e.message)); }, []);
  function inView(start) {
    const d = day(start);
    if (view === "day") return d === date;
    if (view === "month") return d.slice(0, 7) === date.slice(0, 7);
    const diff = (new Date(d) - new Date(date)) / 86400000;
    return diff >= 0 && diff < 7;
  }
  const shown = items.filter((i) => inView(i.start));
  return (
    <section className="card flex flex-col gap-3">
      <h2 className="title">Calendar</h2>
      <div className="flex flex-wrap gap-2">
        {["day", "week", "month"].map((v) => <button key={v} className={v === view ? "btn capitalize" : "border border-zab text-zab rounded-md px-4 py-2 capitalize"} onClick={() => setView(v)}>{v}</button>)}
        <input type="date" className="input !w-44" value={date} onChange={(e) => e.target.value && setDate(e.target.value)} />
      </div>
      {!shown.length && <p>Nothing scheduled.</p>}
      {shown.map((i, n) => <p key={n} className="border-t border-blue-100 pt-2"><b>{new Date(i.start).toLocaleString("en-PK", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Karachi" })}</b> · {i.title}</p>)}
      <p role="status">{msg}</p>
    </section>
  );
}

export function Notifications() {
  const [data, setData] = useState({ unread: 0, items: [] });
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const load = () => api("notifications/").then(setData).catch(() => {});
    load();
    const timer = setInterval(load, 30000);
    return () => clearInterval(timer);
  }, []);
  return (
    <div className="relative">
      <button className="underline cursor-pointer" onClick={() => setOpen(!open)}>Notifications ({data.unread})</button>
      {open && (
        <div className="absolute right-0 top-8 z-10 w-72 bg-white text-slate-900 border border-blue-100 rounded-lg shadow-lg p-3">
          {!data.items.length && <p>No notifications.</p>}
          {data.items.map((n) => <p key={n.id} className={`py-1 ${n.read ? "" : "font-bold"}`}>{n.text}</p>)}
          {data.unread > 0 && <button className="text-zab underline" onClick={() => api("notifications/", {}).then(setData).catch(() => {})}>Mark all as read</button>}
        </div>
      )}
    </div>
  );
}
