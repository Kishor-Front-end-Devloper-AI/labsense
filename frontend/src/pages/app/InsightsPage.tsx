import { useQuery } from "@tanstack/react-query";
import { AlertCircle, Cpu, Database, FileSearch } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import { DataSourceBadge, HealthStatusPill } from "../../components/ui/StatusPills";

export function InsightsPage() {
  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const mode = settings?.active_data_mode;
  const { data, isLoading, error } = useQuery({
    queryKey: ["insights", mode],
    queryFn: () => labSenseApi.getInsights(mode),
    enabled: Boolean(settings),
  });

  if (isLoading || !data) {
    return <div className="instrument-card p-6 h-80 animate-pulse bg-surface-subtle/40" />;
  }

  if (error) {
    return (
      <div className="instrument-card p-6 text-sm text-oxblood">
        Unable to load insights: {(error as Error).message}
      </div>
    );
  }

  const mv = data.model_version;
  const cm = mv?.metrics_json?.confusion_matrix;

  return (
    <div className="space-y-6">
      {/* Data Quality & Synthetic Evaluation Notices */}
      {data.data_quality_warnings.length > 0 && (
        <div className="instrument-card p-4 border-brass/60 space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-brass font-semibold">
              <AlertCircle className="h-4 w-4" />
              Data Quality & Evaluation Disclosures
            </span>
            <DataSourceBadge mode={data.data_source} />
          </div>
          <ul className="space-y-1 text-xs text-ink-secondary list-disc pl-5">
            {data.data_quality_warnings.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Repeated Issues & Machine Risk Behaviour */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 instrument-card p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-border-hairline pb-2.5">
            <div>
              <h2 className="font-display text-xl font-medium">Repeated Anomaly Patterns</h2>
              <p className="text-xs text-ink-muted">Hosts with recurring Isolation Forest flags</p>
            </div>
            <EpistemicBadge status="inferred" />
          </div>

          {data.repeated_issues.length === 0 ? (
            <p className="text-sm text-ink-muted py-4">No repeated anomaly windows flagged yet.</p>
          ) : (
            <div className="space-y-2.5">
              {data.repeated_issues.map((item) => (
                <div
                  key={item.machine_id}
                  className="p-3 rounded-instrument bg-surface-base border border-border-hairline flex items-center justify-between gap-2"
                >
                  <div>
                    <div className="font-mono text-xs font-semibold">{item.machine_id}</div>
                    <div className="text-xs text-ink-muted">
                      {item.flagged_windows} flagged intervals • Proxy Risk {item.estimated_risk}
                    </div>
                  </div>
                  <HealthStatusPill status={item.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Model Evaluation Metrics */}
        <div className="lg:col-span-7 instrument-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-hairline pb-2.5">
            <div>
              <h2 className="font-display text-xl font-medium">Isolation Forest Model Evaluation</h2>
              <p className="text-xs text-ink-muted">
                {mv ? mv.model_name : "Threshold fallback active (<12 points collected)"}
              </p>
            </div>
            {mv && (
              <span className="font-mono text-[11px] px-2 py-0.5 rounded border border-brass/50 bg-surface-subtle">
                {mv.is_synthetic_eval ? "SYNTHETIC DEMO EVAL" : "LOCAL / CSV EVAL"}
              </span>
            )}
          </div>

          {mv ? (
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3 rounded-instrument bg-surface-base border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Precision</div>
                  <div className="font-mono text-xl font-semibold tabular-nums">
                    {(mv.metrics_json.precision * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-instrument bg-surface-base border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Recall</div>
                  <div className="font-mono text-xl font-semibold tabular-nums">
                    {(mv.metrics_json.recall * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-instrument bg-surface-base border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">F1 Score</div>
                  <div className="font-mono text-xl font-semibold tabular-nums">
                    {(mv.metrics_json.f1_score * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-instrument bg-surface-base border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">False Pos Rate</div>
                  <div className="font-mono text-xl font-semibold tabular-nums">
                    {(mv.metrics_json.false_positive_rate * 100).toFixed(1)}%
                  </div>
                </div>
              </div>

              {cm && (
                <div className="grid sm:grid-cols-2 gap-4 text-xs">
                  <div className="p-3 rounded-instrument bg-surface-base border border-border-hairline space-y-2">
                    <div className="font-mono text-[10px] uppercase text-ink-muted">
                      Hold-Out Confusion Matrix ({mv.test_samples} samples)
                    </div>
                    <div className="grid grid-cols-2 gap-2 font-mono text-center">
                      <div className="p-2 rounded bg-surface-subtle">TN: {cm.tn}</div>
                      <div className="p-2 rounded bg-surface-subtle">FP: {cm.fp}</div>
                      <div className="p-2 rounded bg-surface-subtle">FN: {cm.fn}</div>
                      <div className="p-2 rounded bg-jade/20 font-semibold">TP: {cm.tp}</div>
                    </div>
                  </div>
                  <div className="p-3 rounded-instrument bg-surface-base border border-border-hairline space-y-1.5">
                    <div className="font-mono text-[10px] uppercase text-ink-muted">
                      Time-Aware Split & Limitations
                    </div>
                    <p className="text-ink-secondary">{mv.metrics_json.time_split_summary}</p>
                    <p className="text-ink-muted italic">{mv.limitations}</p>
                  </div>
                </div>
              )}

              {mv.metrics_json.performance_over_time?.length > 0 && (
                <div className="grid sm:grid-cols-3 gap-2.5 text-xs font-mono">
                  {mv.metrics_json.performance_over_time.map((w) => (
                    <div key={w.window_label} className="p-2.5 rounded border border-border-hairline bg-surface-base">
                      <div className="text-ink-muted">{w.window_label} ({w.samples} pts)</div>
                      <div className="font-semibold mt-0.5">F1 {(w.f1_score * 100).toFixed(0)}% • P {(w.precision * 100).toFixed(0)}%</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="p-4 rounded bg-surface-base text-xs text-ink-muted flex items-center gap-2">
              <Cpu className="h-4 w-4" />
              Collect at least 12 telemetry intervals in this data mode to fit and evaluate Isolation Forest.
            </div>
          )}
        </div>
      </div>

      {/* NLP Log Clusters */}
      <div className="instrument-card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-hairline pb-2.5">
          <div>
            <h2 className="font-display text-xl font-medium">NLP Log Pattern Clustering</h2>
            <p className="text-xs text-ink-muted">{data.log_nlp_summary.plain_language_summary}</p>
          </div>
          <FileSearch className="h-4 w-4 text-brass" />
        </div>

        {data.log_nlp_summary.clusters.length === 0 ? (
          <p className="text-sm text-ink-muted py-3">No parsed log events stored for the active data source.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-border-hairline font-mono uppercase text-[10px] text-ink-muted">
                  <th className="py-2 pr-3">Cluster</th>
                  <th className="py-2 px-3">Category</th>
                  <th className="py-2 px-3">Severity</th>
                  <th className="py-2 px-3 text-right">Count</th>
                  <th className="py-2 px-3">Normalized Template</th>
                  <th className="py-2 pl-3">Keywords</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline">
                {data.log_nlp_summary.clusters.map((cl) => (
                  <tr key={cl.cluster_id}>
                    <td className="py-2 pr-3 font-mono">{cl.cluster_id}</td>
                    <td className="py-2 px-3 capitalize">{cl.category.replace(/_/g, " ")}</td>
                    <td className="py-2 px-3">
                      <HealthStatusPill status={cl.dominant_severity} />
                    </td>
                    <td className="py-2 px-3 text-right font-mono tabular-nums">{cl.count}</td>
                    <td className="py-2 px-3 font-mono text-[11px] text-ink-secondary">
                      {cl.representative_template}
                    </td>
                    <td className="py-2 pl-3 font-mono text-[11px] text-ink-muted">
                      {cl.keywords.join(", ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Data Quality Pipeline Audit Log */}
      <div className="instrument-card p-5 space-y-3">
        <div className="flex items-center justify-between border-b border-border-hairline pb-2">
          <h2 className="font-display text-xl font-medium">Data Pipeline Quality Ledger</h2>
          <Database className="h-4 w-4 text-jade" />
        </div>
        {data.data_quality_logs.length === 0 ? (
          <p className="text-xs text-ink-muted">No pipeline quality batches logged yet.</p>
        ) : (
          <div className="space-y-2">
            {data.data_quality_logs.map((ql) => (
              <div
                key={ql.id}
                className="p-3 rounded-instrument bg-surface-base border border-border-hairline flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs"
              >
                <div>
                  <div className="font-mono font-semibold">{ql.batch_label}</div>
                  <div className="text-ink-secondary">{ql.notes}</div>
                </div>
                <div className="font-mono text-[11px] text-ink-muted shrink-0">
                  Valid {ql.records_valid}/{ql.records_received} • Imputed {ql.missing_values_imputed} • Dedup {ql.duplicates_removed} • Clipped {ql.outliers_clipped}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
