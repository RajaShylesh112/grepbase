import { useEffect, useState, type FormEvent } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  Blocks,
  Bot,
  Code2,
  Copy,
  Database,
  FolderArchive,
  Home,
  KeyRound,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  Plug,
  Plus,
  Radio,
  Search,
  Settings,
  Table2,
  Terminal,
  X,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import type { ProjectResponse } from "../types/api";

export const STUDIO_NAV_ITEMS = [
  { to: "/dashboard", label: "Overview", icon: Home, group: "project" },
  { to: "/dashboard/editor", label: "Table Editor", icon: Table2, group: "tools" },
  { to: "/dashboard/sql", label: "SQL Editor", icon: Terminal, group: "tools" },
  { to: "/dashboard/database", label: "Database", icon: Database, group: "products" },
  { to: "/dashboard/auth", label: "Authentication", icon: KeyRound, group: "products" },
  { to: "/dashboard/storage", label: "Storage", icon: FolderArchive, group: "products" },
  { to: "/dashboard/functions", label: "Edge Functions", icon: Code2, group: "products" },
  { to: "/dashboard/realtime", label: "Realtime", icon: Radio, group: "products" },
  { to: "/dashboard/integrations", label: "Integrations", icon: Blocks, group: "platform" },
  { to: "/dashboard/logs", label: "Logs", icon: Activity, group: "platform" },
  { to: "/dashboard/ai", label: "AI Assistant", icon: Bot, group: "platform" },
  { to: "/dashboard/settings", label: "Settings", icon: Settings, group: "settings" },
] as const;

const NAV_GROUPS = ["project", "tools", "products", "platform", "settings"] as const;

