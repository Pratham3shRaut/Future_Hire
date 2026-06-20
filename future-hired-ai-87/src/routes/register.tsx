import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { ArrowRight, Mail, Lock, User } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { AuthShell, Field, Divider, GoogleIcon } from "./login";

import { login, register } from "@/lib/api/auth";
import { ApiError } from "@/lib/api/client";

export const Route = createFileRoute("/register")({
  head: () => ({
    meta: [
      { title: "Create account · FutureHire AI" },
      { name: "description", content: "Start your AI-powered career roadmap in 60 seconds." },
    ],
  }),
  component: Register,
});

function Register() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const fullName = String(form.get("fullName") ?? "");
    const email = String(form.get("email") ?? "");
    const password = String(form.get("password") ?? "");

    setLoading(true);
    try {
      await register({ email, password, fullName });
      await login({ email, password });
      // New users go through the guided onboarding wizard, which collects
      // their goal/background and fires the backend AI pipeline on finish.
      toast.success("Account created. Let's set up your Career OS.");
      navigate({ to: "/onboarding" });
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.message : "Could not reach the server.";
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell title="Create your Career OS" subtitle="Free forever. No credit card. Setup takes about a minute.">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field icon={User} label="Full name" name="fullName" type="text" required placeholder="Your name" />
        <Field icon={Mail} label="Email" name="email" type="email" required placeholder="you@university.edu" />
        <Field icon={Lock} label="Password" name="password" type="password" required minLength={8} placeholder="Min. 8 characters" />
        <button
          type="submit"
          disabled={loading}
          className="w-full h-11 rounded-xl bg-gradient-brand font-semibold shadow-glow hover:-translate-y-px transition-transform disabled:opacity-60 inline-flex items-center justify-center gap-2"
        >
          {loading ? "Creating account…" : <>Create account <ArrowRight className="size-4" /></>}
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
        Already have an account?{" "}
        <Link to="/login" className="text-primary hover:underline">Sign in</Link>
      </p>
    </AuthShell>
  );
}
