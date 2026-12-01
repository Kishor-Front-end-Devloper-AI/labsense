import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Play, ShieldAlert } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { SimulatorComparisonChart } from "../../components/charts/TelemetryCharts";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import type { SimulatorResponse } from "../../types/labsense";

export function SimulatorPage() {
  const [searchParams] = useSearchParams();
  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const { data: machines } = useQuery({
    queryKey: ["machines", settings?.active_data_mode],
    queryFn: () => labSenseApi.getMachines({ data_source: settings?.active_data_mode }),
    enabled: Boolean(settings),
  });

  const [machineId, setMachineId] = useState(searchParams.get("machineId") || "");
  const [additionalMemoryGb, setAdditionalMemoryGb] = useState(
    Number(searchParams.get("ram") || 16)
  );
  const [workloadReductionPct, setWorkloadReductionPct] = useState(
    Number(searchParams.get("workload") || 25)
  );
  const [diskCleanupPct, setDiskCleanupPct] = useState(
    Number(searchParams.get("disk") || 15)
  );
  const [scheduledMaint, setScheduledMaint] = useState(
    searchParams.get("maint") === "1"
  );
  const [result, setResult] = useState<SimulatorResponse | null>(null);

  useEffect(() => {
    if (!machineId && machines && machines.length > 0) {
      const flagged = machines.find((m) => m.health_status !== "healthy") || machines[0];
      setMachineId(flagged.id);
    }
  }, [machines, machineId]);

  const simMutation = useMutation({
    mutationFn: () =>
      labSenseApi.runSimulator({
        machine_id: machineId,
        additional_memory_gb: additionalMemoryGb,
        workload_reduction_pct: workloadReductionPct,
        disk_cleanup_pct: diskCleanupPct,
        scheduled_maintenance: scheduledMaint,
      }),
    onSuccess: (res) => setResult(res),
  });

  useEffect(() => {
    if (machineId && !result && !simMutation.isPending) {
      simMutation.mutate();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [machineId]);

  return (
    <div className="space-y-6">
      <div className="p-4 rounded-instrument border border-brass bg-surface-elevated flex items-start gap-3 text-xs text-ink-secondary">
        <ShieldAlert className="h-4 w-4 text-brass shrink-0 mt-0.5" />
        <div>
          <strong className="text-ink-primary">Safety Boundary:</strong> The What-If Simulator models
          hypothetical interventions mathematically and re-scores them with Isolation Forest. It{" "}
          <strong>never modifies real machines</strong> and never guarantees production outcomes.
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Controls Panel */}
        <div className="lg:col-span-5 instrument-card p-5 space-y-5">
          <div className="flex items-center justify-between border-b border-border-hairline pb-3">
            <h2 className="font-display text-xl font-medium">Hypothetical Parameters</h2>
            <EpistemicBadge status="simulated" />
          </div>

          <div className="space-y-4 text-sm">
            <div>
              <label className="block font-mono text-[11px] uppercase text-ink-muted mb-1">
                Target Machine
              </label>
              <select
                value={machineId}
                onChange={(e) => setMachineId(e.target.value)}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              >
                {(machines || []).map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.hostname} ({m.health_status})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <div className="flex justify-between font-mono text-xs mb-1">
                <span>Additional Available RAM</span>
                <span className="font-semibold">+{additionalMemoryGb} GB</span>
              </div>
              <input
                type="range"
                min={0}
                max={64}
                step={4}
                value={additionalMemoryGb}
                onChange={(e) => setAdditionalMemoryGb(Number(e.target.value))}
                className="w-full accent-aubergine"
              />
            </div>

            <div>
              <div className="flex justify-between font-mono text-xs mb-1">
                <span>Background Workload Reduction</span>
                <span className="font-semibold">-{workloadReductionPct}%</span>
              </div>
              <input
                type="range"
                min={0}
                max={75}
                step={5}
                value={workloadReductionPct}
                onChange={(e) => setWorkloadReductionPct(Number(e.target.value))}
                className="w-full accent-aubergine"
              />
            </div>

            <div>
              <div className="flex justify-between font-mono text-xs mb-1">
                <span>Disk Cache / Temp Cleanup</span>
                <span className="font-semibold">-{diskCleanupPct}%</span>
              </div>
              <input
                type="range"
                min={0}
                max={60}
                step={5}
                value={diskCleanupPct}
                onChange={(e) => setDiskCleanupPct(Number(e.target.value))}
                className="w-full accent-aubergine"
              />
            </div>

            <label className="flex items-center gap-2.5 text-xs pt-1 cursor-pointer">
              <input
                type="checkbox"
                checked={scheduledMaint}
                onChange={(e) => setScheduledMaint(e.target.checked)}
                className="h-4 w-4 accent-aubergine"
              />
              <span>Include scheduled preventive maintenance (buffer flush & thermal inspection)</span>
            </label>

            <button
              type="button"
              onClick={() => simMutation.mutate()}
              disabled={!machineId || simMutation.isPending}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-instrument bg-aubergine text-porcelain text-sm font-medium hover:opacity-95 disabled:opacity-50"
            >
              <Play className="h-4 w-4 text-brass" />
              {simMutation.isPending ? "Simulating..." : "Run What-If Simulation"}
            </button>

            {simMutation.error && (
              <p className="text-xs text-oxblood">{(simMutation.error as Error).message}</p>
            )}
          </div>
        </div>

        {/* Simulation Outcome */}
        <div className="lg:col-span-7 instrument-card p-5 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-hairline pb-3">
            <div>
              <h2 className="font-display text-xl font-medium">Simulated Outcome Projection</h2>
              <p className="text-xs text-ink-muted">
                {result ? result.hostname : "Select a machine and run simulation"}
              </p>
            </div>
            <EpistemicBadge status="simulated" />
          </div>

          {result ? (
            <div className="space-y-5">
              <div className="grid grid-cols-3 gap-3">
                <div className="p-3 rounded-instrument bg-surface-subtle">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Anomaly Score</div>
                  <div className="font-mono text-lg font-semibold tabular-nums mt-0.5">
                    {result.estimated_anomaly_score_before.toFixed(2)} →{" "}
                    <span className="text-jade">{result.estimated_anomaly_score_after.toFixed(2)}</span>
                  </div>
                </div>
                <div className="p-3 rounded-instrument bg-surface-subtle">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Est. Proxy Risk</div>
                  <div className="font-mono text-lg font-semibold tabular-nums mt-0.5">
                    {result.estimated_risk_before} →{" "}
                    <span className="text-jade">{result.estimated_risk_after}</span>
                  </div>
                </div>
                <div className="p-3 rounded-instrument bg-surface-subtle">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Risk Delta</div>
                  <div className="font-mono text-lg font-semibold tabular-nums mt-0.5 text-jade">
                    -{result.estimated_risk_reduction_pct}%
                  </div>
                </div>
              </div>

              <SimulatorComparisonChart data={result.comparisons} height={220} />

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-border-hairline font-mono uppercase text-[10px] text-ink-muted">
                      <th className="py-2">Metric</th>
                      <th className="py-2 text-right">Observed</th>
                      <th className="py-2 text-right">Simulated</th>
                      <th className="py-2 text-right">Delta</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border-hairline font-mono">
                    {result.comparisons.map((c) => (
                      <tr key={c.metric}>
                        <td className="py-2 font-sans font-medium">{c.metric}</td>
                        <td className="py-2 text-right tabular-nums">
                          {c.observed_before} {c.unit}
                        </td>
                        <td className="py-2 text-right tabular-nums text-jade font-semibold">
                          {c.simulated_after} {c.unit}
                        </td>
                        <td className="py-2 text-right tabular-nums">
                          {c.delta > 0 ? `+${c.delta}` : c.delta} {c.unit}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="p-3.5 rounded-instrument bg-surface-base border border-border-hairline space-y-2 text-xs">
                <div className="font-mono uppercase text-[10px] text-brass font-semibold">
                  Documented Mathematical Assumptions
                </div>
                <ul className="list-disc pl-4 space-y-1 text-ink-secondary">
                  {result.documented_assumptions.map((a, idx) => (
                    <li key={idx}>{a}</li>
                  ))}
                </ul>
                <p className="text-ink-muted italic pt-1">{result.confidence_note}</p>
              </div>
            </div>
          ) : (
            <p className="text-sm text-ink-muted py-12 text-center">
              Configure hypothetical interventions on the left to compute estimates.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
