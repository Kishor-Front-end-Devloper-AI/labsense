import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CheckCircle2, Eye, ShieldCheck, Sliders, Sparkles } from "lucide-react";

import { labSenseApi } from "../lib/api";
import { useTheme } from "../lib/theme";
import { LabTelemetryChart } from "../components/charts/TelemetryCharts";
import { EpistemicBadge } from "../components/ui/EpistemicBadge";
import { LabSenseLogo } from "../components/ui/LabSenseLogo";
import { DataSourceBadge, HealthStatusPill } from "../components/ui/StatusPills";

const FALLBACK_SERIES = [
  { time: "08:00", avg_cpu: 24.5, avg_memory: 43.2, avg_disk: 52.1, max_pressure: 39.4 },
  { time: "10:00", avg_cpu: 35.8, avg_memory: 48.0, avg_disk: 53.0, max_pressure: 46.2 },
  { time: "12:00", avg_cpu: 41.2, avg_memory: 54.6, avg_disk: 54.4, max_pressure: 58.0 },
  { time: "14:00", avg_cpu: 49.4, avg_memory: 63.1, avg_disk: 55.8, max_pressure: 71.3 },
  { time: "16:00", avg_cpu: 56.2, avg_memory: 68.4, avg_disk: 56.9, max_pressure: 82.6 },
];

const WORKFLOW_STEPS = [
  { stage: "01 Observe", detail: "Ingest privacy-safe CPU, memory, disk, I/O, and uptime telemetry." },
  { stage: "02 Detect", detail: "Score time-ordered machine baselines with Isolation Forest." },
  { stage: "03 Explain", detail: "Rank contributing features against each machine's baseline IQR." },
  { stage: "04 Investigate", detail: "Weave telemetry, NLP log templates, and topology with uncertainty." },
  { stage: "05 Simulate", detail: "Test maintenance interventions safely with documented assumptions." },
  { stage: "06 Verify", detail: "Record whether suggested actions actually relieved the issue." },
  { stage: "07 Learn", detail: "Curate verified operator feedback before calibrating thresholds." },
];

