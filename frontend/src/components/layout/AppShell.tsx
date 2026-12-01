import React, { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  ChevronRight,
  ClipboardCheck,
  Cpu,
  FileText,
  HelpCircle,
  Menu,
  Moon,
  Network,
  Search,
  Settings,
  Sliders,
  Sun,
  User,
  X,
} from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { useTheme } from "../../lib/theme";
import { EpistemicBadge } from "../ui/EpistemicBadge";
import { LabSenseLogo } from "../ui/LabSenseLogo";
import { DataSourceBadge, HealthStatusPill } from "../ui/StatusPills";

const NAV_ITEMS = [
  { to: "/app/dashboard", label: "Dashboard", icon: Activity },
  { to: "/app/machines", label: "Machines", icon: Cpu },
  { to: "/app/incidents", label: "Incidents", icon: AlertTriangle },
  { to: "/app/insights", label: "Insights", icon: BarChart3 },
  { to: "/app/topology", label: "Topology", icon: Network },
  { to: "/app/simulator", label: "Simulator", icon: Sliders },
  { to: "/app/reports", label: "Reports", icon: FileText },
  { to: "/app/feedback", label: "Feedback", icon: ClipboardCheck },
  { to: "/app/settings", label: "Settings", icon: Settings },
];

const ROUTE_META: Array<{ prefix: string; title: string; description: string }> = [
  {
    prefix: "/app/dashboard",
    title: "Lab Intelligence Overview",
    description: "Observe overall lab health, estimated risk trends, and active investigations.",
  },
  {
    prefix: "/app/machines/",
    title: "Machine Telemetry & Diagnostics",
    description: "Inspect host telemetry history, baseline comparisons, logs, and monitoring controls.",
  },
  {
    prefix: "/app/machines",
    title: "Monitored Lab Machines",
    description: "Filter workstations, compute nodes, and shared lab resources by health and load.",
  },
  {
    prefix: "/app/incidents/",
    title: "Evidence Investigation Workspace",
    description: "Review observed symptoms, Isolation Forest evidence, candidate explanations, and uncertainty.",
  },
  {
    prefix: "/app/incidents",
    title: "Lab Incidents & Alerts",
    description: "Triage active anomalies, manage investigation states, and document resolution outcomes.",
  },
  {
    prefix: "/app/insights",
    title: "ML Insights, NLP Logs & Data Quality",
    description: "Examine Isolation Forest feature behaviour, evaluation metrics, log clusters, and cleaning logs.",
  },
  {
    prefix: "/app/topology",
    title: "Lab Relationship Topology",
    description: "Distinguish confirmed network/storage links from inferred temporal anomaly correlations.",
  },
  {
    prefix: "/app/simulator",
    title: "What-If Maintenance Simulator",
    description: "Explore hypothetical capacity and workload interventions using documented assumptions.",
  },
  {
    prefix: "/app/reports",
    title: "Diagnostic Reports & Exports",
    description: "Generate institutional lab summaries and export CSV, JSON, PDF, or printable briefs.",
  },
  {
    prefix: "/app/feedback",
    title: "Verification & Responsible Feedback",
    description: "Record real maintenance outcomes and curate verified cases without blind auto-retraining.",
  },
  {
    prefix: "/app/settings",
    title: "Lab Configuration & Data Modes",
    description: "Switch between Demo, Opt-In Local Monitoring, and CSV Import modes, thresholds, and privacy.",
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { theme, toggleTheme } = useTheme();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const { data: incidents } = useQuery({
    queryKey: ["incidents", settings?.active_data_mode],
    queryFn: () => labSenseApi.getIncidents({ data_source: settings?.active_data_mode }),
    enabled: Boolean(settings),
  });

  const { data: searchResults } = useQuery({
    queryKey: ["search", searchQuery, settings?.active_data_mode],
    queryFn: () => labSenseApi.globalSearch(searchQuery, settings?.active_data_mode),
    enabled: searchOpen && searchQuery.trim().length >= 1,
  });

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setSearchOpen(false);
        setNotifOpen(false);
        setHelpOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const meta =
    ROUTE_META.find((r) => location.pathname.startsWith(r.prefix)) || ROUTE_META[0];

  const activeIncidents = (incidents || []).filter(
    (i) => i.status === "open" || i.status === "investigating"
  );

  const pathParts = location.pathname.split("/").filter(Boolean);

  const handleThemeSwitch = async () => {
    const next = theme === "light" ? "dark" : "light";
    toggleTheme();
    try {
      await labSenseApi.updateSettings({ theme: next });
      queryClient.invalidateQueries({ queryKey: ["settings"] });
    } catch {
      // keep local theme switch responsive even if settings sync fails
    }
  };

  const handleDismissOnboarding = async () => {
    try {
      await labSenseApi.updateSettings({ onboarding_completed: true });
      queryClient.invalidateQueries({ queryKey: ["settings"] });
    } catch {
      // ignore
    }
  };

  const SidebarContent = (
    <div className="flex h-full flex-col bg-aubergine text-porcelain border-r border-white/10">
      <div className="flex items-center justify-between px-5 py-4 border-b border-white/10">
        <Link to="/" className="flex items-center gap-2.5 group">
          <LabSenseLogo size={28} light />
          <div>
            <div className="font-display text-lg font-medium tracking-tight leading-none text-porcelain">
              LabSense
            </div>
            <div className="font-mono text-[10px] uppercase tracking-widest text-mauve mt-0.5">
              Royal Mineral
            </div>
          </div>
        </Link>
        <button
          type="button"
          className="lg:hidden p-1.5 rounded-instrument text-mauve hover:text-porcelain"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="px-4 py-3 border-b border-white/10">
        <div className="text-[10px] font-mono uppercase tracking-widest text-mauve mb-1.5">
          Active Data Mode
        </div>
        <DataSourceBadge mode={settings?.active_data_mode || "demo"} />
      </div>

      <nav aria-label="Primary Sidebar" className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center justify-between px-3 py-2 rounded-instrument text-sm transition-colors ${
                  isActive
                    ? "bg-plum text-porcelain border border-brass/50 font-medium"
                    : "text-mauve hover:text-porcelain hover:bg-white/5 border border-transparent"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span className="flex items-center gap-2.5">
                    <Icon className={`h-4 w-4 ${isActive ? "text-brass" : "text-mauve"}`} />
                    {item.label}
                  </span>
                  {item.to === "/app/incidents" && activeIncidents.length > 0 && (
                    <span className="font-mono text-[11px] px-1.5 py-0.5 rounded-instrument bg-oxblood text-porcelain">
                      {activeIncidents.length}
                    </span>
                  )}
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="p-4 border-t border-white/10 text-xs text-mauve space-y-2">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-2 text-porcelain">
            <User className="h-3.5 w-3.5 text-brass" />
            Lab Operator
          </span>
          <span className="font-mono text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-white/10">
            Local
          </span>
        </div>
        <p className="text-[11px] leading-relaxed text-mauve/90">
          Privacy-first telemetry. Local agent is{" "}
          <span className="text-porcelain font-medium">
            {settings?.local_monitoring_enabled ? "active (opt-in)" : "disabled"}
          </span>
          .
        </p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-surface-base text-ink-primary">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 no-print">{SidebarContent}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden no-print">
          <div
            className="fixed inset-0 bg-plum/70"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 h-full">{SidebarContent}</aside>
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Top Instrument Bar */}
        <header className="sticky top-0 z-30 border-b border-border-hairline bg-surface-elevated/95 backdrop-blur-sm no-print">
          <div className="px-4 sm:px-6 h-14 flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <button
                type="button"
                className="lg:hidden p-1.5 rounded-instrument border border-border-hairline text-ink-primary"
                onClick={() => setMobileOpen(true)}
                aria-label="Open navigation menu"
              >
                <Menu className="h-5 w-5" />
              </button>

              {/* Breadcrumbs */}
              <nav aria-label="Breadcrumb" className="hidden sm:flex items-center gap-1.5 text-xs font-mono text-ink-muted truncate">
                <Link to="/" className="hover:text-ink-primary">
                  LabSense
                </Link>
                {pathParts.map((part, i) => (
                  <React.Fragment key={`${part}-${i}`}>
                    <ChevronRight className="h-3.5 w-3.5 opacity-60" />
                    <span className={i === pathParts.length - 1 ? "text-ink-primary font-medium" : ""}>
                      {part}
                    </span>
                  </React.Fragment>
                ))}
              </nav>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setSearchOpen(true)}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-instrument border border-border-hairline bg-surface-base text-xs text-ink-secondary hover:border-border-strong"
                aria-label="Search machines and incidents"
              >
                <Search className="h-3.5 w-3.5" />
                <span className="hidden md:inline">Search lab...</span>
                <kbd className="hidden md:inline font-mono text-[10px] px-1 rounded bg-surface-subtle">
                  Ctrl+K
                </kbd>
              </button>

              {/* Notifications */}
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setNotifOpen((p) => !p)}
                  className="relative p-2 rounded-instrument border border-border-hairline bg-surface-base hover:border-border-strong"
                  aria-label="Notifications"
                >
                  <Bell className="h-4 w-4 text-ink-secondary" />
                  {activeIncidents.length > 0 && (
                    <span className="absolute -top-1 -right-1 h-4 min-w-4 px-1 rounded-full bg-oxblood text-porcelain font-mono text-[10px] flex items-center justify-center">
                      {activeIncidents.length}
                    </span>
                  )}
                </button>

                {notifOpen && (
                  <div
                    className="absolute right-0 mt-2 w-80 instrument-card p-3 z-40"
                    style={{ boxShadow: "var(--ls-shadow-popover)" }}
                  >
                    <div className="flex items-center justify-between pb-2 mb-2 border-b border-border-hairline">
                      <span className="font-mono text-xs uppercase tracking-wider font-semibold">
                        Active Alerts ({activeIncidents.length})
                      </span>
                      <button
                        type="button"
                        onClick={() => setNotifOpen(false)}
                        className="text-xs text-ink-muted hover:text-ink-primary"
                      >
                        Close
                      </button>
                    </div>
                    {activeIncidents.length === 0 ? (
                      <p className="text-xs text-ink-muted py-3">
                        No open or investigating incidents in the current data mode.
                      </p>
                    ) : (
                      <div className="space-y-2 max-h-64 overflow-y-auto">
                        {activeIncidents.slice(0, 5).map((inc) => (
                          <button
                            key={inc.id}
                            type="button"
                            onClick={() => {
                              setNotifOpen(false);
                              navigate(`/app/incidents/${inc.id}`);
                            }}
                            className="w-full text-left p-2 rounded-instrument border border-border-hairline hover:border-brass transition-colors"
                          >
                            <div className="flex items-center justify-between gap-2 mb-1">
                              <span className="font-mono text-[11px] font-medium">{inc.id}</span>
                              <HealthStatusPill status={inc.severity} />
                            </div>
                            <div className="text-xs text-ink-secondary line-clamp-2">{inc.title}</div>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Theme Toggle */}
              <button
                type="button"
                onClick={handleThemeSwitch}
                className="p-2 rounded-instrument border border-border-hairline bg-surface-base hover:border-border-strong"
                aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
                title={`Current theme: ${theme}`}
              >
                {theme === "light" ? (
                  <Moon className="h-4 w-4 text-ink-secondary" />
                ) : (
                  <Sun className="h-4 w-4 text-brass" />
                )}
              </button>

              {/* Contextual Help */}
              <button
                type="button"
                onClick={() => setHelpOpen(true)}
                className="p-2 rounded-instrument border border-border-hairline bg-surface-base hover:border-border-strong"
                aria-label="Open epistemic & workflow help"
              >
                <HelpCircle className="h-4 w-4 text-ink-secondary" />
              </button>
            </div>
          </div>
        </header>

        {/* First-Run Onboarding Banner */}
        {settings && !settings.onboarding_completed && (
          <div className="mx-4 sm:mx-6 mt-4 p-4 rounded-panel border border-brass/60 bg-surface-elevated flex flex-col sm:flex-row sm:items-center justify-between gap-3 no-print">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs uppercase tracking-wider text-brass font-semibold">
                  First-Run Guide
                </span>
                <DataSourceBadge mode={settings.active_data_mode} />
              </div>
              <p className="text-sm text-ink-secondary">
                You are viewing <strong>CS Teaching Lab 201</strong> in Demo Mode. Start by inspecting an
                incident investigation, test a maintenance action in the Simulator, or switch to opt-in Local
                Monitoring / CSV Import under Settings.
              </p>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <Link
                to="/app/incidents"
                className="px-3 py-1.5 rounded-instrument bg-aubergine text-porcelain text-xs font-medium hover:opacity-95"
              >
                Investigate Incidents
              </Link>
              <button
                type="button"
                onClick={handleDismissOnboarding}
                className="px-3 py-1.5 rounded-instrument border border-border-strong text-xs text-ink-secondary hover:text-ink-primary"
              >
                Dismiss
              </button>
            </div>
          </div>
        )}

        {/* Page Title Header */}
        <div className="px-4 sm:px-6 pt-6 pb-4 border-b border-border-hairline">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
            <div>
              <h1 className="font-display text-2xl sm:text-3xl font-medium text-ink-primary">
                {meta.title}
              </h1>
              <p className="text-sm text-ink-muted mt-1">{meta.description}</p>
            </div>
            <div className="flex items-center gap-2 text-xs text-ink-muted font-mono">
              <span>{settings?.lab_name || "CS Teaching Lab 201"}</span>
            </div>
          </div>
        </div>

        {/* Route Content */}
        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>

      {/* Global Search Modal */}
      {searchOpen && (
        <div className="fixed inset-0 z-50 flex items-start justify-center pt-20 px-4 bg-plum/60 no-print">
          <div className="w-full max-w-lg instrument-card p-4" style={{ boxShadow: "var(--ls-shadow-popover)" }}>
            <div className="flex items-center gap-2 pb-3 border-b border-border-hairline">
              <Search className="h-4 w-4 text-ink-muted" />
              <input
                autoFocus
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search machines, hostnames, or incident IDs..."
                className="w-full bg-transparent text-sm text-ink-primary focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setSearchOpen(false)}
                className="text-xs font-mono text-ink-muted hover:text-ink-primary"
              >
                ESC
              </button>
            </div>

            <div className="mt-3 space-y-3 max-h-72 overflow-y-auto">
              {!searchQuery.trim() && (
                <p className="text-xs text-ink-muted">
                  Type a machine ID (e.g., <code>ws-201-04</code>, <code>gpu-201-02</code>) or incident keyword.
                </p>
              )}
              {searchResults && searchResults.machines.length === 0 && searchResults.incidents.length === 0 && (
                <p className="text-xs text-ink-muted">No matching machines or incidents found.</p>
              )}
              {searchResults && searchResults.machines.length > 0 && (
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted mb-1">
                    Machines
                  </div>
                  <div className="space-y-1">
                    {searchResults.machines.map((m) => (
                      <button
                        key={m.id}
                        type="button"
                        onClick={() => {
                          setSearchOpen(false);
                          navigate(m.path);
                        }}
                        className="w-full flex items-center justify-between px-2.5 py-2 rounded-instrument hover:bg-surface-subtle text-left text-sm"
                      >
                        <span className="font-mono text-xs">{m.label}</span>
                        <HealthStatusPill status={m.status} />
                      </button>
                    ))}
                  </div>
                </div>
              )}
              {searchResults && searchResults.incidents.length > 0 && (
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted mb-1">
                    Incidents
                  </div>
                  <div className="space-y-1">
                    {searchResults.incidents.map((inc) => (
                      <button
                        key={inc.id}
                        type="button"
                        onClick={() => {
                          setSearchOpen(false);
                          navigate(inc.path);
                        }}
                        className="w-full flex items-center justify-between px-2.5 py-2 rounded-instrument hover:bg-surface-subtle text-left text-xs gap-2"
                      >
                        <span className="truncate">{inc.label}</span>
                        <HealthStatusPill status={inc.status} />
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Contextual Help Drawer */}
      {helpOpen && (
        <div className="fixed inset-0 z-50 flex justify-end bg-plum/60 no-print">
          <div className="w-full max-w-md h-full bg-surface-elevated border-l border-border-hairline p-6 overflow-y-auto space-y-5">
            <div className="flex items-center justify-between border-b border-border-hairline pb-3">
              <h2 className="font-display text-xl font-medium">Quiet Intelligence Guide</h2>
              <button
                type="button"
                onClick={() => setHelpOpen(false)}
                className="p-1 rounded-instrument hover:bg-surface-subtle"
                aria-label="Close help drawer"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="space-y-3 text-sm text-ink-secondary">
              <p>
                LabSense distinguishes strictly between measured facts, statistical/ML inferences, candidate
                hypotheses, what-if estimates, and human confirmations:
              </p>
              <div className="space-y-2.5">
                <div className="p-2.5 rounded-instrument border border-border-hairline">
                  <EpistemicBadge status="observed" />
                  <p className="text-xs mt-1.5">
                    Raw or cleaned telemetry readings (CPU, memory, disk, uptime) and parsed log timestamps.
                  </p>
                </div>
                <div className="p-2.5 rounded-instrument border border-border-hairline">
                  <EpistemicBadge status="inferred" />
                  <p className="text-xs mt-1.5">
                    Isolation Forest anomaly scores, feature deviations, and temporal topology correlations.
                  </p>
                </div>
                <div className="p-2.5 rounded-instrument border border-border-hairline">
                  <EpistemicBadge status="possible" />
                  <p className="text-xs mt-1.5">
                    Ranked candidate causes paired with supporting evidence, contradicting evidence, and gaps.
                  </p>
                </div>
                <div className="p-2.5 rounded-instrument border border-border-hairline">
                  <EpistemicBadge status="simulated" />
                  <p className="text-xs mt-1.5">
                    Counterfactual estimates computed from documented equations without modifying real machines.
                  </p>
                </div>
                <div className="p-2.5 rounded-instrument border border-border-hairline">
                  <EpistemicBadge status="user_confirmed" />
                  <p className="text-xs mt-1.5">
                    Causes verified directly by a lab operator after physical or software inspection.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
