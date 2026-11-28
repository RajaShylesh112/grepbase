import { createContext, useContext, useState, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch, getStoredToken, setStoredToken } from "../lib/api";
import type { ProjectResponse, TokenResponse, UserResponse } from "../types/api";

interface AuthContextValue {
  token: string | null;
  user: UserResponse | undefined;
  projects: ProjectResponse[];
  activeProject: ProjectResponse | undefined;
  setActiveProjectId: (id: string) => void;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshProjects: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);
const ACTIVE_PROJECT_KEY = "grepbase_active_project";

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState<string | null>(() => getStoredToken());
  const [activeProjectId, setActiveProjectIdState] = useState<string>(
    () => localStorage.getItem(ACTIVE_PROJECT_KEY) ?? ""
  );

  const { data: user } = useQuery({
    queryKey: ["me", token],
    queryFn: () => apiFetch<UserResponse>("/api/v1/auth/me"),
    enabled: Boolean(token),
    retry: false,
  });

  const { data: projects = [], refetch } = useQuery({
    queryKey: ["projects", token],
    queryFn: () => apiFetch<ProjectResponse[]>("/api/v1/projects"),
    enabled: Boolean(token),
  });

  const activeProject =
    projects.find((p) => p.id === activeProjectId) ?? projects[0];

  function setActiveProjectId(id: string): void {
    setActiveProjectIdState(id);
    localStorage.setItem(ACTIVE_PROJECT_KEY, id);
  }

  async function login(email: string, password: string): Promise<void> {
    const res = await apiFetch<TokenResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setStoredToken(res.access_token);
    setToken(res.access_token);
    await queryClient.invalidateQueries();
  }

  async function signup(email: string, password: string): Promise<void> {
    await apiFetch<UserResponse>("/api/v1/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    await login(email, password);
  }

  function logout(): void {
    setStoredToken(null);
    setToken(null);
    localStorage.removeItem(ACTIVE_PROJECT_KEY);
    queryClient.clear();
  }

  async function refreshProjects(): Promise<void> {
    await refetch();
  }

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        projects,
        activeProject,
        setActiveProjectId,
        login,
        signup,
        logout,
        refreshProjects,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
