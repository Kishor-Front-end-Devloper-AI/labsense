import type { EpistemicStatus } from "../../types/labsense";

const META: Record<
  EpistemicStatus,
  { label: string; title: string; style: React.CSSProperties }
> = {
  observed: {
    label: "Observed",
    title: "Directly measured host metric or recorded log event",
    style: {
      backgroundColor: "var(--ls-jade-surface)",
      color: "var(--ls-jade-ink)",
      borderColor: "rgba(125, 154, 135, 0.45)",
    },
  },
  inferred: {
    label: "Inferred",
    title: "Derived by Isolation Forest anomaly scoring or temporal correlation",
    style: {
      backgroundColor: "var(--ls-mauve-surface)",
      color: "var(--ls-mauve-ink)",
      borderColor: "rgba(184, 164, 183, 0.45)",
    },
  },
  possible: {
    label: "Possible",
    title: "Candidate explanation supported by evidence; not yet proven root cause",
    style: {
      backgroundColor: "var(--ls-brass-surface)",
      color: "var(--ls-brass-ink)",
      borderColor: "rgba(194, 164, 109, 0.5)",
    },
  },
  simulated: {
    label: "Simulated",
    title: "What-if mathematical estimate based on documented assumptions; never guaranteed",
    style: {
      backgroundColor: "var(--ls-brass-surface)",
      color: "var(--ls-brass-ink)",
      borderStyle: "dashed",
      borderColor: "var(--ls-brass)",
    },
  },
  user_confirmed: {
    label: "User-Confirmed",
    title: "Verified by an operator or lab technician via investigation feedback",
    style: {
      backgroundColor: "var(--ls-aubergine)",
      color: "var(--ls-porcelain)",
      borderColor: "var(--ls-brass)",
    },
  },
};

export function EpistemicBadge({
  status,
  customLabel,
}: {
  status: EpistemicStatus;
  customLabel?: string;
}) {
  const cfg = META[status] || META.inferred;
  return (
    <span className="epistemic-badge" style={cfg.style} title={cfg.title}>
      <span
        aria-hidden="true"
        className="inline-block h-1.5 w-1.5 rounded-full"
        style={{ backgroundColor: "currentColor" }}
      />
      {customLabel || cfg.label}
    </span>
  );
}
