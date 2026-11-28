import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Check,
  Clock,
  Code2,
  Cpu,
  Database,
  FolderArchive,
  GitBranch,
  KeyRound,
  Radio,
  ShieldCheck,
  Sparkles,
  Terminal,
  Zap,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";

type DashboardTab = "table" | "sql" | "rls";
type FrameworkTab = "React" | "Next.js" | "Flutter" | "Svelte" | "Vue" | "Nuxt";

const FRAMEWORK_SNIPPETS: Record<FrameworkTab, string> = {
  React: `import { useEffect, useState } from 'react'
import { createClient } from '@supabase/supabase-js'

const client = createClient(import.meta.env.VITE_GREPBASE_URL, import.meta.env.VITE_ANON_KEY)

export function Todos() {
  const [todos, setTodos] = useState([])
  useEffect(() => {
    client.from('todos').select('*').then(({ data }) => setTodos(data ?? []))
  }, [])
  return <ul>{todos.map((t) => <li key={t.id}>{t.title}</li>)}</ul>
}`,
  "Next.js": `import { createClient } from '@supabase/supabase-js'

const client = createClient(process.env.NEXT_PUBLIC_GREPBASE_URL!, process.env.NEXT_PUBLIC_ANON_KEY!)

export default async function Page() {
  const { data: todos } = await client.from('todos').select('*').order('id')
  return <pre>{JSON.stringify(todos, null, 2)}</pre>
}`,
  Flutter: `import 'package:supabase_flutter/supabase_flutter.dart';

final client = Supabase.instance.client;
final todos = await client.from('todos').select('*').order('id');`,
  Svelte: `<script lang="ts">
  import { onMount } from 'svelte'
  import { client } from '$lib/grepbase'
  let todos = []
  onMount(async () => {
    const { data } = await client.from('todos').select('*')
    todos = data ?? []
  })
</script>`,
  Vue: `<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { client } from './grepbase'
const todos = ref([])
onMounted(async () => {
  const { data } = await client.from('todos').select('*')
  todos.value = data ?? []
})
</script>`,
  Nuxt: `const client = useGrepBaseClient()
const { data: todos } = await useAsyncData('todos', async () => {
  const { data } = await client.from('todos').select('*')
  return data
})`,
};

