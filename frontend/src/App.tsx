import type { ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import { StudioShell } from "./components/StudioShell";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { TableEditorPage } from "./pages/TableEditorPage";
import { DatabasePage } from "./pages/DatabasePage";
import { SqlEditorPage } from "./pages/SqlEditorPage";
import { AuthenticationPage } from "./pages/AuthenticationPage";
import { StoragePage } from "./pages/StoragePage";
import { RealtimePage } from "./pages/RealtimePage";
import { FunctionsPage } from "./pages/FunctionsPage";
import { IntegrationsPage } from "./pages/IntegrationsPage";
import { LogsPage } from "./pages/LogsPage";
import { AiAssistantPage } from "./pages/AiAssistantPage";
import { SettingsPage } from "./pages/SettingsPage";

const queryClient = new QueryClient();

function ProtectedRoute({ children }: { children: ReactNode }) {
  const { token } = useAuth();
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage initialMode="login" />} />
      <Route path="/signup" element={<LoginPage initialMode="signup" />} />
      <Route path="/jobs" element={<Navigate to="/dashboard/integrations" replace />} />

      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <StudioShell />
          </ProtectedRoute>
        }
      >
        <Route index element={<OverviewPage />} />
        <Route path="editor" element={<TableEditorPage />} />
        <Route path="sql" element={<SqlEditorPage />} />
        <Route path="database" element={<DatabasePage />} />
        <Route path="auth" element={<AuthenticationPage />} />
        <Route path="storage" element={<StoragePage />} />
        <Route path="realtime" element={<RealtimePage />} />
        <Route path="functions" element={<FunctionsPage />} />
        <Route path="integrations" element={<IntegrationsPage />} />
        <Route path="jobs" element={<Navigate to="/dashboard/integrations" replace />} />
        <Route path="logs" element={<LogsPage />} />
        <Route path="ai" element={<AiAssistantPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
