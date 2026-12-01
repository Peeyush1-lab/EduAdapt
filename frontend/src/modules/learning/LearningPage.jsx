import useFetch from "../../hooks/useFetch";
import { Alert, Badge, Card, Empty, Spinner, statusColor } from "../../components/UI";

export default function LearningPage() {
  const { data: weak, loading: l1, error: e1 } = useFetch("/learning/weak-topics");
  const { data: recs, loading: l2, error: e2 } = useFetch("/learning/recommendations");
  if (l1 || l2) return <Spinner />;
  if (e1 || e2) return <Alert>{e1 || e2}</Alert>;

  const topicList = (items, empty) => !items.length ? <Empty>{empty}</Empty> : (
    <ul className="space-y-2">
      {items.map((t) => (
        <li key={t.topic_id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-sm">
          <span className="font-medium">{t.topic_name}</span>
          <span className="text-slate-500">{t.correct}/{t.attempted} · <Badge color={statusColor(t.level)}>{t.accuracy.toFixed(0)}%</Badge></span>
        </li>
      ))}
    </ul>
  );

  return (
    <div className="space-y-6">
      <div className="grid gap-6 md:grid-cols-2">
        <Card title="Weak topics">{topicList(weak.weak_topics, "No weak topics — keep it up!")}</Card>
        <Card title="Strong topics">{topicList(weak.strong_topics, "Complete more assessments to find your strengths.")}</Card>
      </div>
      <Card title="Personalized revision recommendations">
        {!recs.length ? <Empty>Complete an assessment to receive recommendations.</Empty> : (
          <ul className="space-y-3">
            {recs.map((r) => (
              <li key={r.id} className="rounded-lg border border-slate-200 p-4">
                <div className="mb-1 flex items-center gap-2">
                  <Badge color={r.priority === 1 ? "red" : r.priority === 2 ? "amber" : "green"}>{r.priority === 1 ? "Priority" : r.priority === 2 ? "Practise" : "Challenge"}</Badge>
                  <Badge color={statusColor(r.recommended_difficulty)}>next: {r.recommended_difficulty}</Badge>
                </div>
                <p className="text-sm">{r.message}</p>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