export function LandingPage() {
  const { token } = useAuth();
  const [dashboardTab, setDashboardTab] = useState<DashboardTab>("table");
  const [frameworkTab, setFrameworkTab] = useState<FrameworkTab>("React");

  return (
    <div className="min-h-screen bg-sb-bg text-sb-text">
      {/* Sticky Top Navbar */}
      <header className="sticky top-0 z-40 h-16 border-b border-white/[0.075] bg-sb-bg/85 backdrop-blur-md">
        <div className="mx-auto flex h-full max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-8">
            <Link to="/" className="flex items-center gap-2 font-semibold tracking-tight text-sb-text">
              <span className="flex h-7 w-7 items-center justify-center rounded-md bg-sb-brand/15 text-sb-brand">
                <Database className="h-4 w-4" />
              </span>
              <span className="text-base">grepbase</span>
            </Link>

            <nav className="hidden items-center gap-6 text-sm text-sb-muted md:flex">
              <a href="#products" className="transition hover:text-sb-text">
                Product
              </a>
              <a href="#quickstarts" className="transition hover:text-sb-text">
                Developers
              </a>
              <a href="#dashboard-preview" className="transition hover:text-sb-text">
                Solutions
              </a>
              <a href="#self-hosted" className="transition hover:text-sb-text">
                Pricing
              </a>
              <a href="#self-hosted" className="transition hover:text-sb-text">
                Docs
              </a>
            </nav>
          </div>

          <div className="flex items-center gap-2.5">
            <a
              href="#self-hosted"
              className="hidden items-center gap-1.5 rounded-md border border-sb-border px-2.5 py-1.5 text-xs text-sb-muted transition hover:text-sb-text sm:inline-flex"
            >
              <GitBranch className="h-3.5 w-3.5 text-sb-brand" />
              Self-Hosted
            </a>

            {token ? (
              <Link to="/dashboard" className="sb-btn-primary h-[38px] text-sm">
                Go to Dashboard
              </Link>
            ) : (
              <>
                <Link to="/login" className="sb-btn-secondary h-[38px] text-sm">
                  Sign in
                </Link>
                <Link to="/signup" className="sb-btn-primary h-[38px] text-sm">
                  Start your project
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* 2-Column Asymmetric Hero */}
      <section className="mx-auto max-w-7xl px-4 pb-14 pt-16 sm:px-6 lg:px-8 lg:pt-20">
        <div className="grid items-end gap-8 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-sb-border bg-sb-surface px-3 py-1 text-xs text-sb-muted">
              <Sparkles className="h-3.5 w-3.5 text-sb-brand" />
              Open Source Postgres Development Platform
            </div>
            <h1 className="text-4xl font-semibold tracking-tight text-sb-text sm:text-5xl lg:text-6xl lg:leading-[1.08]">
              Build in a weekend
              <span className="block text-sb-brand">Scale to millions</span>
            </h1>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to={token ? "/dashboard" : "/signup"} className="sb-btn-primary h-[38px]">
                {token ? "Open Studio" : "Start your project"}
              </Link>
              <Link to="/login" className="sb-btn-secondary h-[38px]">
                Sign in to Studio
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <p className="text-base leading-relaxed text-sb-muted sm:text-lg">
              Start your project with a Postgres database. Add Authentication, instant Data APIs,
              Edge Functions, Realtime Data, Storage, Vector embeddings, and Cron &amp; Queues.
            </p>
          </div>
        </div>

        {/* 7-Card Product Bento Grid */}
        <div id="products" className="mt-14 grid gap-4 md:grid-cols-2 lg:grid-cols-12">
          {/* Card 1: Postgres Database (wide) */}
          <div className="sb-card flex flex-col justify-between p-6 lg:col-span-6">
            <div>
              <div className="flex items-center gap-2.5 text-sm font-medium text-sb-text">
                <Database className="h-4 w-4 text-sb-brand" />
                Postgres Database
              </div>
              <p className="mt-2 text-sm text-sb-muted">
                Every project is a full Postgres schema, the world&apos;s most trusted relational database.
              </p>
              <ul className="mt-4 space-y-1.5 text-xs text-sb-text/90">
                <li className="flex items-center gap-2">
                  <Check className="h-3.5 w-3.5 text-sb-brand" />
                  100% portable SQL schemas
                </li>
                <li className="flex items-center gap-2">
                  <Check className="h-3.5 w-3.5 text-sb-brand" />
                  Built-in Auth with Row Level Security
                </li>
                <li className="flex items-center gap-2">
                  <Check className="h-3.5 w-3.5 text-sb-brand" />
                  Easy to extend with pgvector
                </li>
              </ul>
            </div>
            <div className="mt-5 rounded-md border border-sb-border bg-sb-bg p-3 font-mono text-xs text-sb-muted">
              <div className="flex justify-between border-b border-sb-border pb-1.5 text-sb-text">
                <span>todos</span>
                <span className="text-sb-brand">RLS Enabled</span>
              </div>
              <div className="mt-2 space-y-1">
                <div className="flex justify-between">
                  <span>id</span>
                  <span>serial primary key</span>
                </div>
                <div className="flex justify-between">
                  <span>title</span>
                  <span>text not null</span>
                </div>
              </div>
            </div>
          </div>

          {/* Card 2: Authentication */}
          <div className="sb-card flex flex-col justify-between p-6 lg:col-span-3">
            <div>
              <div className="flex items-center gap-2.5 text-sm font-medium text-sb-text">
                <KeyRound className="h-4 w-4 text-sb-brand" />
                Authentication
              </div>
              <p className="mt-2 text-sm text-sb-muted">
                Add user sign ups and JWT logins, securing your data with Row Level Security.
              </p>
            </div>
            <div className="mt-6 rounded-md border border-sb-border bg-sb-bg p-3 font-mono text-xs text-sb-muted">
              <div className="text-sb-brand">POST /api/v1/auth/login</div>
              <div className="mt-1 text-sb-text/80">role: authenticated</div>
            </div>
          </div>

          {/* Card 3: Edge Functions */}
          <div className="sb-card flex flex-col justify-between p-6 lg:col-span-3">
            <div>
              <div className="flex items-center gap-2.5 text-sm font-medium text-sb-text">
                <Code2 className="h-4 w-4 text-sb-brand" />
                Edge Functions
              </div>
              <p className="mt-2 text-sm text-sb-muted">
                Easily write custom server logic without deploying or scaling servers.
              </p>
            </div>
            <div className="mt-6 rounded-md border border-sb-border bg-sb-bg px-3 py-2 font-mono text-xs text-sb-text">
              $ grepbase functions invoke
            </div>
          </div>

          {/* Card 4: Storage */}
          <div className="sb-card p-6 lg:col-span-3">
            <div className="flex items-center gap-2.5 text-sm font-medium text-sb-text">
              <FolderArchive className="h-4 w-4 text-sb-brand" />
              Storage
            </div>
            <p className="mt-2 text-sm text-sb-muted">
              Store, organize, and serve large files with S3-compatible RustFS buckets and signed URLs.
            </p>
          </div>

          {/* Card 5: Realtime */}
          <div className="sb-card p-6 lg:col-span-3">
            <div className="flex items-center gap-2.5 text-sm font-medium text-sb-text">
              <Radio className="h-4 w-4 text-sb-brand" />
              Realtime
            </div>
            <p className="mt-2 text-sm text-sb-muted">
              Build multiplayer experiences with real-time WebSocket data synchronization.
            </p>
          </div>

          {/* Card 6: Vector & AI */}
          <div className="sb-card p-6 lg:col-span-3">
            <div className="flex items-center gap-2.5 text-sm font-medium text-sb-text">
              <Cpu className="h-4 w-4 text-sb-brand" />
              Vector &amp; AI
            </div>
            <p className="mt-2 text-sm text-sb-muted">
              Store and index vector embeddings alongside AI-assisted SQL, RLS, and query optimization.
            </p>
          </div>

          {/* Card 7: Data APIs & Cron */}
          <div className="sb-card p-6 lg:col-span-3">
            <div className="flex items-center gap-2.5 text-sm font-medium text-sb-text">
              <Clock className="h-4 w-4 text-sb-brand" />
              Data APIs &amp; Cron
            </div>
            <p className="mt-2 text-sm text-sb-muted">
              Instant ready-to-use REST APIs paired with scheduled Cron jobs and Redis-backed queues.
            </p>
          </div>
        </div>

        <p className="mt-6 text-center text-sm text-sb-muted">
          <span className="font-medium text-sb-text">Use one or all.</span> Best of breed products.
          Integrated as a platform.
        </p>
      </section>

      {/* Interactive Dashboard Preview */}
      <section
        id="dashboard-preview"
        className="border-t border-white/[0.075] bg-sb-surface/40 py-16"
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-2xl font-semibold tracking-tight text-sb-text sm:text-3xl">
              Stay productive and manage your app without leaving the dashboard
            </h2>
            <div className="mt-6 inline-flex rounded-lg border border-sb-border bg-sb-bg p-1">
              {(
                [
                  { id: "table", label: "Table Editor" },
                  { id: "sql", label: "SQL Editor" },
                  { id: "rls", label: "RLS Policies" },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setDashboardTab(tab.id)}
                  className={`rounded-md px-3.5 py-1.5 text-xs font-medium transition ${
                    dashboardTab === tab.id
                      ? "bg-sb-surface-2 text-sb-text shadow-sm"
                      : "text-sb-muted hover:text-sb-text"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-8 overflow-hidden rounded-xl border border-sb-border bg-sb-bg shadow-2xl">
            <div className="flex h-10 items-center justify-between border-b border-sb-border bg-sb-surface px-4 text-xs text-sb-muted">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-red-500/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-500/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-500/70" />
                <span className="ml-2 font-mono text-sb-text">
                  grepbase-studio /{" "}
                  {dashboardTab === "table"
                    ? "editor"
                    : dashboardTab === "sql"
                      ? "sql"
                      : "database / policies"}
                </span>
              </div>
              <span className="rounded bg-sb-brand/15 px-2 py-0.5 font-mono text-[10px] text-sb-brand">
                schema: proj_demo
              </span>
            </div>

            {dashboardTab === "table" && (
              <div className="overflow-x-auto p-4">
                <table className="w-full text-left font-mono text-xs">
                  <thead className="border-b border-sb-border text-sb-muted">
                    <tr>
                      <th className="px-3 py-2">id (int4)</th>
                      <th className="px-3 py-2">title (text)</th>
                      <th className="px-3 py-2">done (bool)</th>
                      <th className="px-3 py-2">created_at (timestamptz)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sb-border text-sb-text">
                    <tr>
                      <td className="px-3 py-2.5 text-sb-muted">1</td>
                      <td className="px-3 py-2.5">Launch GrepBase Studio</td>
                      <td className="px-3 py-2.5 text-sb-brand">true</td>
                      <td className="px-3 py-2.5 text-sb-muted">2026-11-28T09:00:00Z</td>
                    </tr>
                    <tr>
                      <td className="px-3 py-2.5 text-sb-muted">2</td>
                      <td className="px-3 py-2.5">Configure pg_cron backup job</td>
                      <td className="px-3 py-2.5 text-amber-400">false</td>
                      <td className="px-3 py-2.5 text-sb-muted">2026-11-28T09:15:00Z</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            )}

            {dashboardTab === "sql" && (
              <div className="space-y-3 p-4 font-mono text-xs">
                <div className="rounded-md border border-sb-border bg-sb-surface p-3 text-sb-text">
                  <span className="text-sb-brand">SELECT</span> id, title, done{" "}
                  <span className="text-sb-brand">FROM</span> todos{" "}
                  <span className="text-sb-brand">WHERE</span> done ={" "}
                  <span className="text-amber-400">false</span>{" "}
                  <span className="text-sb-brand">ORDER BY</span> id{" "}
                  <span className="text-sb-brand">DESC</span>;
                </div>
                <div className="flex items-center justify-between text-sb-muted">
                  <span>Query executed in 4.2 ms · 1 row returned</span>
                  <span className="text-sb-brand">Ctrl+Enter to run</span>
                </div>
              </div>
            )}

            {dashboardTab === "rls" && (
              <div className="space-y-2 p-4 font-mono text-xs">
                <div className="flex items-center justify-between rounded-md border border-sb-border bg-sb-surface px-3 py-2.5">
                  <div>
                    <span className="font-semibold text-sb-brand">allow_owner_select</span>
                    <span className="ml-2 text-sb-muted">ON todos FOR SELECT</span>
                  </div>
                  <code className="text-sb-text">auth.uid() = user_id</code>
                </div>
                <div className="flex items-center justify-between rounded-md border border-sb-border bg-sb-surface px-3 py-2.5">
                  <div>
                    <span className="font-semibold text-sb-brand">allow_owner_insert</span>
                    <span className="ml-2 text-sb-muted">ON todos FOR INSERT</span>
                  </div>
                  <code className="text-sb-text">auth.uid() = user_id</code>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Framework Quickstarts */}
      <section id="quickstarts" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-8 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-5">
            <h2 className="text-2xl font-semibold tracking-tight text-sb-text sm:text-3xl">
              Use GrepBase with {frameworkTab}
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-sb-muted">
              Connect from any client with standard REST endpoints, JWT authentication, and
              WebSocket subscriptions.
            </p>
            <div className="mt-6 flex flex-wrap gap-2">
              {(Object.keys(FRAMEWORK_SNIPPETS) as FrameworkTab[]).map((fw) => (
                <button
                  key={fw}
                  type="button"
                  onClick={() => setFrameworkTab(fw)}
                  className={`rounded-md border px-3 py-1.5 text-xs font-medium transition ${
                    frameworkTab === fw
                      ? "border-sb-brand/50 bg-sb-brand/10 text-sb-brand"
                      : "border-sb-border bg-sb-surface text-sb-muted hover:text-sb-text"
                  }`}
                >
                  {fw}
                </button>
              ))}
            </div>
          </div>

          <div className="lg:col-span-7">
            <div className="overflow-hidden rounded-xl border border-sb-border bg-sb-surface">
              <div className="flex items-center justify-between border-b border-sb-border px-4 py-2.5 text-xs text-sb-muted">
                <span className="flex items-center gap-2 font-mono text-sb-text">
                  <Terminal className="h-3.5 w-3.5 text-sb-brand" />
                  {frameworkTab} Quickstart
                </span>
                <span>Auto-REST + JWT</span>
              </div>
              <pre className="overflow-x-auto p-4 font-mono text-xs leading-relaxed text-sb-text">
                {FRAMEWORK_SNIPPETS[frameworkTab]}
              </pre>
            </div>
          </div>
        </div>
      </section>

      {/* Open Source / Self-Hosted */}
      <section id="self-hosted" className="border-t border-white/[0.075] bg-sb-surface/30 py-16">
        <div className="mx-auto max-w-4xl px-4 text-center sm:px-6 lg:px-8">
          <h2 className="text-2xl font-semibold tracking-tight text-sb-text sm:text-3xl">
            Open source from day one
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-sb-muted sm:text-base">
            GrepBase is built in the open because great developer tools should be transparent,
            inspectable, and owned by you. Read, contribute, self-host. You&apos;re never locked in.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            {[
              "PostgreSQL 16 + pgvector",
              "FastAPI + AsyncPG",
              "Redis 7 Queues",
              "RustFS S3 Storage",
              "Docker Compose",
              "Nginx Edge",
            ].map((item) => (
              <span
                key={item}
                className="rounded-full border border-sb-border bg-sb-surface px-3 py-1 font-mono text-xs text-sb-text"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="border-t border-white/[0.075] py-16 text-center">
        <div className="mx-auto max-w-3xl px-4">
          <h2 className="text-3xl font-semibold tracking-tight text-sb-text">
            Build in a weekend, <span className="text-sb-brand">scale to millions</span>
          </h2>
          <div className="mt-6 flex justify-center gap-3">
            <Link to={token ? "/dashboard" : "/signup"} className="sb-btn-primary h-[38px]">
              {token ? "Go to Dashboard" : "Start your project"}
            </Link>
            <Link to="/login" className="sb-btn-secondary h-[38px]">
              Sign in
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/[0.075] bg-sb-surface/40 py-12">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mb-10 flex flex-wrap items-center justify-between gap-4 border-b border-sb-border pb-6 text-xs text-sb-muted">
            <div className="flex items-center gap-2 text-sb-text">
              <ShieldCheck className="h-4 w-4 text-sb-brand" />
              We protect your data with per-project Postgres schemas and Row-Level Security.
            </div>
            <div className="flex items-center gap-4 font-mono">
              <span>JWT Auth</span>
              <span>RLS Enforced</span>
              <span>Self-Hosted Ready</span>
            </div>
          </div>

          <div className="grid gap-8 sm:grid-cols-2 md:grid-cols-5">
            <div className="md:col-span-2">
              <div className="flex items-center gap-2 font-semibold text-sb-text">
                <Zap className="h-4 w-4 text-sb-brand" />
                grepbase
              </div>
              <p className="mt-2 max-w-xs text-xs text-sb-muted">
                Self-hosted Supabase-compatible backend &amp; Studio built with Postgres, FastAPI,
                Redis, and RustFS.
              </p>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-sb-text">Product</h3>
              <ul className="mt-3 space-y-2 text-xs text-sb-muted">
                <li><a href="#products" className="hover:text-sb-text">Database</a></li>
                <li><a href="#products" className="hover:text-sb-text">Auth</a></li>
                <li><a href="#products" className="hover:text-sb-text">Functions</a></li>
                <li><a href="#products" className="hover:text-sb-text">Realtime</a></li>
                <li><a href="#products" className="hover:text-sb-text">Storage</a></li>
                <li><a href="#products" className="hover:text-sb-text">Vector</a></li>
                <li><a href="#products" className="hover:text-sb-text">Cron</a></li>
              </ul>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-sb-text">Studio</h3>
              <ul className="mt-3 space-y-2 text-xs text-sb-muted">
                <li><Link to="/dashboard/editor" className="hover:text-sb-text">Table Editor</Link></li>
                <li><Link to="/dashboard/sql" className="hover:text-sb-text">SQL Editor</Link></li>
                <li><Link to="/dashboard/integrations" className="hover:text-sb-text">Integrations</Link></li>
                <li><Link to="/dashboard/ai" className="hover:text-sb-text">AI Assistant</Link></li>
              </ul>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-sb-text">Account</h3>
              <ul className="mt-3 space-y-2 text-xs text-sb-muted">
                <li><Link to="/login" className="hover:text-sb-text">Sign in</Link></li>
                <li><Link to="/signup" className="hover:text-sb-text">Start your project</Link></li>
                <li><Link to="/dashboard" className="hover:text-sb-text">Dashboard</Link></li>
              </ul>
            </div>
          </div>

          <div className="mt-10 border-t border-sb-border pt-6 text-xs text-sb-muted">
            © {new Date().getFullYear()} GrepBase — Open Source Self-Hosted Platform
          </div>
        </div>
      </footer>
    </div>
  );
}
