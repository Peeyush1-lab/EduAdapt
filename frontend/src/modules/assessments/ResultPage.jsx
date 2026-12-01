import { Link, useParams } from "react-router-dom";
import useFetch from "../../hooks/useFetch";
import { BarChart } from "../../components/Charts";
import { Alert, Badge, Card, Spinner, Stat } from "../../components/UI";

export default function ResultPage() {
  const { attemptId } = useParams();
  const { data: r, loading, error } = useFetch(`/results/${attemptId}`);
  if (loading) return <Spinner />;
  if (error) return <Alert>{error}</Alert>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">{r.assessment_title} — Result</h1>
        <Link to="/learning" className="text-sm font-medium text-brand-600">See revision plan →</Link>
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Score" value={`${r.score} / ${r.total_marks}`} />
        <Stat label="Percentage" value={`${r.percentage.toFixed(1)}%`} />
        <Stat label="Correct" value={`${r.responses.filter((x) => x.is_correct).length} / ${r.responses.length}`} />
      </div>
      <Card title="Topic-wise performance">
        <BarChart labels={r.topic_breakdown.map((t) => t.topic_name)} values={r.topic_breakdown.map((t) => t.accuracy)} title="Accuracy by topic" />
      </Card>
      <Card title="Question review">
        <ul className="space-y-4">
          {r.responses.map((x, i) => (
            <li key={x.question_id} className={`rounded-lg border p-4 ${x.is_correct ? "border-emerald-200 bg-emerald-50/50" : "border-red-200 bg-red-50/50"}`}>
              <div className="mb-1 flex items-center gap-2"><span className="text-sm text-slate-500">Q{i + 1}</span><Badge color={x.is_correct ? "green" : "red"}>{x.is_correct ? "Correct" : x.selected_option_id ? "Incorrect" : "Skipped"}</Badge>{x.topic_name && <Badge color="blue">{x.topic_name}</Badge>}</div>
              <p className="font-medium">{x.question_text}</p>
              {x.explanation && <p className="mt-2 text-sm text-slate-600">{x.explanation}</p>}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