export function StudioShell() {
  const { user, projects, activeProject, setActiveProjectId, refreshProjects, logout } = useAuth();
  const navigate = useNavigate();

  const [sidebarExpanded, setSidebarExpanded] = useState(true);
  const [connectOpen, setConnectOpen] = useState(false);
  const [newProjectOpen, setNewProjectOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteQuery, setPaletteQuery] = useState("");
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent): void {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setPaletteOpen(false);
        setConnectOpen(false);
        setNewProjectOpen(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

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
      setNewProjectOpen(false);
      await refreshProjects();
      setActiveProjectId(created.id);
    } finally {
      setCreating(false);
    }
  }

  function handleCopy(label: string, value: string): void {
    navigator.clipboard?.writeText(value);
    setCopiedKey(label);
    setTimeout(() => setCopiedKey(null), 1500);
  }

  const filteredPalette = STUDIO_NAV_ITEMS.filter((item) =>
    item.label.toLowerCase().includes(paletteQuery.trim().toLowerCase())
  );

  const apiOrigin =
    typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-sb-bg text-sb-text">
      {/* Top Bar (48px) */}
      <header className="flex h-12 shrink-0 items-center justify-between border-b border-sb-border bg-sb-surface px-3">
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => setSidebarExpanded((v) => !v)}
            aria-label="Toggle sidebar"
            className="rounded p-1.5 text-sb-muted hover:bg-sb-surface-2 hover:text-sb-text"
          >
            {sidebarExpanded ? (
              <PanelLeftClose className="h-4 w-4" />
            ) : (
              <PanelLeftOpen className="h-4 w-4" />
            )}
          </button>

          <button
            type="button"
            onClick={() => navigate("/")}
            className="flex items-center gap-1.5 text-sm font-semibold text-sb-text"
          >
            <span className="flex h-6 w-6 items-center justify-center rounded bg-sb-brand/15 text-sb-brand">
              <Database className="h-3.5 w-3.5" />
            </span>
            <span className="hidden sm:inline">GrepBase</span>
          </button>

          <span className="text-sb-border">/</span>

          <div className="flex items-center gap-1.5">
            <select
              aria-label="Active project"
              value={activeProject?.id ?? ""}
              onChange={(e) => setActiveProjectId(e.target.value)}
              className="rounded-md border border-sb-border bg-sb-bg px-2 py-1 text-xs font-medium text-sb-text focus:border-sb-brand/50 focus:outline-none"
            >
              {projects.length === 0 && <option value="">No projects yet</option>}
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => setNewProjectOpen(true)}
              aria-label="New project"
              title="Create project"
              className="inline-flex items-center gap-1 rounded-md border border-sb-border bg-sb-surface-2 px-2 py-1 text-xs text-sb-muted hover:text-sb-text"
            >
              <Plus className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">New</span>
            </button>
          </div>

          {activeProject && (
            <span className="hidden rounded border border-sb-border bg-sb-bg px-2 py-0.5 font-mono text-[11px] text-sb-brand lg:inline-block">
              {activeProject.schema_name}
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setConnectOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-md border border-sb-border bg-sb-surface-2 px-2.5 py-1 text-xs font-medium text-sb-text hover:border-sb-brand/40"
          >
            <Plug className="h-3.5 w-3.5 text-sb-brand" />
            Connect
          </button>

          <button
            type="button"
            onClick={() => setPaletteOpen(true)}
            aria-label="Open command palette"
            className="hidden items-center gap-2 rounded-md border border-sb-border bg-sb-bg px-2.5 py-1 text-xs text-sb-muted hover:text-sb-text sm:inline-flex"
          >
            <Search className="h-3.5 w-3.5" />
            <span>Search</span>
            <kbd className="rounded border border-sb-border px-1 font-mono text-[10px]">⌘K</kbd>
          </button>

          <div className="hidden items-center gap-2 border-l border-sb-border pl-2.5 md:flex">
            <span className="max-w-[140px] truncate text-xs text-sb-muted">{user?.email}</span>
            <button
              type="button"
              onClick={logout}
              title="Sign out"
              aria-label="Sign out"
              className="rounded p-1.5 text-sb-muted hover:bg-sb-surface-2 hover:text-sb-text"
            >
              <LogOut className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Studio Body: Single Collapsible Navigation Sidebar + Content */}
      <div className="flex flex-1 overflow-hidden">
        <aside
          className={`flex shrink-0 flex-col justify-between border-r border-sb-border bg-sb-surface transition-all duration-150 ${
            sidebarExpanded ? "w-52" : "w-12"
          }`}
        >
          <nav className="flex-1 overflow-y-auto p-2" aria-label="Studio navigation">
            {NAV_GROUPS.map((group, groupIdx) => {
              const items = STUDIO_NAV_ITEMS.filter((i) => i.group === group);
              return (
                <div
                  key={group}
                  className={
                    groupIdx > 0 ? "mt-2 border-t border-sb-border pt-2 space-y-0.5" : "space-y-0.5"
                  }
                >
                  {items.map(({ to, label, icon: Icon }) => (
                    <NavLink
                      key={to}
                      to={to}
                      end={to === "/dashboard"}
                      title={label}
                      aria-label={label}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 rounded-md px-2 py-1.5 text-xs transition ${
                          sidebarExpanded ? "" : "justify-center"
                        } ${
                          isActive
                            ? "bg-sb-surface-2 font-medium text-sb-text"
                            : "text-sb-muted hover:bg-sb-surface-2/60 hover:text-sb-text"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <Icon
                            className={`h-4 w-4 shrink-0 ${
                              isActive ? "text-sb-brand" : "text-sb-muted"
                            }`}
                          />
                          {sidebarExpanded && <span className="truncate">{label}</span>}
                        </>
                      )}
                    </NavLink>
                  ))}
                </div>
              );
            })}
          </nav>

          <div className="border-t border-sb-border p-2">
            {sidebarExpanded ? (
              <div className="px-2 py-1 text-[11px] text-sb-muted">
                <div className="truncate font-medium text-sb-text">
                  {activeProject ? activeProject.name : "No active project"}
                </div>
                <div className="mt-0.5 truncate font-mono text-[10px]">
                  {activeProject ? activeProject.id : "Create a project"}
                </div>
              </div>
            ) : (
              <button
                type="button"
                onClick={logout}
                title="Sign out"
                className="flex h-8 w-full items-center justify-center rounded-md text-sb-muted hover:bg-sb-surface-2 hover:text-sb-text md:hidden"
              >
                <LogOut className="h-4 w-4" />
              </button>
            )}
          </div>
        </aside>

        {/* Workspace Content */}
        <main className="flex-1 overflow-y-auto bg-sb-bg p-6">
          <Outlet />
        </main>
      </div>

      {/* Connect Modal */}
      {connectOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-lg rounded-xl border border-sb-border bg-sb-surface p-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-sb-border pb-3">
              <div>
                <h2 className="text-sm font-semibold text-sb-text">Connect to your project</h2>
                <p className="text-xs text-sb-muted">
                  API URL and keys for {activeProject?.name ?? "your project"}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setConnectOpen(false)}
                aria-label="Close connect modal"
                className="rounded p-1 text-sb-muted hover:text-sb-text"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-4 space-y-4 text-xs">
              <div>
                <label className="mb-1 block font-medium text-sb-muted">Project API URL</label>
                <div className="flex items-center gap-2 rounded-md border border-sb-border bg-sb-bg px-3 py-2 font-mono text-sb-text">
                  <span className="flex-1 truncate">
                    {activeProject
                      ? `${apiOrigin}/api/v1/projects/${activeProject.id}`
                      : `${apiOrigin}/api/v1`}
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      handleCopy(
                        "url",
                        activeProject
                          ? `${apiOrigin}/api/v1/projects/${activeProject.id}`
                          : `${apiOrigin}/api/v1`
                      )
                    }
                    className="text-sb-muted hover:text-sb-brand"
                  >
                    {copiedKey === "url" ? "Copied" : <Copy className="h-3.5 w-3.5" />}
                  </button>
                </div>
              </div>

              <div>
                <label className="mb-1 block font-medium text-sb-muted">Project API Keys</label>
                {activeProject && activeProject.api_keys.length > 0 ? (
                  <div className="space-y-2">
                    {activeProject.api_keys.map((key) => (
                      <div
                        key={key.id}
                        className="flex items-center justify-between rounded-md border border-sb-border bg-sb-bg px-3 py-2"
                      >
                        <div>
                          <span className="font-mono font-semibold text-sb-brand">{key.role}</span>
                          <span className="ml-2 text-sb-muted">{key.name}</span>
                        </div>
                        <code className="font-mono text-sb-text">{key.key_prefix}••••</code>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="rounded-md border border-sb-border bg-sb-bg px-3 py-2 text-sb-muted">
                    Select or create a project to view anon &amp; service_role key prefixes.
                  </p>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* New Project Modal */}
      {newProjectOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-sm rounded-xl border border-sb-border bg-sb-surface p-5 shadow-2xl">
            <div className="flex items-center justify-between pb-3">
              <h2 className="text-sm font-semibold text-sb-text">Create a new project</h2>
              <button
                type="button"
                onClick={() => setNewProjectOpen(false)}
                className="rounded p-1 text-sb-muted hover:text-sb-text"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <form onSubmit={handleCreateProject} className="space-y-3">
              <input
                type="text"
                required
                autoFocus
                placeholder="e.g. production-app"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                className="sb-input w-full"
              />
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setNewProjectOpen(false)}
                  className="sb-btn-secondary py-1.5 text-xs"
                >
                  Cancel
                </button>
                <button type="submit" disabled={creating} className="sb-btn-primary py-1.5 text-xs">
                  {creating ? "Creating..." : "Create project"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Command Palette (Ctrl/Cmd + K) */}
      {paletteOpen && (
        <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/70 p-4 pt-20">
          <div className="w-full max-w-md overflow-hidden rounded-xl border border-sb-border bg-sb-surface shadow-2xl">
            <div className="flex items-center gap-2 border-b border-sb-border px-3 py-2.5">
              <Search className="h-4 w-4 text-sb-muted" />
              <input
                type="text"
                autoFocus
                value={paletteQuery}
                onChange={(e) => setPaletteQuery(e.target.value)}
                placeholder="Jump to a Studio page..."
                className="w-full bg-transparent text-sm text-sb-text placeholder:text-sb-muted focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setPaletteOpen(false)}
                className="text-xs text-sb-muted hover:text-sb-text"
              >
                ESC
              </button>
            </div>
            <div className="max-h-72 overflow-y-auto p-1.5">
              {filteredPalette.map(({ to, label, icon: Icon }) => (
                <button
                  key={to}
                  type="button"
                  onClick={() => {
                    navigate(to);
                    setPaletteOpen(false);
                    setPaletteQuery("");
                  }}
                  className="flex w-full items-center gap-2.5 rounded-md px-3 py-2 text-left text-xs text-sb-text hover:bg-sb-surface-2"
                >
                  <Icon className="h-3.5 w-3.5 text-sb-brand" />
                  <span>{label}</span>
                  <span className="ml-auto font-mono text-[10px] text-sb-muted">{to}</span>
                </button>
              ))}
              {filteredPalette.length === 0 && (
                <p className="px-3 py-4 text-center text-xs text-sb-muted">No matching pages.</p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
