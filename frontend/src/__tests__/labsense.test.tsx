import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { ThemeProvider } from "../lib/theme";
import { EpistemicBadge } from "../components/ui/EpistemicBadge";
import { LandingPage } from "../pages/LandingPage";
import { AppRoutes } from "../App";
import { FeedbackPage } from "../pages/app/FeedbackPage";

function renderWithProviders(ui: React.ReactElement, initialRoute = "/") {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <ThemeProvider>
        <MemoryRouter initialEntries={[initialRoute]}>{ui}</MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

const MOCK_SETTINGS = {
  id: 1,
  lab_name: "CS Teaching Lab 201",
  active_data_mode: "demo",
  local_monitoring_enabled: false,
  local_collection_interval_sec: 15,
  cpu_warning_threshold: 85,
  memory_warning_threshold: 85,
  disk_warning_threshold: 88,
  anomaly_sensitivity: 0.08,
  retention_days: 30,
  privacy_collect_network: true,
  privacy_collect_service_health: false,
  theme: "light",
  onboarding_completed: false,
  detail_level: "plain",
  updated_at: "2026-12-01T08:00:00Z",
};

const MOCK_DASHBOARD = {
  active_data_mode: "demo",
  lab_name: "CS Teaching Lab 201",
  overall_health_index: 72.5,
  overall_health_label: "Elevated Watch",
  machines_monitored: 9,
  machines_requiring_attention: 3,
  active_incidents_count: 2,
  anomalies_detected_24h: 12,
  recent_telemetry_series: [
    { time: "08:00", avg_cpu: 24.5, avg_memory: 44.0, avg_disk: 52.0, max_pressure: 41.0 },
  ],
  risk_trend_series: [
    { machine: "ws-201-04", estimated_risk: 81.2, anomaly_score: 86.0, status: "critical" },
  ],
  recent_investigations: [
    {
      incident_id: "INC-2026-001",
      title: "ws-201-04 memory climb",
      machine_id: "ws-201-04",
      severity: "critical",
      status: "investigating",
      epistemic_label: "inferred",
      leading_hypothesis: "Unreleased memory growth",
      confidence: 0.82,
    },
  ],
  recommended_next_actions: [],
  machines_snapshot: [
    {
      id: "ws-201-04",
      lab_id: "lab-cs-201",
      hostname: "ws-201-04.lab.edu",
      role: "student_workstation",
      os_name: "Ubuntu 24.04 LTS",
      cpu_model: "Intel Core i7",
      cpu_cores: 12,
      total_memory_gb: 16,
      total_disk_gb: 512,
      ip_address: "10.24.201.14",
      switch_port: "SW-201-A:Gi1/0/4",
      health_status: "critical",
      monitoring_enabled: true,
      data_source: "demo",
      last_seen_at: "2026-12-01T08:00:00Z",
      latest_cpu_pct: 52.0,
      latest_memory_pct: 94.0,
      latest_disk_pct: 55.0,
      latest_anomaly_score: 0.86,
      estimated_risk_score: 81.2,
      configuration_json: {},
    },
  ],
  data_quality_summary: null,
};

const MOCK_INCIDENTS = [
  {
    id: "INC-2026-001",
    lab_id: "lab-cs-201",
    primary_machine_id: "ws-201-04",
    related_machine_ids_json: [],
    title: "ws-201-04.lab.edu: Unreleased memory growth",
    summary: "Memory climbed steadily",
    severity: "critical",
    status: "investigating",
    data_source: "demo",
    opened_at: "2026-12-01T08:00:00Z",
    updated_at: "2026-12-01T08:00:00Z",
    resolved_at: null,
    resolution_notes: "",
    confirmed_cause: null,
    epistemic_label: "inferred",
  },
];

describe("LabSense Frontend Suite", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        let payload: unknown = {};
        if (url.includes("/api/settings")) payload = MOCK_SETTINGS;
        else if (url.includes("/api/dashboard")) payload = MOCK_DASHBOARD;
        else if (url.includes("/api/incidents")) payload = MOCK_INCIDENTS;
        else if (url.includes("/api/feedback")) payload = [];
        return {
          ok: true,
          status: 200,
          json: async () => payload,
        } as Response;
      })
    );
  });

  it("renders EpistemicBadge labels cleanly", () => {
    render(
      <div>
        <EpistemicBadge status="observed" />
        <EpistemicBadge status="inferred" />
        <EpistemicBadge status="possible" />
        <EpistemicBadge status="simulated" />
        <EpistemicBadge status="user_confirmed" />
      </div>
    );
    expect(screen.getByText("Observed")).toBeInTheDocument();
    expect(screen.getByText("Inferred")).toBeInTheDocument();
    expect(screen.getByText("Possible")).toBeInTheDocument();
    expect(screen.getByText("Simulated")).toBeInTheDocument();
    expect(screen.getByText("User-Confirmed")).toBeInTheDocument();
  });

  it("renders the Landing Page with required hero copy and workflow", () => {
    renderWithProviders(<LandingPage />, "/");
    expect(screen.getByText("Know Your Lab Before It Breaks.")).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /Explore LabSense/i }).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole("link", { name: /See How It Works/i })).toBeInTheDocument();
    expect(screen.getByText("01 Observe")).toBeInTheDocument();
    expect(screen.getByText("07 Learn")).toBeInTheDocument();
  });

  it("navigates inside AppShell and toggles Royal Mineral theme", async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppRoutes />, "/app/dashboard");

    await waitFor(() => {
      expect(screen.getByText("Lab Intelligence Overview")).toBeInTheDocument();
      expect(screen.getByText(/72\.5/)).toBeInTheDocument();
    });
    expect(screen.getAllByText("DEMO DATASET").length).toBeGreaterThanOrEqual(1);

    const themeBtn = screen.getByRole("button", { name: /Switch to dark theme/i });
    await user.click(themeBtn);
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
  });

  it("validates Feedback form requires confirmed cause label when user_confirmed is chosen", async () => {
    const user = userEvent.setup();
    renderWithProviders(<FeedbackPage />, "/app/feedback");

    await waitFor(() => {
      expect(screen.getByText("Verify Maintenance Outcome")).toBeInTheDocument();
    });

    const selects = screen.getAllByRole("combobox");
    await user.selectOptions(selects[4], "user_confirmed");
    await user.click(screen.getByRole("button", { name: /Submit Verification Feedback/i }));

    expect(
      screen.getByText(/Provide a confirmed cause label when marking User-Confirmed/i)
    ).toBeInTheDocument();
  });
});
