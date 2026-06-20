import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { ArrowRight, Mail, Lock } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { login } from "@/lib/api/auth";
import { ApiError } from "@/lib/api/client";

export const Route = createFileRoute("/login")({
  head: () => ({
    meta: [
      { title: "Sign in · FutureHire AI" },
      { name: "description", content: "Sign in to your AI Career Operating System." },
    ],
  }),
  component: Login,
});

function Login() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const email = String(form.get("email") ?? "");
    const password = String(form.get("password") ?? "");
    setLoading(true);
    try {
      const user = await login({ email, password });
      toast.success(`Welcome back, ${user.fullName.split(" ")[0]}.`);
      navigate({ to: "/app" });
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.message : "Could not reach the server.";
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell title="Welcome back" subtitle="Pick up exactly where you left off.">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field icon={Mail} label="Email" name="email" type="email" required placeholder="you@university.edu" />
        <Field icon={Lock} label="Password" name="password" type="password" required placeholder="Your password" />
        <button
          type="submit"
          disabled={loading}
          className="w-full h-11 rounded-xl bg-gradient-brand font-semibold shadow-glow hover:-translate-y-px transition-transform disabled:opacity-60 inline-flex items-center justify-center gap-2"
        >
          {loading ? "Signing in…" : <>Sign in <ArrowRight className="size-4" /></>}
        </button>
      </form>

      <Divider />

      <button
        type="button"
        onClick={() => toast.info("Google login needs GOOGLE_CLIENT_ID configured in the backend .env.")}
        className="w-full h-11 rounded-xl border border-border bg-card hover:bg-secondary transition-colors inline-flex items-center justify-center gap-3 font-medium"
      >
        <GoogleIcon />
        Continue with Google
      </button>

      <p className="text-center text-sm text-muted-foreground mt-6">
        New here?{" "}
        <Link to="/register" className="text-primary hover:underline">Create an account</Link>
      </p>
    </AuthShell>
  );
}

export function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-background">
      <div className="relative hidden lg:block overflow-hidden border-r border-border">
        <div className="absolute inset-0 grid-bg opacity-40" />
        <div className="absolute inset-0 bg-gradient-glow" />
        <div className="relative h-full p-12 flex flex-col justify-between">
          <Link to="/" className="flex items-center gap-2">
            <div className="size-8 rounded-lg bg-gradient-brand grid place-items-center">
              <span className="font-bold text-sm">F</span>
            </div>
            <span className="font-semibold">FutureHire AI</span>
          </Link>
          <div className="space-y-4 max-w-md">
            <div className="font-mono text-[11px] uppercase tracking-[0.22em] text-primary">Career OS</div>
            <h2 className="text-4xl font-semibold tracking-tight text-balance">
              Your AI Career Operating System.
            </h2>
            <p className="text-sm text-muted-foreground leading-relaxed">
              Upload your resume, connect GitHub, and get a continuously updated
              readiness score, skill-gap analysis, roadmap, and recruiter feedback —
              all from your real data.
            </p>
          </div>
          <div className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground">
            Resume · GitHub · Career GPS · Mock Interviews
          </div>
        </div>
      </div>

      <div className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-sm">
          <Link to="/" className="lg:hidden inline-flex items-center gap-2 mb-8">
            <div className="size-8 rounded-lg bg-gradient-brand grid place-items-center">
              <span className="font-bold text-sm">F</span>
            </div>
            <span className="font-semibold">FutureHire AI</span>
          </Link>
          <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
          <p className="text-sm text-muted-foreground mt-2 mb-8">{subtitle}</p>
          {children}
        </div>
      </div>
    </div>
  );
}

export function Field({
  icon: Icon, label, ...props
}: { icon: React.ComponentType<{ className?: string }>; label: string } & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="block">
      <span className="text-xs font-medium text-muted-foreground block mb-1.5">{label}</span>
      <div className="relative">
        <Icon className="size-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          {...props}
          className="w-full h-11 pl-10 pr-3 rounded-xl border border-input bg-card text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring/40 focus:border-primary/40 transition"
        />
      </div>
    </label>
  );
}

export function Divider() {
  return (
    <div className="flex items-center gap-3 my-5">
      <div className="flex-1 h-px bg-border" />
      <span className="text-[10px] font-mono uppercase tracking-[0.22em] text-muted-foreground">Or</span>
      <div className="flex-1 h-px bg-border" />
    </div>
  );
}

export function GoogleIcon() {
  return (
    <svg className="size-4" viewBox="0 0 24 24">
      <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
      <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.99.66-2.25 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A10.99 10.99 0 0 0 12 23z"/>
      <path fill="#FBBC05" d="M5.84 14.1A6.6 6.6 0 0 1 5.5 12c0-.73.13-1.44.34-2.1V7.06H2.18A11 11 0 0 0 1 12c0 1.77.42 3.45 1.18 4.94l3.66-2.84z"/>
      <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84C6.71 7.31 9.14 5.38 12 5.38z"/>
    </svg>
  );
}