export function LandingPage() {
  const { theme, toggleTheme } = useTheme();
  const { data: preview } = useQuery({
    queryKey: ["landing-preview"],
    queryFn: () => labSenseApi.getDashboard("demo"),
    retry: 1,
  });

  const series = preview?.recent_telemetry_series?.length
    ? preview.recent_telemetry_series
    : FALLBACK_SERIES;
  const topInvestigation = preview?.recent_investigations?.[0];

  return (
    <div className="min-h-screen bg-surface-base text-ink-primary">
      {/* 1. Navigation */}
      <header className="sticky top-0 z-40 border-b border-border-hairline bg-surface-base/95 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5">
            <LabSenseLogo size={30} light={theme === "dark"} />
            <span className="font-display text-xl font-medium tracking-tight">LabSense</span>
          </Link>

          <nav className="hidden md:flex items-center gap-7 text-sm text-ink-secondary">
            <a href="#how-it-works" className="hover:text-ink-primary">
              Workflow
            </a>
            <a href="#ai-transparency" className="hover:text-ink-primary">
              Explainable AI
            </a>
            <a href="#institutions" className="hover:text-ink-primary">
              Institutions
            </a>
            <a href="#privacy" className="hover:text-ink-primary">
              Privacy
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleTheme}
              className="px-2.5 py-1.5 rounded-instrument border border-border-hairline text-xs font-mono text-ink-secondary hover:border-border-strong"
            >
              {theme === "light" ? "Dark" : "Light"}
            </button>
            <Link
              to="/app/dashboard"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-instrument bg-aubergine text-porcelain text-sm font-medium hover:opacity-95"
            >
              Explore LabSense
              <ArrowRight className="h-4 w-4 text-brass" />
            </Link>
          </div>
        </div>
      </header>

      {/* 2. Hero Composition */}
      <section className="relative overflow-hidden border-b border-border-hairline instrument-grid-bg">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 py-16 lg:py-24 grid lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-6 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-instrument border border-brass/50 bg-surface-elevated text-xs font-mono uppercase tracking-widest text-ink-secondary">
              <span className="h-1.5 w-1.5 rounded-full bg-jade" />
              Royal Mineral • Quiet Lab Intelligence
            </div>

            <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-medium leading-[1.08] text-ink-primary">
              Know Your Lab Before It Breaks.
            </h1>

            <p className="text-base sm:text-lg text-ink-secondary max-w-xl leading-relaxed">
              LabSense turns computer telemetry into understandable insights, helping you detect unusual
              behaviour, investigate machine issues, and make better maintenance decisions.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                to="/app/dashboard"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-instrument bg-aubergine text-porcelain text-sm font-medium border border-brass/40 hover:opacity-95"
              >
                Explore LabSense
                <ArrowRight className="h-4 w-4 text-brass" />
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-instrument border border-border-strong bg-surface-elevated text-sm font-medium text-ink-primary hover:border-brass"
              >
                See How It Works
              </a>
            </div>

            <div className="pt-3 flex flex-wrap items-center gap-2 text-xs text-ink-muted">
              <span className="font-mono uppercase tracking-wider mr-1">Epistemic Standard:</span>
              <EpistemicBadge status="observed" />
              <EpistemicBadge status="inferred" />
              <EpistemicBadge status="possible" />
              <EpistemicBadge status="simulated" />
            </div>
          </div>

          {/* 3. Live Product Preview using real components */}
          <div className="lg:col-span-6">
            <div className="instrument-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border-hairline">
                <div>
                  <div className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                    Live Console Instrument Preview
                  </div>
                  <div className="font-display text-lg font-medium">
                    {preview?.lab_name || "CS Teaching Lab 201 — Ada Lovelace Wing"}
                  </div>
                </div>
                <DataSourceBadge mode="demo" />
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div className="p-3 rounded-instrument bg-surface-subtle border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Health Index</div>
                  <div className="font-mono text-xl font-semibold tabular-nums mt-1">
                    {preview ? `${preview.overall_health_index}` : "71.4"}
                    <span className="text-xs font-normal text-ink-muted"> /100</span>
                  </div>
                </div>
                <div className="p-3 rounded-instrument bg-surface-subtle border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Monitored</div>
                  <div className="font-mono text-xl font-semibold tabular-nums mt-1">
                    {preview ? preview.machines_monitored : 9} hosts
                  </div>
                </div>
                <div className="p-3 rounded-instrument bg-surface-subtle border border-border-hairline">
                  <div className="font-mono text-[10px] uppercase text-ink-muted">Attention</div>
                  <div className="font-mono text-xl font-semibold tabular-nums mt-1 text-oxblood">
                    {preview ? preview.machines_requiring_attention : 4} flagged
                  </div>
                </div>
              </div>

              <LabTelemetryChart data={series} height={190} />

              <div className="p-3.5 rounded-instrument border border-brass/40 bg-surface-base space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <EpistemicBadge status="possible" />
                    <span className="font-mono text-xs font-medium">
                      {topInvestigation?.machine_id || "ws-201-04"}
                    </span>
                  </div>
                  <HealthStatusPill status={topInvestigation?.severity || "critical"} />
                </div>
                <p className="text-xs text-ink-secondary leading-relaxed">
                  {topInvestigation?.leading_hypothesis ||
                    "Unreleased memory growth or lingering lab session processes — paired with supporting swap pressure and missing process-level RSS."}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4. Seven-Stage Workflow */}
      <section id="how-it-works" className="py-16 lg:py-20 border-b border-border-hairline">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 space-y-10">
          <div className="max-w-2xl space-y-3">
            <div className="font-mono text-xs uppercase tracking-widest text-brass font-semibold">
              Investigative Architecture
            </div>
            <h2 className="font-display text-3xl sm:text-4xl font-medium">
              Beyond passive CPU graphs. A complete reasoning loop.
            </h2>
            <p className="text-sm sm:text-base text-ink-secondary">
              Most monitoring tools stop at threshold alarms. LabSense separates measured observations
              from machine-learning inferences and guides operators through hypothesis testing.
            </p>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-7 gap-3">
            {WORKFLOW_STEPS.map((step) => (
              <div key={step.stage} className="instrument-card p-4 flex flex-col justify-between space-y-3">
                <div className="font-mono text-xs font-semibold text-brass uppercase tracking-wider">
                  {step.stage}
                </div>
                <p className="text-xs text-ink-secondary leading-relaxed">{step.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5 & 6. Feature Instruments + How the AI Reaches Conclusions */}
      <section id="ai-transparency" className="py-16 lg:py-20 border-b border-border-hairline bg-surface-elevated">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 grid lg:grid-cols-2 gap-10 items-start">
          <div className="space-y-4">
            <div className="font-mono text-xs uppercase tracking-widest text-brass font-semibold">
              Transparent Reasoning
            </div>
            <h2 className="font-display text-3xl font-medium">
              How LabSense reaches its conclusions without black-box guesses
            </h2>
            <p className="text-sm text-ink-secondary leading-relaxed">
              Every alert is scored using an explainable <strong>Isolation Forest</strong> trained strictly
              on chronological history (no future data leakage), paired with per-feature counterfactual
              contributions and local TF-IDF log clustering.
            </p>
            <ul className="space-y-3 pt-2 text-sm text-ink-secondary">
              <li className="flex items-start gap-2.5">
                <Eye className="h-4 w-4 text-jade mt-1 shrink-0" />
                <span>
                  <strong>Counterfactual Feature Attribution:</strong> Measures how much the anomaly score
                  normalizes if each metric returns to that machine’s median baseline.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Sparkles className="h-4 w-4 text-brass mt-1 shrink-0" />
                <span>
                  <strong>Supporting vs. Contradicting Evidence:</strong> Every candidate cause explicitly
                  states metrics that disagree and what telemetry is missing.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Sliders className="h-4 w-4 text-oxblood mt-1 shrink-0" />
                <span>
                  <strong>Safe What-If Simulation:</strong> Re-scores hypothetical RAM upgrades, workload
                  throttling, or disk cleanups using documented mathematical assumptions.
                </span>
              </li>
            </ul>
          </div>

          <div className="instrument-card p-6 bg-surface-base space-y-4">
            <div className="flex items-center justify-between border-b border-border-hairline pb-3">
              <span className="font-mono text-xs uppercase tracking-wider font-semibold">
                Sample Evidence Ledger Structure
              </span>
              <EpistemicBadge status="possible" />
            </div>
            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-instrument bg-surface-elevated border border-border-hairline">
                <div className="font-mono uppercase text-[10px] text-jade mb-1">Observed Fact</div>
                Memory utilization climbed monotonically across consecutive intervals while swap I/O elevated.
              </div>
              <div className="p-3 rounded-instrument bg-surface-elevated border border-border-hairline">
                <div className="font-mono uppercase text-[10px] text-ink-muted mb-1">Contradicting / Caveat</div>
                CPU remains moderate; legitimate interactive IDE caching cannot be ruled out without process RSS.
              </div>
              <div className="p-3 rounded-instrument bg-surface-elevated border border-border-hairline">
                <div className="font-mono uppercase text-[10px] text-brass mb-1">Missing Information</div>
                Per-process command lines and personal file paths are withheld by privacy policy.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 7 & 8. Institutions & Privacy */}
      <section id="institutions" className="py-16 lg:py-20 border-b border-border-hairline">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 grid md:grid-cols-2 gap-8">
          <div className="instrument-card p-6 space-y-4">
            <div className="font-mono text-xs uppercase tracking-widest text-brass">
              Built for Educational & Training Labs
            </div>
            <h3 className="font-display text-2xl font-medium">
              CS Teaching Labs, GPU Racks & Exam Workstations
            </h3>
            <p className="text-sm text-ink-secondary leading-relaxed">
              Run immediately in synthetic Demo Mode for exploration, upload historical CSV benchmarks from
              any classroom lab, or opt into privacy-safe local monitoring via <code>psutil</code>.
            </p>
            <div className="grid grid-cols-2 gap-3 pt-2 text-xs">
              <div className="p-3 rounded-instrument bg-surface-subtle">
                <strong>Teaching Labs</strong>
                <p className="text-ink-muted mt-1">Spot orphaned student containers before lab sessions begin.</p>
              </div>
              <div className="p-3 rounded-instrument bg-surface-subtle">
                <strong>Shared Resources</strong>
                <p className="text-ink-muted mt-1">Visualize switch topology alongside NAS & license servers.</p>
              </div>
            </div>
          </div>

          <div id="privacy" className="instrument-card p-6 space-y-4">
            <div className="flex items-center gap-2 font-mono text-xs uppercase tracking-widest text-jade">
              <ShieldCheck className="h-4 w-4" />
              Privacy & Responsible Monitoring
            </div>
            <h3 className="font-display text-2xl font-medium">
              Zero personal files, zero keystrokes, zero silent collection
            </h3>
            <ul className="space-y-2 text-sm text-ink-secondary">
              <li className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-jade shrink-0" />
                Local host collection is disabled by default and requires explicit opt-in.
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-jade shrink-0" />
                Collects aggregate utilization only — never browser history, messages, or file contents.
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-jade shrink-0" />
                Verified operator feedback goes through curation review before threshold calibration.
              </li>
            </ul>
          </div>
        </div>
      </section>

      {/* 9. Final CTA & 10. Footer */}
      <section className="py-16 bg-aubergine text-porcelain">
        <div className="max-w-5xl mx-auto px-4 sm:px-8 text-center space-y-5">
          <h2 className="font-display text-3xl sm:text-4xl font-medium">
            Inspect the Lab Console in seconds.
          </h2>
          <p className="text-sm sm:text-base text-mauve max-w-xl mx-auto">
            Explore real Isolation Forest explanations, interactive lab topology, maintenance simulation,
            and institutional PDF/CSV reporting.
          </p>
          <div className="pt-2 flex justify-center gap-3">
            <Link
              to="/app/dashboard"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-instrument bg-porcelain text-plum font-medium text-sm hover:opacity-95"
            >
              Open LabSense Console
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/app/settings"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-instrument border border-brass/50 text-porcelain text-sm hover:bg-white/5"
            >
              Configure Data Mode
            </Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-border-hairline bg-plum text-mauve py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-2 text-porcelain">
            <LabSenseLogo size={20} light />
            <span className="font-display text-base">LabSense</span>
            <span className="text-mauve font-mono ml-2">Royal Mineral — Quiet Intelligence</span>
          </div>
          <div className="flex flex-wrap items-center gap-5">
            <Link to="/app/dashboard" className="hover:text-porcelain">Dashboard</Link>
            <Link to="/app/incidents" className="hover:text-porcelain">Investigations</Link>
            <Link to="/app/simulator" className="hover:text-porcelain">Simulator</Link>
            <Link to="/app/insights" className="hover:text-porcelain">ML Evaluation</Link>
            <Link to="/app/settings" className="hover:text-porcelain">Privacy & Settings</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
