import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Database, ArrowLeft, Lock } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { ErrorBanner } from "../components/ErrorBanner";

interface LoginPageProps {
  initialMode?: "login" | "signup";
}

export function LoginPage({ initialMode = "login" }: LoginPageProps) {
  const { token, login, signup } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "signup">(initialMode);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setMode(initialMode);
  }, [initialMode]);

  useEffect(() => {
    if (token) {
      navigate("/dashboard", { replace: true });
    }
  }, [token, navigate]);

  async function handleSubmit(e: FormEvent): Promise<void> {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await signup(email, password);
      }
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid min-h-screen bg-sb-bg text-sb-text lg:grid-cols-2">
      <div className="flex flex-col justify-between p-6 sm:p-10">
        <div className="flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 text-sm font-semibold text-sb-text">
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-sb-brand/15 text-sb-brand">
              <Database className="h-4 w-4" />
            </span>
            <span>grepbase</span>
            <span className="rounded border border-sb-border bg-sb-surface px-1.5 py-0.5 font-mono text-[10px] text-sb-muted">
              Studio
            </span>
          </Link>
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-xs text-sb-muted transition hover:text-sb-text"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to home
          </Link>
        </div>

        <div className="mx-auto w-full max-w-sm py-12">
          <h1 className="text-2xl font-semibold tracking-tight text-sb-text">
            {mode === "login" ? "Welcome back" : "Get started"}
          </h1>
          <p className="mt-1.5 text-sm text-sb-muted">
            {mode === "login"
              ? "Sign in to your GrepBase Studio account"
              : "Create a new self-hosted GrepBase account"}
          </p>

          <div className="mt-6">
            <ErrorBanner error={error} />
          </div>

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label htmlFor="auth-email" className="mb-1.5 block text-xs font-medium text-sb-muted">
                Email
              </label>
              <input
                id="auth-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="sb-input w-full py-2"
                placeholder="you@example.com"
              />
            </div>

            <div>
              <label htmlFor="auth-password" className="mb-1.5 block text-xs font-medium text-sb-muted">
                Password
              </label>
              <input
                id="auth-password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="sb-input w-full py-2"
                placeholder="••••••••"
              />
            </div>

            <button type="submit" disabled={loading} className="sb-btn-primary w-full py-2.5">
              {loading ? "Working..." : mode === "login" ? "Sign In" : "Create Account"}
            </button>
          </form>

          <div className="mt-6 text-center text-xs text-sb-muted">
            {mode === "login" ? (
              <>
                Don&apos;t have an account?{" "}
                <button
                  type="button"
                  onClick={() => setMode("signup")}
                  className="font-medium text-sb-text underline decoration-sb-border underline-offset-4 hover:text-sb-brand"
                >
                  Sign Up Now
                </button>
              </>
            ) : (
              <>
                Have an account?{" "}
                <button
                  type="button"
                  onClick={() => setMode("login")}
                  className="font-medium text-sb-text underline decoration-sb-border underline-offset-4 hover:text-sb-brand"
                >
                  Sign In Now
                </button>
              </>
            )}
          </div>
        </div>

        <p className="text-center text-xs text-sb-muted lg:text-left">
          By continuing, you agree to GrepBase&apos;s self-hosted workspace terms.
        </p>
      </div>

      <div className="hidden flex-col justify-center border-l border-sb-border bg-sb-surface px-12 lg:flex">
        <div className="mx-auto max-w-md space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-sb-border bg-sb-bg px-3 py-1 text-xs text-sb-muted">
            <Lock className="h-3.5 w-3.5 text-sb-brand" />
            JWT + Row-Level Security
          </div>
          <blockquote className="text-xl font-medium leading-relaxed text-sb-text">
            &ldquo;Spin up an isolated Postgres schema, auto-generated REST API, object storage,
            edge functions, and cron queues in seconds — all running in your own stack.&rdquo;
          </blockquote>
          <div className="flex items-center gap-3 pt-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-full border border-sb-border bg-sb-surface-2 font-mono text-xs text-sb-brand">
              GB
            </div>
            <div>
              <div className="text-sm font-medium text-sb-text">GrepBase Self-Hosted</div>
              <div className="text-xs text-sb-muted">Postgres 16 · FastAPI · Redis · RustFS</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
