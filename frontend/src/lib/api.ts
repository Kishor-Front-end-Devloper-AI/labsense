import type {
  DashboardSummary,
  DataSourceMode,
  FeedbackRecord,
  Incident,
  IncidentDetail,
  InsightsResponse,
  Machine,
  MachineDetail,
  ReportRecord,
  SimulatorResponse,
  TopologyResponse,
  UserSettings,
} from "../types/labsense";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "") + "/api";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...(init?.headers as Record<string, string> | undefined),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errJson = await response.json();
      if (errJson?.detail) detail = String(errJson.detail);
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

export const labSenseApi = {
  getHealth: () => apiFetch<{ status: string; active_data_mode: DataSourceMode }>("/health"),
  getDashboard: (dataSource?: DataSourceMode) =>
    apiFetch<DashboardSummary>(`/dashboard${dataSource ? `?data_source=${dataSource}` : ""}`),
  getMachines: (params?: { data_source?: DataSourceMode; status?: string; role?: string; q?: string }) => {
    const sp = new URLSearchParams();
    if (params?.data_source) sp.set("data_source", params.data_source);
    if (params?.status) sp.set("status", params.status);
    if (params?.role) sp.set("role", params.role);
    if (params?.q) sp.set("q", params.q);
    const qs = sp.toString();
    return apiFetch<Machine[]>(`/machines${qs ? `?${qs}` : ""}`);
  },
  getMachineDetail: (id: string) => apiFetch<MachineDetail>(`/machines/${encodeURIComponent(id)}`),
  updateMachineConfig: (id: string, body: { monitoring_enabled?: boolean; watched_services?: string[]; notes?: string }) =>
    apiFetch<Machine>(`/machines/${encodeURIComponent(id)}/config`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  getIncidents: (params?: { data_source?: DataSourceMode; severity?: string; status?: string; q?: string }) => {
    const sp = new URLSearchParams();
    if (params?.data_source) sp.set("data_source", params.data_source);
    if (params?.severity) sp.set("severity", params.severity);
    if (params?.status) sp.set("status", params.status);
    if (params?.q) sp.set("q", params.q);
    const qs = sp.toString();
    return apiFetch<Incident[]>(`/incidents${qs ? `?${qs}` : ""}`);
  },
  getIncidentDetail: (id: string) => apiFetch<IncidentDetail>(`/incidents/${encodeURIComponent(id)}`),
  updateIncident: (
    id: string,
    body: { status?: string; resolution_notes?: string; confirmed_cause?: string }
  ) =>
    apiFetch<Incident>(`/incidents/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  getInsights: (dataSource?: DataSourceMode) =>
    apiFetch<InsightsResponse>(`/insights${dataSource ? `?data_source=${dataSource}` : ""}`),
  getTopology: (dataSource?: DataSourceMode) =>
    apiFetch<TopologyResponse>(`/topology${dataSource ? `?data_source=${dataSource}` : ""}`),
  runSimulator: (body: {
    machine_id: string;
    additional_memory_gb: number;
    workload_reduction_pct: number;
    disk_cleanup_pct: number;
    scheduled_maintenance: boolean;
  }) =>
    apiFetch<SimulatorResponse>("/simulator/run", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  getReports: () => apiFetch<ReportRecord[]>("/reports"),
  generateReport: (body: { title?: string; data_source?: DataSourceMode }) =>
    apiFetch<ReportRecord>("/reports/generate", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  getReportExportUrl: (reportId: string, format: "csv" | "json" | "pdf") =>
    `${API_BASE}/reports/${encodeURIComponent(reportId)}/export?format=${format}`,
  getFeedback: () => apiFetch<FeedbackRecord[]>("/feedback"),
  submitFeedback: (body: {
    incident_id: string;
    recommendation_id?: number | null;
    explanation_useful: "yes" | "partially" | "no";
    action_attempted: "yes" | "no" | "alternative";
    issue_improved: "improved" | "unchanged" | "worsened" | "unknown";
    cause_confirmed: "user_confirmed" | "refuted" | "inconclusive";
    confirmed_cause_label: string;
    maintenance_notes: string;
  }) =>
    apiFetch<FeedbackRecord>("/feedback", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  governFeedback: (
    id: number,
    body: { quality_status: "pending_review" | "verified_curated" | "low_quality_excluded"; promote_to_calibration: boolean }
  ) =>
    apiFetch<FeedbackRecord>(`/feedback/${id}/governance`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  getSettings: () => apiFetch<UserSettings>("/settings"),
  updateSettings: (body: Partial<UserSettings>) =>
    apiFetch<UserSettings>("/settings", {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  captureLocalSnapshot: () =>
    apiFetch<{ status: string; records_valid: number; notes: string }>("/telemetry/local/snapshot", {
      method: "POST",
    }),
  uploadCsvTelemetry: (file: File, switchToCsvMode = true) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiFetch<{
      status: string;
      filename: string;
      machines_registered: string[];
      records_valid: number;
      anomalies_flagged: number;
      notes: string;
    }>(`/telemetry/import-csv?switch_to_csv_mode=${switchToCsvMode}`, {
      method: "POST",
      body: fd,
    });
  },
  getCsvTemplateUrl: () => `${API_BASE}/telemetry/csv-template`,
  resetDemo: () => apiFetch<{ status: string; message: string }>("/demo/reset", { method: "POST" }),
  globalSearch: (q: string, dataSource?: DataSourceMode) =>
    apiFetch<{
      machines: Array<{ id: string; label: string; status: string; path: string }>;
      incidents: Array<{ id: string; label: string; status: string; path: string }>;
    }>(`/search?q=${encodeURIComponent(q)}${dataSource ? `&data_source=${dataSource}` : ""}`),
};
