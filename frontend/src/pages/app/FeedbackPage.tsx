import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ShieldCheck } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";

export function FeedbackPage() {
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const { data: incidents } = useQuery({
    queryKey: ["incidents", settings?.active_data_mode],
    queryFn: () => labSenseApi.getIncidents({ data_source: settings?.active_data_mode }),
    enabled: Boolean(settings),
  });

  const { data: feedbackList } = useQuery({
    queryKey: ["feedback"],
    queryFn: labSenseApi.getFeedback,
  });

  const [incidentId, setIncidentId] = useState(searchParams.get("incidentId") || "");
  const [useful, setUseful] = useState<"yes" | "partially" | "no">("yes");
  const [attempted, setAttempted] = useState<"yes" | "no" | "alternative">("yes");
  const [improved, setImproved] = useState<"improved" | "unchanged" | "worsened" | "unknown">("improved");
  const [causeConfirmed, setCauseConfirmed] = useState<"user_confirmed" | "refuted" | "inconclusive">("inconclusive");
  const [confirmedLabel, setConfirmedLabel] = useState("");
  const [notes, setNotes] = useState("");
  const [formMsg, setFormMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!incidentId && incidents && incidents.length > 0) {
      setIncidentId(incidents[0].id);
    }
  }, [incidents, incidentId]);

  const submitMutation = useMutation({
    mutationFn: () =>
      labSenseApi.submitFeedback({
        incident_id: incidentId,
        explanation_useful: useful,
        action_attempted: attempted,
        issue_improved: improved,
        cause_confirmed: causeConfirmed,
        confirmed_cause_label: confirmedLabel,
        maintenance_notes: notes,
      }),
    onSuccess: (created) => {
      setNotes("");
      setConfirmedLabel("");
      setFormMsg(
        created.quality_status === "low_quality_excluded"
          ? "Feedback logged as low-detail (excluded from calibration until detailed notes are reviewed)."
          : "Verification feedback recorded in Pending Review queue."
      );
      queryClient.invalidateQueries({ queryKey: ["feedback"] });
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
    },
    onError: (err: Error) => setFormMsg(err.message),
  });

  const govMutation = useMutation({
    mutationFn: ({
      id,
      quality_status,
      promote_to_calibration,
    }: {
      id: number;
      quality_status: "pending_review" | "verified_curated" | "low_quality_excluded";
      promote_to_calibration: boolean;
    }) => labSenseApi.governFeedback(id, { quality_status, promote_to_calibration }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["feedback"] });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!incidentId) {
      setFormMsg("Select an incident before recording feedback.");
      return;
    }
    if (causeConfirmed === "user_confirmed" && !confirmedLabel.trim()) {
      setFormMsg("Provide a confirmed cause label when marking User-Confirmed.");
      return;
    }
    submitMutation.mutate();
  };

  return (
    <div className="space-y-6">
      <div className="p-4 rounded-instrument border border-jade/50 bg-surface-elevated flex items-start gap-3 text-xs text-ink-secondary">
        <ShieldCheck className="h-4 w-4 text-jade shrink-0 mt-0.5" />
        <div>
          <strong className="text-ink-primary">Responsible Learning Gate:</strong> LabSense never
          automatically retrains ML models on unverified or low-detail feedback. Operator reports enter{" "}
          <code>pending_review</code> or <code>low_quality_excluded</code> until curated by a reviewer.
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={handleSubmit} className="lg:col-span-5 instrument-card p-5 space-y-4">
          <h2 className="font-display text-xl font-medium border-b border-border-hairline pb-2">
            Verify Maintenance Outcome
          </h2>

          <div className="space-y-3 text-sm">
            <div>
              <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                Target Incident
              </label>
              <select
                value={incidentId}
                onChange={(e) => setIncidentId(e.target.value)}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base"
              >
                {(incidents || []).map((inc) => (
                  <option key={inc.id} value={inc.id}>
                    {inc.id} — {inc.primary_machine_id}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                  Explanation Useful?
                </label>
                <select
                  value={useful}
                  onChange={(e) => setUseful(e.target.value as "yes" | "partially" | "no")}
                  className="w-full px-2.5 py-2 rounded-instrument border border-border-hairline bg-surface-base text-xs"
                >
                  <option value="yes">Yes</option>
                  <option value="partially">Partially</option>
                  <option value="no">No</option>
                </select>
              </div>
              <div>
                <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                  Action Attempted?
                </label>
                <select
                  value={attempted}
                  onChange={(e) => setAttempted(e.target.value as "yes" | "no" | "alternative")}
                  className="w-full px-2.5 py-2 rounded-instrument border border-border-hairline bg-surface-base text-xs"
                >
                  <option value="yes">Recommended Action</option>
                  <option value="alternative">Alternative Action</option>
                  <option value="no">Not Attempted</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                  Did Issue Improve?
                </label>
                <select
                  value={improved}
                  onChange={(e) =>
                    setImproved(e.target.value as "improved" | "unchanged" | "worsened" | "unknown")
                  }
                  className="w-full px-2.5 py-2 rounded-instrument border border-border-hairline bg-surface-base text-xs"
                >
                  <option value="improved">Improved</option>
                  <option value="unchanged">Unchanged</option>
                  <option value="worsened">Worsened</option>
                  <option value="unknown">Unknown</option>
                </select>
              </div>
              <div>
                <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                  Suggested Cause
                </label>
                <select
                  value={causeConfirmed}
                  onChange={(e) =>
                    setCauseConfirmed(e.target.value as "user_confirmed" | "refuted" | "inconclusive")
                  }
                  className="w-full px-2.5 py-2 rounded-instrument border border-border-hairline bg-surface-base text-xs"
                >
                  <option value="inconclusive">Inconclusive</option>
                  <option value="user_confirmed">User-Confirmed</option>
                  <option value="refuted">Refuted</option>
                </select>
              </div>
            </div>

            {causeConfirmed === "user_confirmed" && (
              <div>
                <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                  Confirmed Cause Label
                </label>
                <input
                  type="text"
                  value={confirmedLabel}
                  onChange={(e) => setConfirmedLabel(e.target.value)}
                  placeholder="e.g., Orphaned Docker compiler container memory leak"
                  className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
                />
              </div>
            )}

            <div>
              <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                Maintenance Notes (min 12 chars for calibration eligibility)
              </label>
              <textarea
                rows={3}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Describe what maintenance you ran and observed host response..."
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={submitMutation.isPending}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-instrument bg-aubergine text-porcelain text-sm font-medium"
            >
              <CheckCircle2 className="h-4 w-4 text-brass" />
              {submitMutation.isPending ? "Recording..." : "Submit Verification Feedback"}
            </button>

            {formMsg && <p className="text-xs font-mono text-ink-secondary">{formMsg}</p>}
          </div>
        </form>

        <div className="lg:col-span-7 instrument-card p-5 space-y-4">
          <h2 className="font-display text-xl font-medium border-b border-border-hairline pb-2">
            Verification & Curation Ledger ({feedbackList?.length || 0})
          </h2>

          {!feedbackList || feedbackList.length === 0 ? (
            <p className="text-sm text-ink-muted py-6">No maintenance feedback entries logged yet.</p>
          ) : (
            <div className="space-y-3">
              {feedbackList.map((fb) => (
                <div
                  key={fb.id}
                  className="p-4 rounded-instrument bg-surface-base border border-border-hairline space-y-2.5 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 font-mono">
                      <span className="font-semibold">{fb.incident_id}</span>
                      {fb.cause_confirmed === "user_confirmed" && (
                        <EpistemicBadge status="user_confirmed" />
                      )}
                      <span className="px-2 py-0.5 rounded bg-surface-subtle uppercase text-[10px]">
                        {fb.quality_status.replace(/_/g, " ")}
                      </span>
                    </div>
                    <span className="font-mono text-[11px] text-ink-muted">
                      {new Date(fb.created_at).toLocaleDateString()}
                    </span>
                  </div>

                  <div className="grid grid-cols-3 gap-2 font-mono text-[11px] text-ink-secondary">
                    <span>Useful: {fb.explanation_useful}</span>
                    <span>Attempted: {fb.action_attempted}</span>
                    <span>Outcome: {fb.issue_improved}</span>
                  </div>

                  {fb.confirmed_cause_label && (
                    <div className="font-medium text-ink-primary">
                      Confirmed cause: {fb.confirmed_cause_label}
                    </div>
                  )}
                  {fb.maintenance_notes && (
                    <p className="text-ink-secondary">{fb.maintenance_notes}</p>
                  )}

                  <div className="pt-2 border-t border-border-hairline flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[11px] text-ink-muted">
                      Calibration status:{" "}
                      <strong>{fb.used_for_calibration ? "Promoted (Curated)" : "Not yet used"}</strong>
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          govMutation.mutate({
                            id: fb.id,
                            quality_status: "verified_curated",
                            promote_to_calibration: true,
                          })
                        }
                        className="px-2.5 py-1 rounded border border-jade text-[11px] font-mono hover:bg-jade/15"
                      >
                        Verify & Promote
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          govMutation.mutate({
                            id: fb.id,
                            quality_status: "low_quality_excluded",
                            promote_to_calibration: false,
                          })
                        }
                        className="px-2.5 py-1 rounded border border-border-strong text-[11px] font-mono text-ink-muted hover:text-oxblood"
                      >
                        Exclude
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
