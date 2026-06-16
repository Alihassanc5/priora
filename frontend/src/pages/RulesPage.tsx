import { FormEvent, useEffect, useState } from "react";
import { rules, type PriorityRule } from "../api";

const RULE_TYPES = [
  { value: "gmail_sender", label: "Gmail sender email" },
  { value: "gmail_domain", label: "Gmail domain (@company.com)" },
  { value: "slack_direct_mention", label: "Slack @mention" },
  { value: "slack_dm", label: "Slack direct message" },
  { value: "slack_channel", label: "Slack channel ID" },
  { value: "slack_user", label: "Slack user ID" },
  { value: "keyword", label: "Keyword in message" },
];

const PRESETS = [
  { rule_type: "slack_direct_mention", match_value: "", priority_boost: 40 },
  { rule_type: "slack_dm", match_value: "", priority_boost: 25 },
  { rule_type: "keyword", match_value: "urgent", priority_boost: 15 },
];

export default function RulesPage() {
  const [ruleList, setRuleList] = useState<PriorityRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [ruleType, setRuleType] = useState("slack_direct_mention");
  const [matchValue, setMatchValue] = useState("");
  const [boost, setBoost] = useState(20);

  const load = () => {
    setLoading(true);
    setError("");
    rules
      .list()
      .then(setRuleList)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load rules"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    await rules.create({
      rule_type: ruleType,
      match_value: matchValue,
      priority_boost: boost,
      is_active: true,
    });
    setMatchValue("");
    load();
  };

  const addPreset = async (preset: (typeof PRESETS)[0]) => {
    await rules.create({ ...preset, is_active: true });
    load();
  };

  const toggleActive = async (rule: PriorityRule) => {
    await rules.update(rule.id, { is_active: !rule.is_active });
    load();
  };

  const remove = async (id: number) => {
    await rules.delete(id);
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Priority Rules</h1>
      <p className="text-sm text-slate-400">
        Rules provide signals for prioritization. AI still filters casual messages like greetings.
      </p>

      {error && <p className="text-red-400 text-sm">{error}</p>}
      {loading && <p className="text-slate-400 text-sm">Loading rules...</p>}

      <div className="flex flex-wrap gap-2">
        {PRESETS.map((p) => (
          <button
            key={p.rule_type + p.match_value}
            onClick={() => addPreset(p)}
            className="bg-slate-800 hover:bg-slate-700 px-3 py-1.5 rounded-lg text-sm"
          >
            + {RULE_TYPES.find((t) => t.value === p.rule_type)?.label}
            {p.match_value ? `: ${p.match_value}` : ""}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="bg-slate-900 border border-slate-800 rounded-xl p-4 grid gap-3 md:grid-cols-4">
        <select
          value={ruleType}
          onChange={(e) => setRuleType(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2"
        >
          {RULE_TYPES.map((t) => (
            <option key={t.value} value={t.value}>
              {t.label}
            </option>
          ))}
        </select>
        <input
          placeholder="Match value (optional for mentions/DMs)"
          value={matchValue}
          onChange={(e) => setMatchValue(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2"
        />
        <input
          type="number"
          min={1}
          max={60}
          value={boost}
          onChange={(e) => setBoost(Number(e.target.value))}
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2"
        />
        <button type="submit" className="bg-blue-600 hover:bg-blue-500 rounded-lg py-2">
          Add rule
        </button>
      </form>

      <div className="space-y-2">
        {ruleList.map((rule) => (
          <div
            key={rule.id}
            className="flex items-center justify-between bg-slate-900 border border-slate-800 rounded-lg px-4 py-3"
          >
            <div>
              <span className={rule.is_active ? "" : "text-slate-500 line-through"}>
                {RULE_TYPES.find((t) => t.value === rule.rule_type)?.label}
                {rule.match_value ? `: ${rule.match_value}` : ""} (+{rule.priority_boost})
              </span>
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => toggleActive(rule)}
                className="text-sm text-slate-400 hover:text-white"
              >
                {rule.is_active ? "Disable" : "Enable"}
              </button>
              <button
                onClick={() => remove(rule.id)}
                className="text-sm text-red-400 hover:underline"
              >
                Delete
              </button>
            </div>
          </div>
        ))}
        {ruleList.length === 0 && (
          <p className="text-slate-500 text-sm">No rules yet. Add presets or create custom rules.</p>
        )}
      </div>
    </div>
  );
}
