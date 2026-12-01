import type { DataSourceMode } from "../../types/labsense";

export function HealthStatusPill({ status }: { status: string }) {
  const s = status.toLowerCase();
  const styles: Record<string, { bg: string; fg: string; border: string; label: string }> = {
    healthy: {
      bg: "var(--ls-jade-surface)",
      fg: "var(--ls-jade-ink)",
      border: "rgba(125,154,135,0.45)",
      label: "Healthy",
    },
    watch: {
      bg: "var(--ls-brass-surface)",
      fg: "var(--ls-brass-ink)",
      border: "rgba(194,164,109,0.5)",
      label: "Watch",
    },
    attention: {
      bg: "var(--ls-brass-surface)",
      fg: "var(--ls-brass-ink)",
      border: "var(--ls-brass)",
      label: "Attention",
    },
    warning: {
      bg: "var(--ls-brass-surface)",
      fg: "var(--ls-brass-ink)",
      border: "var(--ls-brass)",
      label: "Warning",
    },
    critical: {
      bg: "var(--ls-oxblood)",
      fg: "#F2EBDD",
      border: "var(--ls-oxblood)",
      label: "Critical",
    },
    advisory: {
      bg: "var(--ls-mauve-surface)",
      fg: "var(--ls-mauve-ink)",
      border: "rgba(184,164,183,0.45)",
      label: "Advisory",
    },
    open: {
      bg: "var(--ls-oxblood-surface)",
      fg: "var(--ls-oxblood-ink)",
      border: "rgba(113,59,74,0.45)",
      label: "Open",
    },
    investigating: {
      bg: "var(--ls-brass-surface)",
      fg: "var(--ls-brass-ink)",
      border: "rgba(194,164,109,0.5)",
      label: "Investigating",
    },
    mitigated: {
      bg: "var(--ls-jade-surface)",
      fg: "var(--ls-jade-ink)",
      border: "rgba(125,154,135,0.45)",
      label: "Mitigated",
    },
    resolved: {
      bg: "var(--ls-jade-surface)",
      fg: "var(--ls-jade-ink)",
      border: "rgba(125,154,135,0.55)",
      label: "Resolved",
    },
    dismissed: {
      bg: "var(--ls-mauve-surface)",
      fg: "var(--ls-mauve-ink)",
      border: "rgba(184,164,183,0.4)",
      label: "Dismissed",
    },
  };

  const c = styles[s] || {
    bg: "var(--ls-mauve-surface)",
    fg: "var(--ls-mauve-ink)",
    border: "var(--ls-border-hairline)",
    label: status,
  };

  return (
    <span
      className="inline-flex items-center px-2 py-0.5 rounded-instrument text-xs font-mono font-medium uppercase tracking-wider border"
      style={{ backgroundColor: c.bg, color: c.fg, borderColor: c.border }}
    >
      {c.label}
    </span>
  );
}

export function DataSourceBadge({ mode }: { mode: DataSourceMode }) {
  const labels: Record<DataSourceMode, { text: string; hint: string }> = {
    demo: {
      text: "DEMO DATASET",
      hint: "Simulated 24-hour CS Teaching Lab telemetry (non-production synthetic data)",
    },
    local: {
      text: "LOCAL AGENT (OPT-IN)",
      hint: "Privacy-safe psutil metrics captured from this host machine",
    },
    csv: {
      text: "CSV IMPORT",
      hint: "User-uploaded telemetry CSV dataset",
    },
  };
  const info = labels[mode] || labels.demo;
  return (
    <span
      title={info.hint}
      className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-instrument text-[11px] font-mono uppercase tracking-wider border"
      style={{
        backgroundColor: mode === "local" ? "var(--ls-jade-surface)" : "var(--ls-brass-surface)",
        color: mode === "local" ? "var(--ls-jade-ink)" : "var(--ls-brass-ink)",
        borderColor: mode === "local" ? "var(--ls-jade)" : "var(--ls-brass)",
      }}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {info.text}
    </span>
  );
}
