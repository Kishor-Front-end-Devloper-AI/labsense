import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FilePlus2, Printer } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import { DataSourceBadge, HealthStatusPill } from "../../components/ui/StatusPills";

export function ReportsPage() {
  const queryClient = useQueryClient();
  const [titleInput, setTitleInput] = useState("");
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null);

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const { data: reports, isLoading } = useQuery({
    queryKey: ["reports"],
    queryFn: labSenseApi.getReports,
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      labSenseApi.generateReport({
        title: titleInput.trim() || undefined,
        data_source: settings?.active_data_mode,
      }),
    onSuccess: (created) => {
      setTitleInput("");
      setSelectedReportId(created.id);
      queryClient.invalidateQueries({ queryKey: ["reports"] });
    },
  });

  useEffect(() => {
    if (!selectedReportId && reports && reports.length > 0) {
      setSelectedReportId(reports[0].id);
    }
  }, [reports, selectedReportId]);

  const activeReport = reports?.find((r) => r.id === selectedReportId) || reports?.[0] || null;

  return (
    <div className="space-y-6">
      {/* Report Builder Bar */}
      <div className="instrument-card p-4 flex flex-col md:flex-row md:items-center justify-between gap-3 no-print">
        <div className="flex flex-wrap items-center gap-3 flex-1">
          <input
            type="text"
            value={titleInput}
            onChange={(e) => setTitleInput(e.target.value)}
            placeholder="Optional report title (e.g., Weekly Lab Health Audit)..."
            className="flex-1 min-w-[240px] px-3 py-1.5 rounded-instrument border border-border-hairline bg-surface-base text-sm"
          />
          <button
            type="button"
            onClick={() => generateMutation.mutate()}
            disabled={generateMutation.isPending}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-instrument bg-aubergine text-porcelain text-xs font-medium"
          >
            <FilePlus2 className="h-4 w-4 text-brass" />
            {generateMutation.isPending ? "Generating..." : "Generate Lab Report"}
          </button>
        </div>

        {activeReport && (
          <div className="flex flex-wrap items-center gap-2">
            <a
              href={labSenseApi.getReportExportUrl(activeReport.id, "csv")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-instrument border border-border-strong text-xs font-mono hover:border-brass"
            >
              <Download className="h-3.5 w-3.5" /> CSV
            </a>
            <a
              href={labSenseApi.getReportExportUrl(activeReport.id, "pdf")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-instrument border border-border-strong text-xs font-mono hover:border-brass"
            >
              <Download className="h-3.5 w-3.5" /> PDF
            </a>
            <a
              href={labSenseApi.getReportExportUrl(activeReport.id, "json")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-instrument border border-border-strong text-xs font-mono hover:border-brass"
            >
              <Download className="h-3.5 w-3.5" /> JSON
            </a>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-instrument bg-surface-subtle text-xs font-mono hover:border-brass border border-border-hairline"
            >
              <Printer className="h-3.5 w-3.5" /> Print View
            </button>
          </div>
        )}
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Saved Reports List */}
        <div className="lg:col-span-4 instrument-card p-4 space-y-3 no-print">
          <h2 className="font-display text-lg font-medium border-b border-border-hairline pb-2">
            Generated Reports ({reports?.length || 0})
          </h2>
          {isLoading ? (
            <div className="h-32 animate-pulse bg-surface-subtle/40 rounded" />
          ) : !reports || reports.length === 0 ? (
            <p className="text-xs text-ink-muted py-4">
              Click “Generate Lab Report” above to snapshot current lab telemetry, incidents, and model performance.
            </p>
          ) : (
            <div className="space-y-2">
              {reports.map((rep) => (
                <button
                  key={rep.id}
                  type="button"
                  onClick={() => setSelectedReportId(rep.id)}
                  className={`w-full text-left p-3 rounded-instrument border transition-colors ${
                    activeReport?.id === rep.id
                      ? "border-brass bg-surface-subtle"
                      : "border-border-hairline bg-surface-base hover:border-border-strong"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="font-mono text-xs font-semibold">{rep.id}</span>
                    <span className="font-mono text-[10px] uppercase">{rep.data_source}</span>
                  </div>
                  <div className="text-xs font-medium">{rep.title}</div>
                  <div className="text-[11px] font-mono text-ink-muted mt-1">
                    {new Date(rep.generated_at).toLocaleString()}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Printable Report Canvas */}
        <div className="lg:col-span-8 instrument-card p-6 space-y-6">
          {!activeReport ? (
            <div className="text-center py-12 space-y-2">
              <h3 className="font-display text-xl">No report selected</h3>
              <p className="text-sm text-ink-muted">
                Generate a report snapshot to preview institutional health summaries and export CSV/PDF files.
              </p>
            </div>
          ) : (
            <>
              <div className="border-b border-border-hairline pb-4 flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="font-mono text-xs text-ink-muted">
                    {activeReport.id} • Generated {new Date(activeReport.summary_json.generated_at).toLocaleString()}
                  </div>
                  <h2 className="font-display text-2xl font-medium mt-1">{activeReport.title}</h2>
                </div>
                <DataSourceBadge mode={activeReport.summary_json.data_source} />
              </div>

              <div className="p-3 rounded bg-surface-subtle text-xs text-ink-secondary">
                {activeReport.summary_json.epistemic_note}
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3 rounded bg-surface-base border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Health Index</div>
                  <div className="font-mono text-xl font-semibold">
                    {activeReport.summary_json.lab_health_summary.overall_health_index}/100
                  </div>
                </div>
                <div className="p-3 rounded bg-surface-base border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Healthy Hosts</div>
                  <div className="font-mono text-xl font-semibold">
                    {activeReport.summary_json.lab_health_summary.machines_healthy}/
                    {activeReport.summary_json.lab_health_summary.machines_total}
                  </div>
                </div>
                <div className="p-3 rounded bg-surface-base border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Active Incidents</div>
                  <div className="font-mono text-xl font-semibold">
                    {activeReport.summary_json.lab_health_summary.active_incidents}
                  </div>
                </div>
                <div className="p-3 rounded bg-surface-base border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Flagged Anomalies</div>
                  <div className="font-mono text-xl font-semibold">
                    {activeReport.summary_json.lab_health_summary.flagged_anomalies}
                  </div>
                </div>
              </div>

              <div className="space-y-2">
                <h3 className="font-display text-lg font-medium">Machine Status Matrix</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-border-hairline font-mono text-[10px] uppercase text-ink-muted">
                        <th className="py-2">Host</th>
                        <th className="py-2">Status</th>
                        <th className="py-2 text-right">CPU</th>
                        <th className="py-2 text-right">Memory</th>
                        <th className="py-2 text-right">Disk</th>
                        <th className="py-2 text-right">Est. Risk</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border-hairline font-mono">
                      {activeReport.summary_json.machine_statuses.map((m) => (
                        <tr key={m.id}>
                          <td className="py-2">{m.hostname}</td>
                          <td className="py-2">
                            <HealthStatusPill status={m.health_status} />
                          </td>
                          <td className="py-2 text-right">{m.cpu_pct}%</td>
                          <td className="py-2 text-right">{m.memory_pct}%</td>
                          <td className="py-2 text-right">{m.disk_pct}%</td>
                          <td className="py-2 text-right">{m.estimated_risk_score}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {activeReport.summary_json.model_performance && (
                <div className="p-4 rounded-instrument border border-border-hairline bg-surface-base space-y-1.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-semibold">
                      Model Performance ({activeReport.summary_json.model_performance.model_name})
                    </span>
                    <EpistemicBadge status="inferred" />
                  </div>
                  <p className="font-mono">
                    F1: {(activeReport.summary_json.model_performance.metrics.f1_score * 100).toFixed(1)}% •
                    Precision: {(activeReport.summary_json.model_performance.metrics.precision * 100).toFixed(1)}% •
                    Recall: {(activeReport.summary_json.model_performance.metrics.recall * 100).toFixed(1)}%
                  </p>
                  <p className="text-ink-muted">{activeReport.summary_json.model_performance.limitations}</p>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
