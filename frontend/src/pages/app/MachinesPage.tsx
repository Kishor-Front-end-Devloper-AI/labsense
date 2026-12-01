import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Search } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import { HealthStatusPill } from "../../components/ui/StatusPills";

function UtilizationBar({ label, value }: { label: string; value: number }) {
  const color =
    value >= 88 ? "#713B4A" : value >= 72 ? "#C2A46D" : "#7D9A87";
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-[11px] font-mono">
        <span className="text-ink-muted">{label}</span>
        <span className="tabular-nums font-medium">{value.toFixed(1)}%</span>
      </div>
      <div className="h-1.5 w-full rounded-full bg-surface-subtle overflow-hidden">
        <div
          className="h-full rounded-full transition-all"
          style={{ width: `${Math.min(100, Math.max(0, value))}%`, backgroundColor: color }}
        />
      </div>
    </div>
  );
}

export function MachinesPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [captureMessage, setCaptureMessage] = useState<string | null>(null);

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const mode = settings?.active_data_mode;
  const { data: machines, isLoading } = useQuery({
    queryKey: ["machines", mode, statusFilter, roleFilter, search],
    queryFn: () =>
      labSenseApi.getMachines({
        data_source: mode,
        status: statusFilter || undefined,
        role: roleFilter || undefined,
        q: search || undefined,
      }),
    enabled: Boolean(settings),
  });

  const snapshotMutation = useMutation({
    mutationFn: labSenseApi.captureLocalSnapshot,
    onSuccess: (res) => {
      setCaptureMessage(res.notes);
      queryClient.invalidateQueries({ queryKey: ["machines"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (err: Error) => setCaptureMessage(err.message),
  });

  return (
    <div className="space-y-5">
      {/* Filter Controls */}
      <div className="instrument-card p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 flex-1">
          <div className="relative flex-1 min-w-[200px] max-w-sm">
            <Search className="h-4 w-4 text-ink-muted absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter by ID, hostname, or OS..."
              aria-label="Filter machines"
              className="w-full pl-9 pr-3 py-1.5 rounded-instrument border border-border-hairline bg-surface-base text-sm"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Filter by health status"
            className="px-3 py-1.5 rounded-instrument border border-border-hairline bg-surface-base text-sm"
          >
            <option value="">All Health States</option>
            <option value="healthy">Healthy</option>
            <option value="watch">Watch</option>
            <option value="attention">Attention</option>
            <option value="critical">Critical</option>
          </select>

          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            aria-label="Filter by machine role"
            className="px-3 py-1.5 rounded-instrument border border-border-hairline bg-surface-base text-sm"
          >
            <option value="">All Roles</option>
            <option value="student_workstation">Student Workstation</option>
            <option value="gpu_compute">GPU Compute</option>
            <option value="shared_nas">Shared NAS</option>
            <option value="license_server">License Server</option>
            <option value="local_host">Local Host</option>
          </select>
        </div>

        {mode === "local" && (
          <button
            type="button"
            onClick={() => snapshotMutation.mutate()}
            disabled={!settings?.local_monitoring_enabled || snapshotMutation.isPending}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-instrument bg-aubergine text-porcelain text-xs font-medium disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${snapshotMutation.isPending ? "animate-spin" : ""}`} />
            Capture Live Snapshot
          </button>
        )}
      </div>

      {captureMessage && (
        <div className="instrument-card p-3 text-xs font-mono text-ink-secondary border-brass">
          {captureMessage}
        </div>
      )}

      {isLoading ? (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">
          {[1, 2, 3].map((n) => (
            <div key={n} className="instrument-card p-5 h-48 animate-pulse bg-surface-subtle/40" />
          ))}
        </div>
      ) : !machines || machines.length === 0 ? (
        <div className="instrument-card p-10 text-center space-y-2">
          <h3 className="font-display text-xl">No machines match your filter</h3>
          <p className="text-sm text-ink-muted">
            {mode === "local"
              ? "Enable opt-in local monitoring in Settings and capture your first local snapshot."
              : mode === "csv"
              ? "Upload a telemetry CSV file in Settings to populate imported machines."
              : "Clear search filters to inspect all lab hosts."}
          </p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">
          {machines.map((m) => (
            <Link
              key={m.id}
              to={`/app/machines/${m.id}`}
              className="instrument-card p-5 flex flex-col justify-between gap-4 hover:border-brass transition-colors"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-mono text-sm font-semibold text-ink-primary">
                      {m.hostname}
                    </div>
                    <div className="text-xs text-ink-muted">
                      {m.os_name} • {m.cpu_cores} cores • {m.total_memory_gb} GB RAM
                    </div>
                  </div>
                  <HealthStatusPill status={m.health_status} />
                </div>

                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-surface-subtle text-ink-secondary capitalize">
                    {m.role.replace(/_/g, " ")}
                  </span>
                  <span className="font-mono text-[11px] text-ink-muted">
                    Seen {new Date(m.last_seen_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  </span>
                </div>
              </div>

              <div className="space-y-2.5">
                <UtilizationBar label="CPU Utilization" value={m.latest_cpu_pct} />
                <UtilizationBar label="Memory Utilization" value={m.latest_memory_pct} />
                <UtilizationBar label="Disk Utilization" value={m.latest_disk_pct} />
              </div>

              <div className="pt-3 border-t border-border-hairline flex items-center justify-between text-xs font-mono">
                <span className="flex items-center gap-1.5 text-ink-muted">
                  <EpistemicBadge status="inferred" />
                  Score {m.latest_anomaly_score.toFixed(2)}
                </span>
                <span className="font-semibold">
                  Est. Risk {m.estimated_risk_score.toFixed(1)}
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
