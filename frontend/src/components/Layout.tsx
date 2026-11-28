import { useState, type FormEvent } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  Bot,
  Clock,
  Code2,
  Database,
  FolderArchive,
  Home,
  KeyRound,
  LogOut,
  Plus,
  Radio,
  Settings,
  Terminal,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import type { ProjectResponse } from "../types/api";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: Home },
  { to: "/database", label: "Database", icon: Database },
  { to: "/sql", label: "SQL Editor", icon: Terminal },
  { to: "/auth", label: "Authentication", icon: KeyRound },
  { to: "/storage", label: "Storage", icon: FolderArchive },
  { to: "/realtime", label: "Realtime", icon: Radio },
  { to: "/functions", label: "Functions", icon: Code2 },
  { to: "/jobs", label: "Jobs", icon: Clock },
  { to: "/logs", label: "Logs", icon: Activity },
  { to: "/ai", label: "AI Assistant", icon: Bot },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout() {
  const { user, projects, activeProject, setActiveProjectId, refreshProjects, logout } = useAuth();
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);

  async function handleCreateProject(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!newName.trim()) return;
    setCreating(true);
    try {
      const created = await apiFetch<ProjectResponse>("/api/v1/projects", {
        method: "POST",
        body: JSON.stringify({ name: newName.trim() }),
      });
      setNewName("");
      await refreshProjects();
      setActiveProjectId(created.id);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="flex min-h-screen bg-zinc-950 text-zinc-100">
      <aside className="flex w-64 flex-col border-r border-zinc-800 bg-zinc-900/60 p-4">
        <div className="mb-6 flex items-center justify-between">
          <span className="text-lg font-bold tracking-tight text-emerald-400">GrepBase</span>
          <span className="rounded bg-zinc-800 px-2 py-0.5 text-xs text-zinc-400">Studio</span>
        </div>

        <div className="mb-4 space-y-2">
          <label className="block text-xs font-medium uppercase text-zinc-500">Project</label>
          <select
            aria-label="Active project"
            value={activeProject?.id ?? ""}
            onChange={(e) => setActiveProjectId(e.target.value)}
            className="w-full rounded-md border border-zinc-700 bg-zinc-900 px-2.5 py-1.5 text-sm text-zinc-100"
          >
            {projects.length === 0 && <option value="">No projects yet</option>}
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>

          <form onSubmit={handleCreateProject} className="flex gap-1.5">
            <input
              type="text"
              placeholder="New project..."
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              className="w-full rounded-md border border-zinc-800 bg-zinc-950 px-2.5 py-1 text-xs text-zinc-100 placeholder-zinc-600"
            />
            <button
              type="submit"
              disabled={creating}
              aria-label="Create project"
              className="rounded-md bg-emerald-600 px-2 py-1 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>

        <nav className="flex-1 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-md px-3 py-2 text-sm transition ${
                  isActive
                    ? "bg-emerald-500/15 font-medium text-emerald-400"
                    : "text-zinc-400 hover:bg-zinc-800/70 hover:text-zinc-100"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-4 border-t border-zinc-800 pt-3">
          <div className="mb-2 truncate text-xs text-zinc-400">{user?.email}</div>
          <button
            type="button"
            onClick={logout}
            className="flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-xs text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto p-6">
        <Outlet />
      </main>
    </div>
  );
}
