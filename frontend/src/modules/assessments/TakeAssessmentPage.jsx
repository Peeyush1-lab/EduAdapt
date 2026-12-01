import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api, { errorMessage } from "../../services/api";
import useFetch from "../../hooks/useFetch";
import { Alert, Badge, Button, Card, Spinner, statusColor } from "../../components/UI";

export default function TakeAssessmentPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: a, loading, error } = useFetch(`/assessments/${id}`);
  const [answers, setAnswers] = useState({});
  const [secondsLeft, setSecondsLeft] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [err, setErr] = useState("");
  const submitted = useRef(false);

  const submit = async () => {
    if (submitted.current) return;
    submitted.current = true;
    setSubmitting(true); setErr("");
    try {
      const responses = a.questions.map((q) => ({ question_id: q.id, selected_option_id: answers[q.id] ?? null }));
      const { data } = await api.post(`/assessments/${id}/submit`, { responses });
      navigate(`/results/${data.attempt_id}`, { replace: true });
    } catch (e) {
      submitted.current = false;
      setErr(errorMessage(e));
      setSubmitting(false);
    }
  };

  useEffect(() => { if (a) setSecondsLeft(a.duration_minutes * 60); }, [a]);
  useEffect(() => {
    if (secondsLeft === null) return;
    if (secondsLeft <= 0) { submit(); return; }
    const t = setTimeout(() => setSecondsLeft((s) => s - 1), 1000);
    return () => clearTimeout(t);
  }, [secondsLeft]); // eslint-disable-line

  if (loading) return <Spinner />;
  if (error) return <Alert>{error}</Alert>;

  const answered = Object.keys(answers).length;
  const mm = String(Math.floor((secondsLeft ?? 0) / 60)).padStart(2, "0");
  const ss = String((secondsLeft ?? 0) % 60).padStart(2, "0");

  return (
    <div className="space-y-4">
      <div className="sticky top-0 z-10 flex items-center justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div><h1 className="font-semibold">{a.title}</h1><p className="text-xs text-slate-500">{answered}/{a.questions.length} answered</p></div>
        <div className={`rounded-lg px-3 py-1.5 font-mono text-lg ${secondsLeft < 60 ? "bg-red-50 text-red-600" : "bg-slate-100"}`}>{mm}:{ss}</div>
      </div>
      <Alert>{err}</Alert>
      {a.questions.map((q, i) => (
        <Card key={q.id}>
          <div className="mb-2 flex items-center gap-2"><span className="text-sm text-slate-500">Question {i + 1}</span><Badge color={statusColor(q.difficulty)}>{q.difficulty}</Badge></div>
          <p className="mb-3 font-medium">{q.text}</p>
          <div className="space-y-2">
            {q.options.map((o) => (
              <label key={o.id} className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 text-sm font-normal ${answers[q.id] === o.id ? "border-brand-500 bg-brand-50" : "border-slate-200 hover:bg-slate-50"}`}>
                <input type="radio" name={`q${q.id}`} checked={answers[q.id] === o.id} onChange={() => setAnswers({ ...answers, [q.id]: o.id })} />
                {o.text}
              </label>
            ))}
          </div>
        </Card>
      ))}
      <div className="flex justify-end">
        <Button disabled={submitting} onClick={() => {
          if (answered < a.questions.length && !window.confirm(`${a.questions.length - answered} question(s) unanswered. Submit anyway?`)) return;
          submit();
        }}>{submitting ? "Submitting…" : "Submit assessment"}</Button>
      </div>
    </div>
  );
}
