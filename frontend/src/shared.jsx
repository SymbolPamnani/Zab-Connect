import { useState } from "react";

export function Body({ item, canEdit, canDelete, onEdit, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(item.body);
  if (editing) {
    return (
      <div className="flex flex-col gap-2 my-1">
        <textarea className="input" value={text} onChange={(e) => setText(e.target.value)} />
        <div className="flex gap-2">
          <button className="btn disabled:bg-slate-300" disabled={!text.trim()} onClick={async () => { await onEdit(text); setEditing(false); }}>Save</button>
          <button className="btn-outline" onClick={() => { setEditing(false); setText(item.body); }}>Cancel</button>
        </div>
      </div>
    );
  }
  return (
    <>
      <p>{item.body}</p>
      {(canEdit || canDelete) && (
        <span className="text-sm">
          {canEdit && <button className="text-zab underline mr-3" onClick={() => setEditing(true)}>Edit</button>}
          {canDelete && <button className="text-zab underline" onClick={() => window.confirm("Delete this? This cannot be undone.") && onDelete()}>Delete</button>}
        </span>
      )}
    </>
  );
}
