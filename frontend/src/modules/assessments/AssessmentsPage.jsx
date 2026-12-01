import { useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../../services/api";
import useFetch from "../../hooks/useFetch";
import { useAuth } from "../../hooks/useAuth";
import { Alert, Badge, Button, Card, Empty, Field, LinkButton, Spinner, statusColor } from "../../components/UI";

function TeacherAssessments() {
  const { data: list, loading, error, reload } = useFetch("/assessments");
  const { data: approved } = useFetch("/questions", { status: "approved" });
  const { data: students } = useFetch("/auth/students");
  const [form, setForm] = useState({ title: "", description: "", duration_minutes: 30, marks_per_question: 1 });
  const [picked, setPicked] = useState([]);
  const [assignFor, setAssignFor] = useState(null);
  const [assignees, setAssignees] = useState([]);
  const [msg, setMsg] = useState({ type: "", text: "" });

  const toggle = (arr, setArr, id) => setArr(arr.includes(id) ? arr.filter((x) => x !== id) : [...arr, id]);

  const create = async (e) => {
    e.preventDefault();
    try {
      await api.post("/assessments", {
        ...form, duration_minutes: Number(form.duration_minutes), marks_per_question: Number(form.marks_per_question),
        question_ids: picked,
      });
      setMsg({ type: "ok", text: "Assessment created. Assign it to students below." });
      setForm({ title: "", description: "", duration_minutes: 30, marks_per_question: 1 });
      setPicked([]);
      reload();
    } catch (err) { setMsg({ type: "error", text: errorMessage(err) }); }
  };

  const assign = async () => {
    try {
      const { data } = await api.post(`/assessments/${assignFor}/assign`, { student_ids: assignees });
      setMsg({ type: "ok", text: `Assigned to ${data.assigned_student_ids.length} new student(s).` });
      setAssignFor(null); setAssignees([]);
    } catch (err) { setMsg({ type: "error", text: errorMessage(err) }); }
  };

  return (
    <div className="space-y-6">
      <Alert type={msg.type === "ok" ? "ok" : "error"}>{msg.text}</Alert>
      <Card title="Create assessment">
        <form onSubmit={create} className="space-y-4">
          <div className="grid gap-3 md:grid-cols-4">
            <div className="md:col-span-2"><Field label="Title"><input required minLength={2} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field></div>
            <Field label="Duration (minutes)"><input type="number" min={1} value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} /></Field>
            <Field label="Marks per question"><input type="number" min={0.5} step={0.5} value={form.marks_per_question} onChange={(e) => setForm({ ...form, marks_per_question: e.target.value })} /></Field>
          </div>
          <Field label="Description"><input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
          <div>
            <label>Select approved questions ({picked.length} selected)</label>
            {!approved?.length ? <Empty>No approved questions yet. Approve some on the Questions page.</Empty> : (
              <ul className="max-h-64 space-y-1 overflow-y-auto rounded-lg border border-slate-200 p-2">
                {approved.map((q) => (
                  <li key={q.id}>
                    <label className="flex cursor-pointer items-start gap-2 rounded p-1.5 hover:bg-slate-50">
                      <input type="checkbox" className="mt-1" checked={picked.includes(q.id)} onChange={() => toggle(picked, setPicked, q.id)} />
                      <span className="text-sm font-normal">{q.text} <Badge color={statusColor(q.difficulty)}>{q.difficulty}</Badge></span>
                    </label>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <Button type="submit" disabled={!picked.length}>Create assessment</Button>
        </form>
      </Card>

      <Card title="Your assessments">
        {loading ? <Spinner /> : error ? <Alert>{error}</Alert> : !list.length ? <Empty>No assessments yet.</Empty> : (
          <ul className="divide-y divide-slate-100">
            {list.map((a) => (
              <li key={a.id} className="py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-medium">{a.title}</p>
                    <p className="text-xs text-slate-500">{a.question_count} questions · {a.duration_minutes} min · {a.marks_per_question * a.question_count} marks</p>
                  </div>
                  <Button variant="secondary" onClick={() => { setAssignFor(assignFor === a.id ? null : a.id); setAssignees([]); }}>Assign to students</Button>
                </div>
                {assignFor === a.id && (
                  <div className="mt-3 rounded-lg bg-slate-50 p-3">
                    {!students?.length ? <p className="text-sm text-slate-500">No students have registered yet.</p> : (
                      <>
                        <div className="grid gap-1 sm:grid-cols-2">
                          {students.map((s) => (
                            <label key={s.id} className="flex items-center gap-2 text-sm font-normal">
                              <input type="checkbox" checked={assignees.includes(s.id)} onChange={() => toggle(assignees, setAssignees, s.id)} />
                              {s.full_name} <span className="text-slate-400">{s.email}</span>
                            </label>
                          ))}
                        </div>
                        <Button className="mt-3" disabled={!assignees.length} onClick={assign}>Assign ({assignees.length})</Button>
                      </>
                    )}
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

function StudentAssessments() {
  const { data: list, loading, error } = useFetch("/assessments");
  return (
    <Card title="My assessments">
      {loading ? <Spinner /> : error ? <Alert>{error}</Alert> : !list.length ? <Empty>Nothing assigned yet.</Empty> : (
        <ul className="divide-y divide-slate-100">
          {list.map((a) => (
            <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div>
                <p className="font-medium">{a.title} <Badge color={statusColor(a.status)}>{a.status}</Badge></p>
                <p className="text-xs text-slate-500">{a.question_count} questions · {a.duration_minutes} min</p>
              </div>
              {a.status === "completed"
                ? <LinkButton to={`/results/${a.attempt_id}`} variant="secondary">View result</LinkButton>
                : <LinkButton to={`/assessments/${a.id}/take`}>Start</LinkButton>}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

export default function AssessmentsPage() {
  const { user } = useAuth();
  return user.role === "teacher" ? <TeacherAssessments /> : <StudentAssessments />;
}
