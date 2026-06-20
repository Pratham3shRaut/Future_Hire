import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import {
  Target, DollarSign, GraduationCap, Calendar, Github, Linkedin, Globe,
  ArrowRight, ArrowLeft, Check, Upload, FileText, Sparkles, X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { submitOnboarding, uploadResume } from "@/lib/api/auth";
import { ApiError, isAuthenticated } from "@/lib/api/client";

export const Route = createFileRoute("/onboarding")({
  head: () => ({
    meta: [
      { title: "Set up your Career OS · FutureHire AI" },
      { name: "description", content: "Tell us your goal so we can build your roadmap." },
    ],
  }),
  component: Onboarding,
});

const STEPS = ["Your goal", "Your background", "Resume"] as const;

function Onboarding() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  // Form state — one source of truth so values survive moving between steps.
  const [targetRole, setTargetRole] = useState("");
  const [expectedSalary, setExpectedSalary] = useState("");
  const [careerGoal, setCareerGoal] = useState("");
  const [university, setUniversity] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [resume, setResume] = useState<File | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  // Onboarding only makes sense for a logged-in user (register/login set the
  // token before sending us here). Bounce anyone who lands here cold.
  useEffect(() => {
    if (!isAuthenticated()) navigate({ to: "/login" });
  }, [navigate]);

  const canAdvance = step > 0 || targetRole.trim().length >= 2;

  async function finish() {
    setSubmitting(true);
    try {
      // Upload + analyze the resume FIRST: analysis persists the user's skills,
      // and submitOnboarding fires the pipeline (skill gap / readiness / roadmap)
      // which must see those skills to produce a non-empty first dashboard.
      // Optional — if it fails we still proceed rather than trapping the user.
      if (resume) {
        try {
          await uploadResume(resume, targetRole.trim());
        } catch {
          toast.error("Couldn't analyze your resume, but your profile is saved. Add it later in Resume Lab.");
        }
      }

      await submitOnboarding({
        targetRole: targetRole.trim(),
        expectedSalary: expectedSalary.trim() || undefined,
        careerGoal: careerGoal.trim() || undefined,
        university: university.trim() || undefined,
        graduationYear: graduationYear ? Number(graduationYear) : undefined,
        githubUrl: githubUrl.trim() || undefined,
        linkedinUrl: linkedinUrl.trim() || undefined,
        portfolioUrl: portfolioUrl.trim() || undefined,
      });

      toast.success("All set — building your Career OS…");
      navigate({ to: "/app" });
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Could not reach the server.";
      toast.error(msg);
      setSubmitting(false);
    }
  }

  function next() {
    if (step < STEPS.length - 1) setStep((s) => s + 1);
    else void finish();
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="absolute inset-0 grid-bg opacity-20 pointer-events-none" />
      <div className="relative mx-auto flex min-h-screen max-w-xl flex-col px-6 py-10">
        {/* Header */}
        <Link to="/" className="mb-8 inline-flex items-center gap-2 self-start">
          <div className="size-8 rounded-lg bg-gradient-brand grid place-items-center shadow-glow">
            <span className="font-bold text-sm">F</span>
          </div>
          <span className="font-semibold">FutureHire AI</span>
        </Link>

        {/* Stepper */}
        <div className="mb-8 flex items-center gap-2">
          {STEPS.map((label, i) => (
            <div key={label} className="flex flex-1 items-center gap-2">
              <div
                className={`grid size-7 shrink-0 place-items-center rounded-full text-xs font-semibold transition-colors ${
                  i < step
                    ? "bg-primary text-primary-foreground"
                    : i === step
                      ? "bg-primary/15 text-primary border border-primary/30"
                      : "bg-secondary text-muted-foreground"
                }`}
              >
                {i < step ? <Check className="size-3.5" /> : i + 1}
              </div>
              <span className={`hidden text-xs sm:block ${i === step ? "text-foreground" : "text-muted-foreground"}`}>
                {label}
              </span>
              {i < STEPS.length - 1 && <div className="h-px flex-1 bg-border" />}
            </div>
          ))}
        </div>

        {/* Step body */}
        <div className="flex-1">
          {step === 0 && (
            <Step
              title="What role are you aiming for?"
              subtitle="This anchors your readiness score, skill gaps, and roadmap. You can change it anytime."
            >
              <LabeledInput
                icon={Target}
                label="Target role"
                required
                value={targetRole}
                onChange={setTargetRole}
                placeholder="e.g. Full Stack Developer"
              />
              <LabeledInput
                icon={DollarSign}
                label="Expected salary (optional)"
                value={expectedSalary}
                onChange={setExpectedSalary}
                placeholder="e.g. ₹12 LPA or $90k"
              />
              <p className="text-xs text-muted-foreground">
                We never invent numbers — leave this blank and we’ll only show salary data we actually have.
              </p>
            </Step>
          )}

          {step === 1 && (
            <Step
              title="Tell us about your background"
              subtitle="All optional — the more you share, the sharper your analysis. Skip anything you like."
            >
              <div className="grid grid-cols-2 gap-3">
                <LabeledInput
                  icon={GraduationCap}
                  label="University"
                  value={university}
                  onChange={setUniversity}
                  placeholder="Your college"
                />
                <LabeledInput
                  icon={Calendar}
                  label="Grad year"
                  type="number"
                  value={graduationYear}
                  onChange={setGraduationYear}
                  placeholder="2026"
                />
              </div>
              <div>
                <span className="mb-1.5 block text-xs font-medium text-muted-foreground">
                  Career goal (optional)
                </span>
                <textarea
                  value={careerGoal}
                  onChange={(e) => setCareerGoal(e.target.value)}
                  rows={3}
                  placeholder="e.g. Land a backend role at a product company within 6 months."
                  className="w-full rounded-xl border border-input bg-card px-3 py-2.5 text-sm placeholder:text-muted-foreground focus:border-primary/40 focus:outline-none focus:ring-2 focus:ring-ring/40"
                />
              </div>
              <LabeledInput icon={Github} label="GitHub URL (optional)" value={githubUrl} onChange={setGithubUrl} placeholder="https://github.com/you" />
              <LabeledInput icon={Linkedin} label="LinkedIn URL (optional)" value={linkedinUrl} onChange={setLinkedinUrl} placeholder="https://linkedin.com/in/you" />
              <LabeledInput icon={Globe} label="Portfolio URL (optional)" value={portfolioUrl} onChange={setPortfolioUrl} placeholder="https://yoursite.com" />
            </Step>
          )}

          {step === 2 && (
            <Step
              title="Add your resume"
              subtitle="Optional, but it powers your ATS score and keyword gaps. PDF, DOCX, or TXT under 5 MB. You can also add it later in Resume Lab."
            >
              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.docx,.txt"
                hidden
                onChange={(e) => setResume(e.target.files?.[0] ?? null)}
              />
              {resume ? (
                <div className="flex items-center gap-3 rounded-xl border border-primary/30 bg-primary/10 px-4 py-3">
                  <FileText className="size-5 text-primary" />
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm font-medium">{resume.name}</div>
                    <div className="text-xs text-muted-foreground">{(resume.size / 1024).toFixed(0)} KB</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => { setResume(null); if (fileRef.current) fileRef.current.value = ""; }}
                    className="rounded-md p-1 text-muted-foreground hover:bg-secondary hover:text-foreground"
                  >
                    <X className="size-4" />
                  </button>
                </div>
              ) : (
                <button
                  type="button"
                  onClick={() => fileRef.current?.click()}
                  className="flex w-full flex-col items-center gap-2 rounded-xl border border-dashed border-border bg-card px-6 py-10 text-center transition-colors hover:border-primary/40 hover:bg-secondary"
                >
                  <Upload className="size-6 text-muted-foreground" />
                  <span className="text-sm font-medium">Click to upload your resume</span>
                  <span className="text-xs text-muted-foreground">or skip — you can do this anytime</span>
                </button>
              )}
              <div className="flex items-start gap-2 rounded-lg border border-border bg-card/60 px-3 py-2.5">
                <Sparkles className="mt-0.5 size-4 shrink-0 text-primary" />
                <p className="text-xs text-muted-foreground">
                  When you finish, we run your analysis pipeline — readiness score, skill gaps, Career GPS, and roadmap. It’ll be ready on your dashboard in a moment.
                </p>
              </div>
            </Step>
          )}
        </div>

        {/* Footer nav */}
        <div className="mt-8 flex items-center justify-between">
          {step > 0 ? (
            <button
              type="button"
              onClick={() => setStep((s) => s - 1)}
              disabled={submitting}
              className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2.5 text-sm text-muted-foreground transition-colors hover:text-foreground disabled:opacity-60"
            >
              <ArrowLeft className="size-4" /> Back
            </button>
          ) : (
            <span />
          )}

          <div className="flex items-center gap-3">
            {step < STEPS.length - 1 && (
              <button
                type="button"
                onClick={next}
                disabled={!canAdvance || submitting}
                className="text-sm text-muted-foreground transition-colors hover:text-foreground disabled:opacity-40"
              >
                {step === 0 ? "" : "Skip"}
              </button>
            )}
            <button
              type="button"
              onClick={next}
              disabled={!canAdvance || submitting}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-brand px-5 py-2.5 text-sm font-semibold shadow-glow transition-transform hover:-translate-y-px disabled:translate-y-0 disabled:opacity-60"
            >
              {submitting
                ? "Setting up…"
                : step < STEPS.length - 1
                  ? <>Continue <ArrowRight className="size-4" /></>
                  : <>Finish setup <Check className="size-4" /></>}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function Step({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      <p className="mb-6 mt-2 text-sm text-muted-foreground">{subtitle}</p>
      <div className="space-y-4">{children}</div>
    </div>
  );
}

function LabeledInput({
  icon: Icon, label, value, onChange, ...props
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: string;
  onChange: (v: string) => void;
} & Omit<React.InputHTMLAttributes<HTMLInputElement>, "value" | "onChange">) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-xs font-medium text-muted-foreground">{label}</span>
      <div className="relative">
        <Icon className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
        <input
          {...props}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="h-11 w-full rounded-xl border border-input bg-card pl-10 pr-3 text-sm placeholder:text-muted-foreground transition focus:border-primary/40 focus:outline-none focus:ring-2 focus:ring-ring/40"
        />
      </div>
    </label>
  );
}
