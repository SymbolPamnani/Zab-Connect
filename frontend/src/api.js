const store = sessionStorage;
export const loggedIn = () => !!store.getItem("access");
export const logout = () => { store.clear(); location.reload(); };

export async function api(path, body, retry = true) {
  const file = body instanceof FormData;
  const headers = file ? {} : { "Content-Type": "application/json" };
  const token = store.getItem("access");
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`/api/${path}`, { method: body ? "POST" : "GET", headers, body: file ? body : body && JSON.stringify(body) });
  if (res.status === 401 && token && retry) {
    const r = await fetch("/api/refresh/", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh: store.getItem("refresh") }) });
    if (!r.ok) return logout();
    store.setItem("access", (await r.json()).access);
    return api(path, body, false);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (error ${res.status}). Check the Django terminal.`);
  return data;
}

export async function download(id, name) {
  await api("me/");
  const res = await fetch(`/api/submissions/${id}/file/`, { headers: { Authorization: `Bearer ${store.getItem("access")}` } });
  if (!res.ok) throw new Error("Could not download the file.");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await res.blob());
  link.download = name;
  link.click();
  URL.revokeObjectURL(link.href);
}
