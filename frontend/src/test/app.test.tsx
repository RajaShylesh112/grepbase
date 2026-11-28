import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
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

describe("GrepBase Studio App", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders login page when unauthenticated", () => {
    render(<App />);
    expect(screen.getByText("GrepBase Studio")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign In" })).toBeInTheDocument();
  });

  it("renders all 11 studio sidebar links when authenticated", async () => {
    setStoredToken("fake-jwt-token");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/auth/me")) {
        return new Response(
          JSON.stringify({ id: "u1", email: "dev@grepbase.io", created_at: "2026-01-01T00:00:00Z" }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    });

    render(<App />);
    for (const label of [
      "Overview",
      "Database",
      "SQL Editor",
      "Authentication",
      "Storage",
      "Realtime",
      "Functions",
      "Jobs",
      "Logs",
      "AI Assistant",
      "Settings",
    ]) {
      expect(await screen.findByRole("link", { name: label })).toBeInTheDocument();
    }
  });
});
