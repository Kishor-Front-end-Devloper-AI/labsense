import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { ThemeProvider } from "./lib/theme";
import { AppShell } from "./components/layout/AppShell";
import { LandingPage } from "./pages/LandingPage";
import { DashboardPage } from "./pages/app/DashboardPage";
import { MachinesPage } from "./pages/app/MachinesPage";
import { MachineDetailPage } from "./pages/app/MachineDetailPage";
import { IncidentsPage } from "./pages/app/IncidentsPage";
import { IncidentDetailPage } from "./pages/app/IncidentDetailPage";
import { InsightsPage } from "./pages/app/InsightsPage";
import { TopologyPage } from "./pages/app/TopologyPage";
import { SimulatorPage } from "./pages/app/SimulatorPage";
import { ReportsPage } from "./pages/app/ReportsPage";
import { FeedbackPage } from "./pages/app/FeedbackPage";
import { SettingsPage } from "./pages/app/SettingsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 15_000,
      refetchOnWindowFocus: false,
    },
  },
});

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route
        path="/app/*"
        element={
          <AppShell>
            <Routes>
              <Route path="/" element={<Navigate to="/app/dashboard" replace />} />
              <Route path="dashboard" element={<DashboardPage />} />
              <Route path="machines" element={<MachinesPage />} />
              <Route path="machines/:id" element={<MachineDetailPage />} />
              <Route path="incidents" element={<IncidentsPage />} />
              <Route path="incidents/:id" element={<IncidentDetailPage />} />
              <Route path="insights" element={<InsightsPage />} />
              <Route path="topology" element={<TopologyPage />} />
              <Route path="simulator" element={<SimulatorPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="feedback" element={<FeedbackPage />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/app/dashboard" replace />} />
            </Routes>
          </AppShell>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
