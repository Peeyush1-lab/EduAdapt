import { Link } from "react-router-dom";
import useFetch from "../../hooks/useFetch";
import { useAuth } from "../../hooks/useAuth";
import { BarChart, LineChart } from "../../components/Charts";
import { Alert, Badge, Card, Empty, LinkButton, Spinner, Stat, statusColor } from "../../components/UI";

function TeacherDashboard() {
  const { data: o, loading, error } = useFetch("/analytics/overview");
  const { data: topics } = useFetch("/analytics/topics");
  const { data: asm } = useFetch("/analytics/assessments");
  if (loading) return <Spinner />;
  if (error) return <Alert>{error}</Alert>;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Documents" value={o.documents} />
        <Stat label="Questions generated" value={o.questions_generated} hint={`${o.approved_questions} approved`} />
        <Stat label="Pending approvals" value={o.pending_approvals} />
        <Stat label="Assessments" value={o.assessments} />
        <Stat label="Attempts" value={o.attempts} />
        <Stat label="Average score" value={`${o.average_score}%`} />
        <Stat label="Students attempted" value={o.students_attempted} />
      </div>
      {o.pending_approvals > 0 && (
        <div className="flex items-center justify-between rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm">
          <span>{o.pending_approvals} generated question(s) are waiting for your review.</span>
          <LinkButton to="/questions">Review now</LinkButton>
        </div>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Topic performance (class)">
          {!topics?.length ? <Empty>No attempts yet.</Empty> : <BarChart labels={topics.map((t) => t.topic_name)} values={topics.map((t) => t.accuracy)} title="Accuracy by topic" color="#0ea5e9" />}
        </Card>
        <Card title="Assessment averages">
          {!asm?.assessments.length ? <Empty>No attempts yet.</Empty> : <BarChart labels={asm.assessments.map((a) => a.title)} values={asm.assessments.map((a) => a.average)} title="Average score per assessment" />}
        </Card>
      </div>
      {asm?.students.length > 0 && (
        <Card title="Student overview (lowest average first)">
          <table className="w-full text-left text-sm">
            <thead className="border-b text-xs uppercase text-slate-500"><tr><th className="py-2">Student</th><th>Attempts</th><th>Average</th></tr></thead>
            <tbody>{asm.students.map((s) => (
              <tr key={s.student_id} className="border-b border-slate-100"><td className="py-2 font-medium">{s.student}</td><td>{s.attempts}</td><td><Badge color={s.average >= 80 ? "green" : s.average < 60 ? "red" : "amber"}>{s.average}%</Badge></td></tr>
            ))}</tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

function StudentDashboard() {
  const { data: o, loading, error } = useFetch("/analytics/overview");
  const { data: p } = useFetch("/analytics/progress");
  const { data: w } = useFetch("/learning/weak-topics");
  const { data: recs } = useFetch("/learning/recommendations");
  if (loading) return <Spinner />;
  if (error) return <Alert>{error}</Alert>;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Assigned" value={o.assigned} />
        <Stat label="Completed" value={o.completed} />
        <Stat label="Average score" value={`${o.average}%`} hint={`Best: ${o.best}%`} />
        <Stat label="Trend" value={o.trend.replace(/_/g, " ")} />
      </div>
      {o.assigned > 0 && (
        <div className="flex items-center justify-between rounded-xl border border-brand-100 bg-brand-50 p-4 text-sm">
          <span>You have {o.assigned} assessment(s) to complete.</span>
          <LinkButton to="/assessments">Go to assessments</LinkButton>
        </div>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Score history">
          {!p?.series.length ? <Empty>No completed assessments yet.</Empty> : <LineChart labels={p.series.map((s) => s.title)} values={p.series.map((s) => s.percentage)} title="Score by assessment" />}
        </Card>
        <Card title="Topic mastery">
          {!p?.topics.length ? <Empty>Complete an assessment to see topic mastery.</Empty> : <BarChart labels={p.topics.map((t) => t.topic_name)} values={p.topics.map((t) => t.accuracy)} title="Accuracy by topic" color="#10b981" />}
        </Card>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Focus areas" action={<Link to="/learning" className="text-sm font-medium text-brand-600">All →</Link>}>
          {w?.weak_topics.length ? <ul className="space-y-2 text-sm">{w.weak_topics.map((t) => <li key={t.topic_id} className="flex justify-between"><span>{t.topic_name}</span><Badge color="red">{t.accuracy.toFixed(0)}%</Badge></li>)}</ul> : <Empty>No weak topics.</Empty>}
        </Card>
        <Card title="Top recommendations">
          {recs?.length ? <ul className="space-y-2 text-sm">{recs.slice(0, 3).map((r) => <li key={r.id} className="rounded-lg border border-slate-200 p-3">{r.message} <Badge color={statusColor(r.recommended_difficulty)}>{r.recommended_difficulty}</Badge></li>)}</ul> : <Empty>Nothing yet.</Empty>}
        </Card>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Welcome, {user.full_name.split(" ")[0]}</h1>
      {user.role === "teacher" ? <TeacherDashboard /> : <StudentDashboard />}
    </div>
  );
}
