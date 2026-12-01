import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../../services/api";
import useFetch from "../../hooks/useFetch";
import { Alert, Badge, Button, Card, Empty, Spinner, statusColor } from "../../components/UI";

export default function DocumentsPage() {
  const { data: docs, loading, error, reload } = useFetch("/documents");
  const [msg, setMsg] = useState({ type: "", text: "" });
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef();

  const upload = async (e) => {
    e.preventDefault();
    const file = fileRef.current.files[0];
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    setUploading(true); setMsg({ type: "", text: "" });
    try {
      const { data } = await api.post("/documents/upload", body);
      setMsg(data.status === "processed"
        ? { type: "ok", text: `"${data.filename}" processed — ${data.topics.length} topics identified.` }
        : { type: "error", text: `Processing failed: ${data.error_message}` });
      fileRef.current.value = "";
      reload();
    } catch (err) { setMsg({ type: "error", text: errorMessage(err) }); }
    finally { setUploading(false); }
  };

  const remove = async (id) => {
    if (!window.confirm("Delete this document and its chunks?")) return;
    try { await api.delete(`/documents/${id}`); reload(); } catch (err) { setMsg({ type: "error", text: errorMessage(err) }); }
  };

  return (
    <div className="space-y-6">
      <Card title="Upload study material">
        <form onSubmit={upload} className="flex flex-wrap items-end gap-3">
          <div className="min-w-[240px] flex-1">
            <label>PDF or DOCX (max 10 MB)</label>
            <input ref={fileRef} type="file" accept=".pdf,.docx" required />
          </div>
          <Button type="submit" disabled={uploading}>{uploading ? "Processing…" : "Upload & process"}</Button>
        </form>
        <div className="mt-3"><Alert type={msg.type === "ok" ? "ok" : "error"}>{msg.text}</Alert></div>
      </Card>

      <Card title="Your documents">
        {loading ? <Spinner /> : error ? <Alert>{error}</Alert> : !docs.length ? <Empty>No documents yet. Upload one to get started.</Empty> : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr><th className="py-2">File</th><th>Status</th><th>Topics</th><th>Uploaded</th><th /></tr>
              </thead>
              <tbody>
                {docs.map((d) => (
                  <tr key={d.id} className="border-b border-slate-100">
                    <td className="py-3 font-medium">{d.filename}<div className="text-xs font-normal text-slate-400">{(d.size_bytes / 1024).toFixed(0)} KB · {d.file_type.toUpperCase()}</div></td>
                    <td><Badge color={statusColor(d.status)}>{d.status}</Badge>{d.error_message && <div className="mt-1 max-w-xs text-xs text-red-600">{d.error_message}</div>}</td>
                    <td className="max-w-sm text-slate-600">{d.topics.slice(0, 4).map((t) => t.name).join(", ")}{d.topics.length > 4 && ` +${d.topics.length - 4}`}</td>
                    <td className="text-slate-500">{new Date(d.created_at).toLocaleDateString()}</td>
                    <td className="space-x-2 whitespace-nowrap text-right">
                      {d.status === "processed" && <Link to={`/questions?document=${d.id}`} className="text-sm font-medium text-brand-600">Generate questions</Link>}
                      <Button variant="secondary" className="!px-2 !py-1" onClick={() => remove(d.id)}>Delete</Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
