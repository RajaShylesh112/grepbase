import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import { Layout } from "./components/Layout";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { DatabasePage } from "./pages/DatabasePage";
import { SqlEditorPage } from "./pages/SqlEditorPage";
import { AuthenticationPage } from "./pages/AuthenticationPage";
import { StoragePage } from "./pages/StoragePage";
import { RealtimePage } from "./pages/RealtimePage";
import { FunctionsPage } from "./pages/FunctionsPage";
import { JobsPage } from "./pages/JobsPage";
import { LogsPage } from "./pages/LogsPage";
import { AiAssistantPage } from "./pages/AiAssistantPage";
import { SettingsPage } from "./pages/SettingsPage";

const queryClient = new QueryClient();

export function AppRoutes() {
  const { token } = useAuth();
  if (!token) {
    return <LoginPage />;
  }

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/database" element={<DatabasePage />} />
        <Route path="/sql" element={<SqlEditorPage />} />
        <Route path="/auth" element={<AuthenticationPage />} />
        <Route path="/storage" element={<StoragePage />} />
        <Route path="/realtime" element={<RealtimePage />} />
        <Route path="/functions" element={<FunctionsPage />} />
        <Route path="/jobs" element={<JobsPage />} />
        <Route path="/logs" element={<LogsPage />} />
        <Route path="/ai" element={<AiAssistantPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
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
