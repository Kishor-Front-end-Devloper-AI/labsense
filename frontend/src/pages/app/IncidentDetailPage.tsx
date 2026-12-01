import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, ClipboardCheck, HelpCircle, Sliders } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import { HealthStatusPill } from "../../components/ui/StatusPills";
import type { IncidentStatus } from "../../types/labsense";

export function IncidentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();

  const { data: inc, isLoading, error } = useQuery({
    queryKey: ["incident", id],
    queryFn: () => labSenseApi.getIncidentDetail(id!),
    enabled: Boolean(id),
  });

  const [status, setStatus] = useState<IncidentStatus>("open");
  const [notes, setNotes] = useState("");
  const [confirmedCause, setConfirmedCause] = useState("");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (inc) {
      setStatus(inc.status);
      setNotes(inc.resolution_notes || "");
      setConfirmedCause(inc.confirmed_cause || "");
    }
  }, [inc]);

  const updateMutation = useMutation({
    mutationFn: () =>
      labSenseApi.updateIncident(id!, {
        status,
        resolution_notes: notes,
        confirmed_cause: confirmedCause,
      }),
    onSuccess: () => {
      setSavedMsg("Incident status and investigation notes saved.");
      queryClient.invalidateQueries({ queryKey: ["incident", id] });
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  if (isLoading) {
    return <div className="instrument-card p-6 h-96 animate-pulse bg-surface-subtle/40" />;
  }

  if (error || !inc) {
    return (
      <div className="instrument-card p-6 space-y-3">
        <p className="text-sm text-oxblood">Incident could not be loaded.</p>
        <Link to="/app/incidents" className="text-xs font-mono text-brass hover:underline">
          ← Back to Incidents
        </Link>
      </div>
    );
  }

  const inv = inc.investigation;
  const primaryAnom = inc.anomalies.find((a) => a.is_anomaly) || inc.anomalies[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/app/incidents"
          className="inline-flex items-center gap-1.5 text-xs font-mono text-ink-muted hover:text-ink-primary"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Incidents
        </Link>

        <div className="flex items-center gap-2">
          <Link
            to={`/app/feedback?incidentId=${encodeURIComponent(inc.id)}`}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-instrument border border-border-strong text-xs font-medium hover:border-brass"
          >
            <ClipboardCheck className="h-3.5 w-3.5 text-jade" />
            Record Outcome Feedback
          </Link>
          <Link
            to={`/app/machines/${encodeURIComponent(inc.primary_machine_id)}`}
            className="px-3 py-1.5 rounded-instrument bg-aubergine text-porcelain text-xs font-medium"
          >
            Inspect {inc.primary_machine_id}
          </Link>
        </div>
      </div>

      {/* Incident Header + Plain-Language Summary */}
      <div className="instrument-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs font-semibold">{inc.id}</span>
            <EpistemicBadge status={inc.epistemic_label} />
            <HealthStatusPill status={inc.severity} />
            <HealthStatusPill status={inc.status} />
          </div>
          <span className="font-mono text-xs text-ink-muted">
            Opened {new Date(inc.opened_at).toLocaleString()}
          </span>
        </div>

        <h2 className="font-display text-2xl font-medium">{inc.title}</h2>
        <p className="text-sm text-ink-secondary leading-relaxed">
          {inv?.plain_language_summary || inc.summary}
        </p>

        {inv?.uncertainty_notes && (
          <div className="p-3.5 rounded-instrument border border-brass/50 bg-surface-subtle text-xs text-ink-secondary flex items-start gap-2.5">
            <HelpCircle className="h-4 w-4 text-brass shrink-0 mt-0.5" />
            <span>{inv.uncertainty_notes}</span>
          </div>
        )}
      </div>

      {/* Observed Symptoms vs. Inferred ML Evidence */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="instrument-card p-5 space-y-3">
          <div className="flex items-center justify-between border-b border-border-hairline pb-2.5">
            <h3 className="font-display text-lg font-medium">Observed Symptoms</h3>
            <EpistemicBadge status="observed" />
          </div>
          {!inv || inv.observed_symptoms_json.length === 0 ? (
            <p className="text-xs text-ink-muted">No measured symptom statements attached.</p>
          ) : (
            <ul className="space-y-2.5">
              {inv.observed_symptoms_json.map((sym) => (
                <li key={sym.id} className="p-3 rounded-instrument bg-surface-base border border-border-hairline text-xs space-y-1">
                  <div className="font-medium text-ink-primary">{sym.statement}</div>
                  <div className="font-mono text-[10px] text-ink-muted">
                    Measured at {new Date(sym.timestamp).toLocaleString()}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="instrument-card p-5 space-y-3">
          <div className="flex items-center justify-between border-b border-border-hairline pb-2.5">
            <h3 className="font-display text-lg font-medium">ML & Correlation Evidence</h3>
            <EpistemicBadge status="inferred" />
          </div>
          {inv?.relevant_evidence_json.map((ev, idx) => (
            <div key={idx} className="p-3 rounded-instrument bg-surface-base border border-border-hairline text-xs space-y-1">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono font-semibold text-ink-primary">{ev.source}</span>
                <EpistemicBadge status={ev.epistemic_status} />
              </div>
              <p className="text-ink-secondary">{ev.detail}</p>
            </div>
          ))}

          {primaryAnom && primaryAnom.feature_contributions_json.length > 0 && (
            <div className="pt-2 space-y-2">
              <div className="font-mono text-[11px] uppercase text-ink-muted">
                Top Isolation Forest Feature Drivers
              </div>
              {primaryAnom.feature_contributions_json.slice(0, 3).map((fc) => (
                <div key={fc.feature} className="flex items-center justify-between text-xs font-mono">
                  <span>{fc.label}</span>
                  <span>
                    {fc.observed} vs base {fc.baseline_median} ({fc.contribution_pct}%)
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Candidate Explanations Matrix */}
      <div className="instrument-card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-hairline pb-3">
          <div>
            <h3 className="font-display text-xl font-medium">Possible Explanations & Uncertainty</h3>
            <p className="text-xs text-ink-muted">
              Ranked candidate hypotheses showing both supporting evidence and contradicting observations
            </p>
          </div>
          <EpistemicBadge status="possible" />
        </div>

        <div className="grid md:grid-cols-2 gap-4">
          {inv?.possible_explanations_json.map((hyp) => (
            <div
              key={hyp.id}
              className="p-4 rounded-instrument border border-border-hairline bg-surface-base space-y-3"
            >
              <div className="flex items-start justify-between gap-2">
                <h4 className="font-medium text-sm text-ink-primary">{hyp.title}</h4>
                <EpistemicBadge status={hyp.epistemic_status} />
              </div>

              <div className="flex items-center gap-3 text-xs font-mono">
                <span>Confidence: {Math.round(hyp.confidence_score * 100)}% ({hyp.confidence_label})</span>
                <div className="flex-1 h-1.5 rounded-full bg-surface-subtle overflow-hidden">
                  <div
                    className="h-full bg-brass"
                    style={{ width: `${Math.round(hyp.confidence_score * 100)}%` }}
                  />
                </div>
              </div>

              <div className="space-y-1.5 text-xs">
                <div className="font-mono text-[10px] uppercase text-jade font-semibold">
                  Supporting Evidence
                </div>
                <ul className="list-disc pl-4 space-y-1 text-ink-secondary">
                  {hyp.supporting_evidence.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
              </div>

              <div className="space-y-1.5 text-xs">
                <div className="font-mono text-[10px] uppercase text-oxblood font-semibold">
                  Evidence Against / Caveats
                </div>
                <ul className="list-disc pl-4 space-y-1 text-ink-secondary">
                  {hyp.contradicting_evidence.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>

              <div className="space-y-1 text-xs pt-2 border-t border-border-hairline">
                <div className="font-mono text-[10px] uppercase text-ink-muted">
                  Missing Information
                </div>
                <ul className="list-disc pl-4 space-y-0.5 text-ink-muted">
                  {hyp.missing_information.map((m, i) => (
                    <li key={i}>{m}</li>
                  ))}
                </ul>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Recommendations, Logs & Incident Management */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 instrument-card p-5 space-y-4">
          <h3 className="font-display text-lg font-medium">Suggested Investigation & Simulator Steps</h3>
          {inv?.recommended_next_step && (
            <p className="text-xs text-ink-secondary p-3 rounded bg-surface-subtle">
              <strong>Next Step:</strong> {inv.recommended_next_step}
            </p>
          )}
          <div className="space-y-3">
            {inc.recommendations.map((rec) => {
              const p = rec.simulator_preset_json || {};
              return (
                <div key={rec.id} className="p-3.5 rounded-instrument border border-border-hairline space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">{rec.title}</span>
                    <span className="font-mono text-[11px] uppercase text-brass">{rec.priority}</span>
                  </div>
                  <p className="text-xs text-ink-secondary">{rec.rationale}</p>
                  <Link
                    to={`/app/simulator?machineId=${encodeURIComponent(
                      p.machine_id || rec.machine_id
                    )}&ram=${p.additional_memory_gb || 0}&workload=${
                      p.workload_reduction_pct || 0
                    }&disk=${p.disk_cleanup_pct || 0}&maint=${p.scheduled_maintenance ? "1" : "0"}`}
                    className="inline-flex items-center gap-1.5 text-xs font-mono text-brass hover:underline"
                  >
                    <Sliders className="h-3.5 w-3.5" />
                    Test This Intervention in Simulator
                  </Link>
                </div>
              );
            })}
          </div>

          {inc.logs.length > 0 && (
            <div className="pt-3 border-t border-border-hairline space-y-2">
              <div className="font-mono text-xs uppercase text-ink-muted">Timeline Log Events</div>
              <div className="space-y-1.5 max-h-48 overflow-y-auto">
                {inc.logs.map((lg) => (
                  <div key={lg.id} className="p-2 rounded bg-surface-base border border-border-hairline text-[11px] font-mono">
                    <span className="text-ink-muted mr-2">
                      {new Date(lg.timestamp).toLocaleTimeString()}
                    </span>
                    <span className="uppercase text-oxblood font-semibold mr-2">[{lg.severity}]</span>
                    {lg.raw_message}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="lg:col-span-5 instrument-card p-5 space-y-4">
          <h3 className="font-display text-lg font-medium border-b border-border-hairline pb-2">
            Incident Status & Resolution
          </h3>
          <div className="space-y-3 text-sm">
            <div>
              <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                Incident Lifecycle Status
              </label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as IncidentStatus)}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              >
                <option value="open">Open</option>
                <option value="investigating">Investigating</option>
                <option value="mitigated">Mitigated</option>
                <option value="resolved">Resolved</option>
                <option value="dismissed">Dismissed (False Positive)</option>
              </select>
            </div>

            <div>
              <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                Operator-Confirmed Cause (Optional — promotes to User-Confirmed)
              </label>
              <input
                type="text"
                value={confirmedCause}
                onChange={(e) => setConfirmedCause(e.target.value)}
                placeholder="Leave blank unless physically verified"
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </div>

            <div>
              <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                Resolution & Inspection Notes
              </label>
              <textarea
                rows={4}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Document findings, physical inspection steps, or maintenance performed..."
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </div>

            <button
              type="button"
              onClick={() => updateMutation.mutate()}
              disabled={updateMutation.isPending}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-instrument bg-aubergine text-porcelain text-sm font-medium hover:opacity-95"
            >
              <CheckCircle2 className="h-4 w-4 text-brass" />
              {updateMutation.isPending ? "Saving..." : "Save Investigation Status"}
            </button>
            {savedMsg && <p className="text-xs text-jade font-mono">{savedMsg}</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
