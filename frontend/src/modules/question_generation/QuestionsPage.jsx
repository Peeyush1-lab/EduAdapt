import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../../services/api";
import useFetch from "../../hooks/useFetch";
import { Alert, Badge, Button, Card, Empty, Field, Spinner, statusColor } from "../../components/UI";

function QuestionEditor({ q, onSave, onCancel }) {
  const [text, setText] = useState(q.text);
  const [explanation, setExplanation] = useState(q.explanation);
  const [difficulty, setDifficulty] = useState(q.difficulty);
  const [options, setOptions] = useState(q.options.map((o) => ({ text: o.text, is_correct: o.is_correct })));

  const setCorrect = (i) => setOptions(options.map((o, idx) => ({ ...o, is_correct: idx === i })));
  return (
    <div className="space-y-3">
      <Field label="Question"><textarea rows={2} value={text} onChange={(e) => setText(e.target.value)} /></Field>
      {options.map((o, i) => (
        <div key={i} className="flex items-center gap-2">
          <input type="radio" name={`c${q.id}`} checked={o.is_correct} onChange={() => setCorrect(i)} title="Correct answer" />
          <input value={o.text} onChange={(e) => setOptions(options.map((x, j) => (j === i ? { ...x, text: e.target.value } : x)))} />
        </div>
      ))}
      <Field label="Explanation"><textarea rows={2} value={explanation} onChange={(e) => setExplanation(e.target.value)} /></Field>
      <Field label="Difficulty">
        <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
        </select>
      </Field>
      <div className="flex gap-2">
        <Button onClick={() => onSave({ text, explanation, difficulty, options })}>Save</Button>
        <Button variant="secondary" onClick={onCancel}>Cancel</Button>
      </div>
    </div>
  );
}

export default function QuestionsPage() {
  const [params] = useSearchParams();
  const { data: docs } = useFetch("/documents");
  const [filter, setFilter] = useState("pending");
  const { data: questions, loading, error, reload } = useFetch("/questions", filter ? { status: filter } : {});
  const [gen, setGen] = useState({ document_id: params.get("document") || "", num_questions: 5, difficulty: "medium", topic_id: "" });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState({ type: "", text: "" });
  const [editing, setEditing] = useState(null);

  const doc = docs?.find((d) => String(d.id) === String(gen.document_id));
  useEffect(() => {
    if (!gen.document_id && docs?.length) setGen((g) => ({ ...g, document_id: docs.find((d) => d.status === "processed")?.id || "" }));
  }, [docs]); // eslint-disable-line

  const generate = async (e) => {
    e.preventDefault();
    setBusy(true); setMsg({ type: "", text: "" });
    try {
      const { data } = await api.post("/questions/generate", {
        document_id: Number(gen.document_id), num_questions: Number(gen.num_questions),
        difficulty: gen.difficulty, topic_id: gen.topic_id ? Number(gen.topic_id) : null,
      });
      setMsg({ type: "ok", text: `${data.length} questions generated and waiting for review.` });
      setFilter("pending");
      reload();
    } catch (err) { setMsg({ type: "error", text: errorMessage(err) }); }
    finally { setBusy(false); }
  };

  const act = async (fn) => {
    try { await fn(); reload(); } catch (err) { setMsg({ type: "error", text: errorMessage(err) }); }
  };

  return (
    <div className="space-y-6">
      <Card title="Generate questions with AI">
        <form onSubmit={generate} className="grid gap-3 md:grid-cols-5">
          <div className="md:col-span-2">
            <Field label="Document">
              <select required value={gen.document_id} onChange={(e) => setGen({ ...gen, document_id: e.target.value, topic_id: "" })}>
                <option value="">Select…</option>
                {docs?.filter((d) => d.status === "processed").map((d) => <option key={d.id} value={d.id}>{d.filename}</option>)}
              </select>
            </Field>
          </div>
          <Field label="Topic (optional)">
            <select value={gen.topic_id} onChange={(e) => setGen({ ...gen, topic_id: e.target.value })}>
              <option value="">All topics</option>
              {doc?.topics.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
          </Field>
          <Field label="Difficulty">
            <select value={gen.difficulty} onChange={(e) => setGen({ ...gen, difficulty: e.target.value })}>
              <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
            </select>
          </Field>
          <Field label="Count"><input type="number" min={1} max={30} value={gen.num_questions} onChange={(e) => setGen({ ...gen, num_questions: e.target.value })} /></Field>
          <div className="md:col-span-5"><Button type="submit" disabled={busy || !gen.document_id}>{busy ? "Generating…" : "Generate"}</Button></div>
        </form>
        <div className="mt-3"><Alert type={msg.type === "ok" ? "ok" : "error"}>{msg.text}</Alert></div>
      </Card>

      <Card title="Review questions" action={
        <div className="flex gap-1">
          {["pending", "approved", "rejected", ""].map((s) => (
            <button key={s || "all"} onClick={() => setFilter(s)}
              className={`rounded-lg px-3 py-1 text-sm ${filter === s ? "bg-brand-50 font-medium text-brand-700" : "text-slate-600 hover:bg-slate-100"}`}>
              {s ? s[0].toUpperCase() + s.slice(1) : "All"}
            </button>
          ))}
        </div>}>
        {loading ? <Spinner /> : error ? <Alert>{error}</Alert> : !questions.length ? <Empty>No questions in this view.</Empty> : (
          <ul className="space-y-4">
            {questions.map((q) => (
              <li key={q.id} className="rounded-lg border border-slate-200 p-4">
                {editing === q.id ? (
                  <QuestionEditor q={q} onCancel={() => setEditing(null)}
                    onSave={(body) => act(async () => { await api.put(`/questions/${q.id}`, body); setEditing(null); })} />
                ) : (
                  <>
                    <div className="mb-2 flex flex-wrap items-center gap-2">
                      <Badge color={statusColor(q.status)}>{q.status}</Badge>
                      <Badge color={statusColor(q.difficulty)}>{q.difficulty}</Badge>
                      {q.topic_name && <Badge color="blue">{q.topic_name}</Badge>}
                      {q.duplicate_of && <Badge color="amber">Similar to #{q.duplicate_of} ({Math.round(q.similarity * 100)}%)</Badge>}
                    </div>
                    <p className="font-medium">{q.text}</p>
                    <ul className="mt-2 space-y-1 text-sm">
                      {q.options.map((o) => (
                        <li key={o.id} className={o.is_correct ? "font-medium text-emerald-700" : "text-slate-600"}>
                          {String.fromCharCode(65 + o.position)}. {o.text} {o.is_correct && "✓"}
                        </li>
                      ))}
                    </ul>
                    {q.explanation && <p className="mt-2 text-xs text-slate-500">Explanation: {q.explanation}</p>}
                    <div className="mt-3 flex gap-2">
                      {q.status !== "approved" && <Button variant="success" className="!py-1" onClick={() => act(() => api.post(`/questions/${q.id}/approve`))}>Approve</Button>}
                      {q.status !== "rejected" && <Button variant="danger" className="!py-1" onClick={() => act(() => api.post(`/questions/${q.id}/reject`))}>Reject</Button>}
                      <Button variant="secondary" className="!py-1" onClick={() => setEditing(q.id)}>Edit</Button>
                    </div>
                  </>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
