import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Cpu, ShieldAlert, Sliders, Wrench } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { LabTelemetryChart, RiskSpectrumChart } from "../../components/charts/TelemetryCharts";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import { DataSourceBadge, HealthStatusPill } from "../../components/ui/StatusPills";

export function DashboardPage() {
  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const mode = settings?.active_data_mode;
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard", mode],
    queryFn: () => labSenseApi.getDashboard(mode),
    enabled: Boolean(settings),
  });

  if (isLoading || !data) {
    return (
      <div className="space-y-4">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="instrument-card p-5 h-28 animate-pulse bg-surface-subtle/50" />
          ))}
        </div>
        <div className="instrument-card p-6 h-72 animate-pulse bg-surface-subtle/40" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="instrument-card p-6 border-oxblood text-sm">
        Unable to load dashboard telemetry: {(error as Error).message}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Active Source & Quality Strip */}
      <div className="instrument-card p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <DataSourceBadge mode={data.active_data_mode} />
          <span className="text-sm text-ink-secondary">
            {data.active_data_mode === "demo"
              ? "Displaying realistic 24-hour synthetic lab telemetry. Switch to Local Agent or CSV Import in Settings."
              : data.active_data_mode === "local"
              ? "Displaying live opt-in psutil telemetry captured from this host machine."
              : "Displaying user-uploaded CSV telemetry dataset."}
          </span>
        </div>
        <Link
          to="/app/settings"
          className="text-xs font-mono text-brass hover:underline shrink-0"
        >
          Configure Data Mode →
        </Link>
      </div>

      {/* Primary KPI Row */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="instrument-card p-5 space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Overall Lab Health
            </span>
            <EpistemicBadge status="inferred" />
          </div>
          <div className="font-mono text-3xl font-semibold tabular-nums">
            {data.overall_health_index}
            <span className="text-sm font-normal text-ink-muted"> / 100</span>
          </div>
          <div className="text-xs text-ink-secondary">{data.overall_health_label}</div>
        </div>

        <div className="instrument-card p-5 space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Machines Monitored
            </span>
            <Cpu className="h-4 w-4 text-jade" />
          </div>
          <div className="font-mono text-3xl font-semibold tabular-nums">
            {data.machines_monitored}
          </div>
          <div className="text-xs text-ink-secondary">
            <span className="font-medium text-oxblood">{data.machines_requiring_attention}</span>{" "}
            requiring watch or attention
          </div>
        </div>

        <div className="instrument-card p-5 space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Active Incidents
            </span>
            <ShieldAlert className="h-4 w-4 text-oxblood" />
          </div>
          <div className="font-mono text-3xl font-semibold tabular-nums">
            {data.active_incidents_count}
          </div>
          <Link to="/app/incidents" className="inline-block text-xs text-brass hover:underline">
            Inspect active investigations →
          </Link>
        </div>

        <div className="instrument-card p-5 space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Flagged Anomalies
            </span>
            <EpistemicBadge status="inferred" />
          </div>
          <div className="font-mono text-3xl font-semibold tabular-nums">
            {data.anomalies_detected_24h}
          </div>
          <div className="text-xs text-ink-secondary">Isolation Forest windows above threshold</div>
        </div>
      </div>

      {/* Telemetry & Risk Charts */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 instrument-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-display text-xl font-medium">Recent Lab Telemetry</h2>
              <p className="text-xs text-ink-muted">
                Aggregated CPU, memory, and disk utilization across monitored hosts
              </p>
            </div>
            <EpistemicBadge status="observed" />
          </div>
          {data.recent_telemetry_series.length > 0 ? (
            <LabTelemetryChart data={data.recent_telemetry_series} height={250} />
          ) : (
            <div className="h-56 flex items-center justify-center text-sm text-ink-muted border border-dashed border-border-hairline rounded-instrument">
              No telemetry points collected in this data mode yet.
            </div>
          )}
        </div>

        <div className="lg:col-span-5 instrument-card p-5 space-y-4">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h2 className="font-display text-xl font-medium">Estimated Risk Spectrum</h2>
              <p className="text-xs text-ink-muted">
                Heuristic priority score (0–100); not a physical failure guarantee
              </p>
            </div>
            <div className="shrink-0">
              <EpistemicBadge status="inferred" />
            </div>
          </div>
          {data.risk_trend_series.length > 0 ? (
            <RiskSpectrumChart data={data.risk_trend_series} height={250} />
          ) : (
            <div className="h-56 flex items-center justify-center text-sm text-ink-muted border border-dashed border-border-hairline rounded-instrument">
              No machine risk estimates yet.
            </div>
          )}
        </div>
      </div>

      {/* Recent Investigations + Recommended Next Actions */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 instrument-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display text-xl font-medium">Recent Investigations</h2>
              <p className="text-xs text-ink-muted">
                Ranked candidate explanations preserving observed vs. inferred boundaries
              </p>
            </div>
            <Link to="/app/incidents" className="text-xs font-mono text-brass hover:underline">
              All Incidents →
            </Link>
          </div>

          {data.recent_investigations.length === 0 ? (
            <p className="text-sm text-ink-muted py-6">
              All monitored hosts in this mode are currently within baseline bounds.
            </p>
          ) : (
            <div className="space-y-3">
              {data.recent_investigations.map((inv) => (
                <Link
                  key={inv.incident_id}
                  to={`/app/incidents/${inv.incident_id}`}
                  className="block p-4 rounded-instrument border border-border-hairline hover:border-brass bg-surface-base transition-colors"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-semibold">{inv.incident_id}</span>
                      <span className="font-mono text-xs text-ink-muted">{inv.machine_id}</span>
                      <EpistemicBadge status={inv.epistemic_label} />
                    </div>
                    <div className="flex items-center gap-2">
                      <HealthStatusPill status={inv.severity} />
                      <HealthStatusPill status={inv.status} />
                    </div>
                  </div>
                  <div className="text-sm font-medium text-ink-primary">{inv.leading_hypothesis}</div>
                  <div className="text-xs text-ink-muted mt-1 font-mono">
                    Candidate confidence: {Math.round(inv.confidence * 100)}% • Click to inspect evidence ledger
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-5 instrument-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display text-xl font-medium">Recommended Next Actions</h2>
              <p className="text-xs text-ink-muted">Test safely in Simulator before intervening</p>
            </div>
            <Wrench className="h-4 w-4 text-brass" />
          </div>

          {data.recommended_next_actions.length === 0 ? (
            <p className="text-sm text-ink-muted py-6">No pending maintenance actions.</p>
          ) : (
            <div className="space-y-3">
              {data.recommended_next_actions.map((rec) => {
                const preset = rec.simulator_preset_json || {};
                const simUrl = `/app/simulator?machineId=${encodeURIComponent(
                  preset.machine_id || rec.machine_id
                )}&ram=${preset.additional_memory_gb || 0}&workload=${
                  preset.workload_reduction_pct || 0
                }&disk=${preset.disk_cleanup_pct || 0}&maint=${
                  preset.scheduled_maintenance ? "1" : "0"
                }`;
                return (
                  <div
                    key={rec.id}
                    className="p-3.5 rounded-instrument border border-border-hairline bg-surface-base space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs uppercase text-brass font-semibold">
                        {rec.priority} priority • {rec.machine_id}
                      </span>
                      <span className="font-mono text-[11px] text-ink-muted">{rec.status}</span>
                    </div>
                    <div className="text-sm font-medium">{rec.title}</div>
                    <p className="text-xs text-ink-secondary">{rec.expected_impact}</p>
                    <div className="pt-1 flex items-center gap-3">
                      <Link
                        to={simUrl}
                        className="inline-flex items-center gap-1 text-xs font-mono text-brass hover:underline"
                      >
                        <Sliders className="h-3 w-3" />
                        Simulate Action
                      </Link>
                      {rec.incident_id && (
                        <Link
                          to={`/app/incidents/${rec.incident_id}`}
                          className="inline-flex items-center gap-1 text-xs font-mono text-ink-muted hover:text-ink-primary"
                        >
                          Incident <ArrowRight className="h-3 w-3" />
                        </Link>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Machine Snapshot Table */}
      <div className="instrument-card p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-display text-xl font-medium">Fleet Condition Snapshot</h2>
            <p className="text-xs text-ink-muted">Observed telemetry vs. estimated proxy risk index</p>
          </div>
          <Link to="/app/machines" className="text-xs font-mono text-brass hover:underline">
            Manage Machines →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-border-hairline font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                <th className="py-2.5 pr-4">Machine</th>
                <th className="py-2.5 px-3">Role</th>
                <th className="py-2.5 px-3">Health</th>
                <th className="py-2.5 px-3 text-right">CPU</th>
                <th className="py-2.5 px-3 text-right">Memory</th>
                <th className="py-2.5 px-3 text-right">Disk</th>
                <th className="py-2.5 px-3 text-right">Anomaly</th>
                <th className="py-2.5 pl-3 text-right">Est. Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-hairline">
              {data.machines_snapshot.map((m) => (
                <tr key={m.id} className="hover:bg-surface-subtle/40 transition-colors">
                  <td className="py-2.5 pr-4">
                    <Link to={`/app/machines/${m.id}`} className="font-mono text-xs font-medium text-ink-primary hover:text-brass">
                      {m.hostname}
                    </Link>
                  </td>
                  <td className="py-2.5 px-3 text-xs text-ink-muted capitalize">
                    {m.role.replace(/_/g, " ")}
                  </td>
                  <td className="py-2.5 px-3">
                    <HealthStatusPill status={m.health_status} />
                  </td>
                  <td className="py-2.5 px-3 text-right font-mono text-xs tabular-nums">
                    {m.latest_cpu_pct.toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-3 text-right font-mono text-xs tabular-nums">
                    {m.latest_memory_pct.toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-3 text-right font-mono text-xs tabular-nums">
                    {m.latest_disk_pct.toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-3 text-right font-mono text-xs tabular-nums">
                    {m.latest_anomaly_score.toFixed(2)}
                  </td>
                  <td className="py-2.5 pl-3 text-right font-mono text-xs font-semibold tabular-nums">
                    {m.estimated_risk_score.toFixed(1)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
