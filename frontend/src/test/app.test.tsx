import { describe, expect, it, vi, beforeEach } from "vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { apiFetch, setStoredToken } from "../lib/api";
import { App } from "../App";

describe("apiFetch", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("throws ApiClientError with backend error message", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({ error: { code: "UNAUTHENTICATED", message: "Bad credentials" } }),
        { status: 401, headers: { "Content-Type": "application/json" } }
      )
    );

    await expect(apiFetch("/api/v1/auth/me")).rejects.toMatchObject({
      name: "ApiClientError",
      message: "Bad credentials",
    });
  });
});

describe("GrepBase Public Landing & Auth Routes", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
    window.history.pushState({}, "", "/");
  });

  it("renders Supabase-style landing page at / and switches preview tabs", () => {
    render(<App />);
    expect(screen.getByText("Build in a weekend")).toBeInTheDocument();
    expect(screen.getAllByText("Scale to millions").length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: "SQL Editor" }));
    expect(screen.getByText(/Ctrl\+Enter to run/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Next.js" }));
    expect(screen.getByText(/Next\.js Quickstart/i)).toBeInTheDocument();
  });

  it("renders login page at /login and redirects unauthenticated /dashboard to /login", () => {
    window.history.pushState({}, "", "/dashboard");
    render(<App />);
    expect(screen.getByText("Welcome back")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign In" })).toBeInTheDocument();
  });
});

describe("GrepBase Studio Shell & Workspaces", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
    setStoredToken("fake-jwt-token");
  });

  function mockStudioFetch() {
    return vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/auth/me")) {
        return new Response(
          JSON.stringify({ id: "u1", email: "dev@grepbase.io", created_at: "2026-01-01T00:00:00Z" }),
          { status: 200 }
        );
      }
      if (url.endsWith("/api/v1/projects")) {
        return new Response(
          JSON.stringify([
            {
              id: "p1",
              owner_id: "u1",
              name: "Demo Project",
              schema_name: "proj_demo",
              created_at: "2026-01-01T00:00:00Z",
              api_keys: [
                {
                  id: "k1",
                  project_id: "p1",
                  name: "anon",
                  role: "anon",
                  key_prefix: "gb_anon_",
                  revoked_at: null,
                  created_at: "2026-01-01T00:00:00Z",
                },
              ],
            },
          ]),
          { status: 200 }
        );
      }
      if (url.endsWith("/tables")) {
        return new Response(
          JSON.stringify([
            {
              name: "todos",
              columns: [
                { name: "id", data_type: "int4", is_nullable: false },
                { name: "title", data_type: "text", is_nullable: false },
              ],
            },
          ]),
          { status: 200 }
        );
      }
      if (url.includes("/rest/todos")) {
        return new Response(
          JSON.stringify({
            data: [{ id: 1, title: "Ship Week 5 UI" }],
            total: 1,
            limit: 100,
            offset: 0,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/sql")) {
        return new Response(
          JSON.stringify({
            rows: [{ id: 1, title: "SQL Row" }],
            row_count: 1,
            command: "SELECT",
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/cron")) {
        return new Response(
          JSON.stringify([
            {
              id: "c1",
              project_id: "p1",
              name: "nightly-cleanup",
              schedule: "0 0 * * *",
              job_type: "noop",
              payload: {},
              enabled: true,
              created_at: "2026-01-01T00:00:00Z",
            },
          ]),
          { status: 200 }
        );
      }
      if (url.endsWith("/jobs")) {
        return new Response(
          JSON.stringify([
            {
              id: "job-12345678",
              project_id: "p1",
              job_type: "email_digest",
              payload: {},
              status: "completed",
              attempts: 1,
              max_attempts: 3,
              last_error: null,
              result: null,
              created_at: "2026-01-01T00:00:00Z",
              updated_at: "2026-01-01T00:00:00Z",
            },
          ]),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    });
  }

  it("renders all 12 Studio sidebar links and Connect modal at /dashboard", async () => {
    window.history.pushState({}, "", "/dashboard");
    mockStudioFetch();

    render(<App />);
    const nav = await screen.findByRole("navigation", { name: "Studio navigation" });
    for (const label of [
      "Overview",
      "Table Editor",
      "SQL Editor",
      "Database",
      "Authentication",
      "Storage",
      "Realtime",
      "Edge Functions",
      "Integrations",
      "Logs",
      "AI Assistant",
      "Settings",
    ]) {
      expect(await within(nav).findByRole("link", { name: label })).toBeInTheDocument();
    }

    fireEvent.click(screen.getByRole("button", { name: "Connect" }));
    expect(screen.getByText("Connect to your project")).toBeInTheDocument();
  });

  it("renders Table Editor grid with mocked REST rows", async () => {
    window.history.pushState({}, "", "/dashboard/editor");
    mockStudioFetch();

    render(<App />);
    expect(await screen.findByText("Ship Week 5 UI")).toBeInTheDocument();
  });

  it("executes SQL and renders tabular results in SQL Editor", async () => {
    window.history.pushState({}, "", "/dashboard/sql");
    mockStudioFetch();

    render(<App />);
    const runBtn = await screen.findByRole("button", { name: "Run" });
    fireEvent.click(runBtn);
    expect(await screen.findByText("SQL Row")).toBeInTheDocument();
  });

  it("renders Cron Jobs and Queues & Jobs in Integrations", async () => {
    window.history.pushState({}, "", "/dashboard/integrations");
    mockStudioFetch();

    render(<App />);
    expect(await screen.findByText("nightly-cleanup")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Queues & Jobs/i }));
    expect(await screen.findByText("email_digest")).toBeInTheDocument();
  });
});
