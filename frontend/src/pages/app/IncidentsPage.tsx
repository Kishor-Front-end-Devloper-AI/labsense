import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Search } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import { HealthStatusPill } from "../../components/ui/StatusPills";

export function IncidentsPage() {
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const mode = settings?.active_data_mode;
  const { data: incidents, isLoading } = useQuery({
    queryKey: ["incidents", mode, severity, statusFilter, search],
    queryFn: () =>
      labSenseApi.getIncidents({
        data_source: mode,
        severity: severity || undefined,
        status: statusFilter || undefined,
        q: search || undefined,
      }),
    enabled: Boolean(settings),
  });

  return (
    <div className="space-y-5">
      <div className="instrument-card p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="h-4 w-4 text-ink-muted absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search incident ID, machine, or summary..."
            aria-label="Search incidents"
            className="w-full pl-9 pr-3 py-1.5 rounded-instrument border border-border-hairline bg-surface-base text-sm"
          />
        </div>

        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          aria-label="Filter by severity"
          className="px-3 py-1.5 rounded-instrument border border-border-hairline bg-surface-base text-sm"
        >
          <option value="">All Severities</option>
          <option value="critical">Critical</option>
          <option value="warning">Warning</option>
          <option value="advisory">Advisory</option>
        </select>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          aria-label="Filter by status"
          className="px-3 py-1.5 rounded-instrument border border-border-hairline bg-surface-base text-sm"
        >
          <option value="">All Statuses</option>
          <option value="open">Open</option>
          <option value="investigating">Investigating</option>
          <option value="mitigated">Mitigated</option>
          <option value="resolved">Resolved</option>
          <option value="dismissed">Dismissed</option>
        </select>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="instrument-card p-5 h-28 animate-pulse bg-surface-subtle/40" />
          ))}
        </div>
      ) : !incidents || incidents.length === 0 ? (
        <div className="instrument-card p-10 text-center space-y-2">
          <h3 className="font-display text-xl">No incidents found</h3>
          <p className="text-sm text-ink-muted">
            No anomalies have escalated to incidents for the selected filter criteria.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {incidents.map((inc) => (
            <Link
              key={inc.id}
              to={`/app/incidents/${inc.id}`}
              className="instrument-card p-5 block hover:border-brass transition-colors"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-semibold">{inc.id}</span>
                  <span className="font-mono text-xs px-2 py-0.5 rounded bg-surface-subtle">
                    {inc.primary_machine_id}
                  </span>
                  <EpistemicBadge status={inc.epistemic_label} />
                </div>
                <div className="flex items-center gap-2">
                  <HealthStatusPill status={inc.severity} />
                  <HealthStatusPill status={inc.status} />
                </div>
              </div>

              <h3 className="font-display text-lg font-medium text-ink-primary">{inc.title}</h3>
              <p className="text-xs text-ink-secondary mt-1 line-clamp-2">{inc.summary}</p>

              <div className="mt-3 pt-2.5 border-t border-border-hairline flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-ink-muted">
                <span>Opened {new Date(inc.opened_at).toLocaleString()}</span>
                <span className="inline-flex items-center gap-1 text-brass">
                  Open Evidence Ledger <ArrowRight className="h-3.5 w-3.5" />
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
