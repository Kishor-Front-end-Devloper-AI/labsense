import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Sliders } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { MachineHistoryChart } from "../../components/charts/TelemetryCharts";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import { HealthStatusPill } from "../../components/ui/StatusPills";

export function MachineDetailPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const [notesDraft, setNotesDraft] = useState("");
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ["machine", id],
    queryFn: () => labSenseApi.getMachineDetail(id!),
    enabled: Boolean(id),
  });

  const configMutation = useMutation({
    mutationFn: (payload: { monitoring_enabled?: boolean; notes?: string }) =>
      labSenseApi.updateMachineConfig(id!, payload),
    onSuccess: () => {
      setSavedNotice("Machine monitoring configuration updated.");
      queryClient.invalidateQueries({ queryKey: ["machine", id] });
      queryClient.invalidateQueries({ queryKey: ["machines"] });
    },
  });

  if (isLoading) {
    return <div className="instrument-card p-6 h-80 animate-pulse bg-surface-subtle/40" />;
  }

  if (error || !data) {
    return (
      <div className="instrument-card p-6 space-y-3">
        <p className="text-sm text-oxblood">Unable to load machine details.</p>
        <Link to="/app/machines" className="text-xs font-mono text-brass hover:underline">
          ← Back to Machines
        </Link>
      </div>
    );
  }

  const { machine, telemetry, anomalies, incidents, logs } = data;
  const chartData = telemetry.map((t) => ({
    time: new Date(t.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    cpu_pct: t.cpu_pct,
    memory_pct: t.memory_pct,
    disk_pct: t.disk_pct,
  }));

  const latestAnom = anomalies[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/app/machines"
          className="inline-flex items-center gap-1.5 text-xs font-mono text-ink-muted hover:text-ink-primary"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Machines
        </Link>
        <Link
          to={`/app/simulator?machineId=${encodeURIComponent(machine.id)}`}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-instrument bg-aubergine text-porcelain text-xs font-medium"
        >
          <Sliders className="h-3.5 w-3.5 text-brass" />
          Simulate Maintenance on {machine.id}
        </Link>
      </div>

      {/* Hardware & Monitoring Header */}
      <div className="grid lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 instrument-card p-5 space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-3 pb-3 border-b border-border-hairline">
            <div>
              <div className="font-mono text-xs text-ink-muted">{machine.id}</div>
              <h2 className="font-display text-2xl font-medium">{machine.hostname}</h2>
              <p className="text-xs text-ink-secondary mt-0.5">
                {machine.os_name} • {machine.cpu_model} ({machine.cpu_cores} cores) •{" "}
                {machine.total_memory_gb} GB RAM • {machine.total_disk_gb} GB Disk
              </p>
            </div>
            <div className="flex items-center gap-2">
              <HealthStatusPill status={machine.health_status} />
              <EpistemicBadge status="observed" />
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 rounded-instrument bg-surface-subtle">
              <div className="font-mono text-[10px] uppercase text-ink-muted">Latest CPU</div>
              <div className="font-mono text-xl font-semibold tabular-nums">
                {machine.latest_cpu_pct.toFixed(1)}%
              </div>
            </div>
            <div className="p-3 rounded-instrument bg-surface-subtle">
              <div className="font-mono text-[10px] uppercase text-ink-muted">Latest Memory</div>
              <div className="font-mono text-xl font-semibold tabular-nums">
                {machine.latest_memory_pct.toFixed(1)}%
              </div>
            </div>
            <div className="p-3 rounded-instrument bg-surface-subtle">
              <div className="font-mono text-[10px] uppercase text-ink-muted">Latest Disk</div>
              <div className="font-mono text-xl font-semibold tabular-nums">
                {machine.latest_disk_pct.toFixed(1)}%
              </div>
            </div>
            <div className="p-3 rounded-instrument bg-surface-subtle">
              <div className="font-mono text-[10px] uppercase text-ink-muted">Est. Proxy Risk</div>
              <div className="font-mono text-xl font-semibold tabular-nums">
                {machine.estimated_risk_score.toFixed(1)}
              </div>
            </div>
          </div>

          <MachineHistoryChart data={chartData} height={240} />
        </div>

        <div className="lg:col-span-4 instrument-card p-5 space-y-4">
          <h3 className="font-display text-lg font-medium border-b border-border-hairline pb-2">
            Configuration & Opt-In Status
          </h3>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span className="text-ink-muted">IP Address</span>
              <span className="font-mono">{machine.ip_address}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-ink-muted">Switch Port</span>
              <span className="font-mono">{machine.switch_port}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-ink-muted">Data Mode</span>
              <span className="font-mono uppercase">{machine.data_source}</span>
            </div>
            <div className="flex justify-between items-center pt-2">
              <span className="text-ink-secondary font-medium">Host Monitoring Active</span>
              <button
                type="button"
                onClick={() =>
                  configMutation.mutate({ monitoring_enabled: !machine.monitoring_enabled })
                }
                className={`px-3 py-1 rounded-instrument font-mono text-xs border ${
                  machine.monitoring_enabled
                    ? "bg-jade/20 border-jade text-ink-primary"
                    : "bg-surface-subtle border-border-hairline text-ink-muted"
                }`}
              >
                {machine.monitoring_enabled ? "Enabled" : "Paused"}
              </button>
            </div>
          </div>

          <div className="space-y-2 pt-2 border-t border-border-hairline">
            <label className="block font-mono text-[11px] uppercase text-ink-muted">
              Operator Machine Note
            </label>
            <textarea
              rows={3}
              value={notesDraft || String(machine.configuration_json?.operator_notes || "")}
              onChange={(e) => setNotesDraft(e.target.value)}
              placeholder="Record physical location or scheduled maintenance notes..."
              className="w-full p-2 rounded-instrument border border-border-hairline bg-surface-base text-xs"
            />
            <button
              type="button"
              onClick={() => configMutation.mutate({ notes: notesDraft })}
              className="px-3 py-1.5 rounded-instrument bg-aubergine text-porcelain text-xs font-medium"
            >
              Save Machine Config
            </button>
            {savedNotice && <p className="text-xs text-jade">{savedNotice}</p>}
          </div>
        </div>
      </div>

      {/* Latest Anomaly Baseline Attribution + Related Incidents */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="instrument-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-display text-lg font-medium">Latest Anomaly Baseline Analysis</h3>
            <EpistemicBadge status="inferred" />
          </div>
          {latestAnom ? (
            <>
              <p className="text-xs text-ink-secondary">{latestAnom.explanation_summary}</p>
              <div className="space-y-2 pt-2">
                {latestAnom.feature_contributions_json.slice(0, 4).map((fc) => (
                  <div key={fc.feature} className="space-y-1 text-xs">
                    <div className="flex justify-between font-mono">
                      <span>{fc.label}</span>
                      <span>
                        Obs {fc.observed} vs Base {fc.baseline_median} ({fc.contribution_pct}%)
                      </span>
                    </div>
                    <div className="h-1.5 rounded-full bg-surface-subtle overflow-hidden">
                      <div
                        className="h-full bg-brass"
                        style={{ width: `${Math.min(100, fc.contribution_pct)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="text-xs text-ink-muted">No Isolation Forest scoring entries recorded yet.</p>
          )}
        </div>

        <div className="instrument-card p-5 space-y-3">
          <h3 className="font-display text-lg font-medium">Related Incidents & Parsed Logs</h3>
          {incidents.length === 0 ? (
            <p className="text-xs text-ink-muted">No incidents linked to this machine.</p>
          ) : (
            <div className="space-y-2">
              {incidents.map((inc) => (
                <Link
                  key={inc.id}
                  to={`/app/incidents/${inc.id}`}
                  className="block p-3 rounded-instrument border border-border-hairline hover:border-brass"
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="font-mono text-xs font-semibold">{inc.id}</span>
                    <HealthStatusPill status={inc.status} />
                  </div>
                  <div className="text-xs text-ink-secondary">{inc.title}</div>
                </Link>
              ))}
            </div>
          )}

          {logs.length > 0 && (
            <div className="pt-2 border-t border-border-hairline space-y-1.5">
              <div className="font-mono text-[11px] uppercase text-ink-muted">
                Recent Parsed Logs ({logs.length})
              </div>
              {logs.slice(0, 4).map((lg) => (
                <div key={lg.id} className="p-2 rounded bg-surface-subtle text-[11px] font-mono">
                  <span className="uppercase text-oxblood font-semibold mr-2">[{lg.severity}]</span>
                  {lg.normalized_template}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
