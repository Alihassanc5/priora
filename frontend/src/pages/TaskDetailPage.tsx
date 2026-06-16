import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { tasks, type TaskItem } from "../api";
import { ScoreBadge, SourceBadge } from "../components/Badges";

export default function TaskDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [task, setTask] = useState<TaskItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [showWhy, setShowWhy] = useState(false);

  useEffect(() => {
    if (id) {
      tasks
        .get(Number(id))
        .then(setTask)
        .finally(() => setLoading(false));
    }
  }, [id]);

  const updateStatus = async (status: string, snoozeUntil?: string) => {
    if (!task) return;
    const updated = await tasks.update(task.id, {
      status,
      snooze_until: snoozeUntil || null,
    } as Partial<TaskItem>);
    setTask(updated);
    if (status === "done" || status === "dismissed") {
      navigate("/inbox");
    }
  };

  const snooze = (hours: number) => {
    const until = new Date(Date.now() + hours * 3600000).toISOString();
    updateStatus("snoozed", until);
  };

  if (loading) return <p className="text-slate-400">Loading...</p>;
  if (!task) return <p className="text-red-400">Task not found</p>;

  return (
    <div className="space-y-6">
      <Link to="/inbox" className="text-sm text-blue-400 hover:underline">
        ← Back to inbox
      </Link>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
        <div className="flex items-center gap-2">
          <ScoreBadge score={task.final_score} />
          <SourceBadge source={task.source} />
        </div>

        <h1 className="text-xl font-bold">{task.title}</h1>
        <p className="text-sm text-slate-400">
          From {task.sender_name} · {new Date(task.received_at).toLocaleString()}
        </p>

        {task.ai_summary && (
          <div className="bg-blue-950/30 border border-blue-900/50 rounded-lg p-4">
            <p className="text-sm font-medium text-blue-300">AI Summary</p>
            <p className="mt-1">{task.ai_summary}</p>
          </div>
        )}

        <div className="prose prose-invert max-w-none">
          <p className="whitespace-pre-wrap text-slate-300">{task.body}</p>
        </div>

        <button
          onClick={() => setShowWhy(!showWhy)}
          className="text-sm text-blue-400 hover:underline"
        >
          {showWhy ? "Hide" : "Why prioritized?"}
        </button>

        {showWhy && (
          <div className="bg-slate-800/50 rounded-lg p-4 space-y-2 text-sm">
            <p>
              <span className="text-slate-400">Rule score:</span> {task.rule_score}
            </p>
            <p>
              <span className="text-slate-400">AI score:</span> {task.ai_score}
            </p>
            <p>
              <span className="text-slate-400">Reason:</span> {task.ai_reason}
            </p>
            {task.matched_rules?.length > 0 && (
              <div>
                <p className="text-slate-400 mb-1">Matched signals:</p>
                <ul className="list-disc list-inside">
                  {task.matched_rules.map((r, i) => (
                    <li key={i}>
                      {r.rule_type}: {r.match_value || "*"} (+{r.boost})
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {task.noise_category && (
              <p className="text-slate-500">Noise category: {task.noise_category}</p>
            )}
          </div>
        )}

        <div className="flex flex-wrap gap-2 pt-2">
          {task.thread_url && (
            <a
              href={task.thread_url}
              target="_blank"
              rel="noopener noreferrer"
              className="bg-slate-700 hover:bg-slate-600 px-4 py-2 rounded-lg text-sm"
            >
              Open in {task.source === "gmail" ? "Gmail" : "Slack"}
            </a>
          )}
          <button
            onClick={() => updateStatus("done")}
            className="bg-green-700 hover:bg-green-600 px-4 py-2 rounded-lg text-sm"
          >
            Done
          </button>
          <button
            onClick={() => snooze(1)}
            className="bg-slate-700 hover:bg-slate-600 px-4 py-2 rounded-lg text-sm"
          >
            Snooze 1h
          </button>
          <button
            onClick={() => snooze(4)}
            className="bg-slate-700 hover:bg-slate-600 px-4 py-2 rounded-lg text-sm"
          >
            Snooze 4h
          </button>
          <button
            onClick={() => updateStatus("dismissed")}
            className="bg-slate-800 hover:bg-slate-700 px-4 py-2 rounded-lg text-sm text-slate-400"
          >
            Dismiss
          </button>
        </div>
      </div>
    </div>
  );
}
