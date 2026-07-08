import { createFileRoute, Link } from "@tanstack/react-router";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";
import { motion } from "framer-motion";
import {
  ArrowUpRight, TrendingUp, Calendar, Flame, Compass, ChevronRight,
  Sparkles, Trophy, Loader2,
} from "lucide-react";
import {
  Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer,
} from "recharts";
import { apiFetch } from "@/lib/api/client";
import { useDashboard } from "@/lib/api/dashboard";
import { useRecruiters } from "@/lib/api/hooks";
import { ScoreRing } from "@/components/dashboard/score-ring";
import { Pill, SectionHeader } from "@/components/dashboard/primitives";
import { EmptyState, LoadingState } from "@/components/dashboard/states";

export const Route = createFileRoute("/app/")({
  head: () => ({ meta: [{ title: "Dashboard · FutureHire AI" }] }),
  component: Dashboard,
});

function Dashboard() {
  const { data, isLoading, isError } = useDashboard();
  const recruitersQuery = useRecruiters();
  const qc = useQueryClient();
  const [analyzing, setAnalyzing] = useState(false);

  async function runAnalysis() {
    setAnalyzing(true);
    try {
      await apiFetch("/dashboard/refresh", { method: "POST" });
      await qc.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Analysis complete — dashboard updated.");
    } catch {
      toast.error("Couldn't run analysis. Make sure you've set a target role in onboarding.");
    } finally {
      setAnalyzing(false);
    }
  }

  if (isLoading) return <LoadingState label="Loading your dashboard…" />;
  if (isError || !data) {
    return (
      <EmptyState
        title="Sign in to see your dashboard"
        description="Your Career OS populates as you upload a resume, connect GitHub, and run analysis."
        action={
          <Link to="/login" className="rounded-xl bg-primary px-4 py-2 text-sm font-medium text-primary-foreground">
            Sign in
          </Link>
        }
      />
    );
  }

  const { user, readiness, placementProbability, salary, skillRadar, roadmap, missions, achievements } = data;
  const recruiters = recruitersQuery.data ?? [];
  const hasReadiness = readiness.score > 0;

  return (
    <div className="space-y-8">
      {/* Welcome */}
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-3">
        <div>
          <div className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground">
            {new Date().toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" })}
          </div>
          <h1 className="text-3xl font-semibold tracking-tight mt-1">
            Welcome back, {user.name.split(" ")[0]}.
          </h1>
          <p className="text-muted-foreground mt-1 max-w-xl">
            {user.targetRole ? (
              <>
                You're working toward a <span className="text-foreground font-medium">{user.targetRole}</span> role
                {readiness.daysToTarget != null && <> in about <span className="text-foreground font-medium">{readiness.daysToTarget} days</span></>}.
                {readiness.delta > 0
                  ? <> You've gained <span className="text-success font-medium">+{readiness.delta} readiness points</span> since your last check.</>
                  : <> Here's where you stand today.</>}
              </>
            ) : (
              "Set your target role in onboarding to start tracking your progress."
            )}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Pill tone="success"><Flame className="size-3" /> {user.streak}-day streak</Pill>
          <Pill tone="primary">Level {user.level}</Pill>
        </div>
      </div>

      {/* Hero Score + Career GPS */}
      <div className="grid grid-cols-12 gap-5">
        <motion.div
          initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}
          className="col-span-12 lg:col-span-4 card-elev p-7 relative overflow-hidden"
        >
          <div className="absolute inset-0 bg-gradient-glow opacity-40 pointer-events-none" />
          <div className="relative">
            <div className="flex items-center justify-between mb-1">
              <span className="text-sm font-semibold tracking-tight">Job Readiness</span>
              {readiness.delta !== 0 && <Pill tone="success"><TrendingUp className="size-3" /> {readiness.delta > 0 ? "+" : ""}{readiness.delta} this week</Pill>}
            </div>
            <p className="text-xs text-muted-foreground mb-5">How prepared you are for {user.targetRole ?? "your target role"}, scored out of 100.</p>
            <div className="flex justify-center"><ScoreRing value={readiness.score} size={200} /></div>
            <p className="mt-4 text-center text-sm text-muted-foreground">
              {readinessVerdict(readiness.score)}
            </p>
            <div className="mt-5 grid grid-cols-2 gap-3 text-center">
              <Stat label="Skill level" value={readiness.level} tone="success" />
              <Stat label="Ahead of" value={readiness.topPercentile != null ? `${100 - readiness.topPercentile}% of peers` : "—"} tone="primary" />
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.08 }}
          className="col-span-12 lg:col-span-8 card-elev p-7"
        >
          <div className="flex items-start justify-between mb-6">
            <div>
              <div className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
                <Compass className="size-3.5" /> Your career path
              </div>
              <h3 className="text-xl font-semibold tracking-tight mt-1">From where you are to {user.targetRole ?? "your target role"}</h3>
            </div>
            {readiness.daysToTarget != null && (
              <Pill tone="primary"><Calendar className="size-3" /> ~{readiness.daysToTarget} days to go</Pill>
            )}
          </div>

          {hasReadiness ? (
            <div className="relative pl-6">
              <div className="absolute left-2 top-2 bottom-2 w-px bg-gradient-to-b from-success via-primary to-border" />
              <Milestone label="Current" body={`${readiness.level} · ${readiness.score}/100 readiness`} tone="success" />
              {user.targetRole && (
                <Milestone label="Target" body={`${user.targetRole}${user.expectedSalary ? ` · ${user.expectedSalary}` : ""}`} tone="default" />
              )}
            </div>
          ) : (
            <div className="space-y-4">
              <p className="text-sm text-muted-foreground">Run analysis to map your path. Upload a resume and connect GitHub for a more precise readiness score.</p>
              <div className="flex flex-wrap items-center gap-3">
                <button
                  onClick={runAnalysis}
                  disabled={analyzing}
                  className="inline-flex items-center gap-2 rounded-lg bg-gradient-brand px-4 py-2 text-sm font-semibold disabled:opacity-60"
                >
                  {analyzing ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}
                  {analyzing ? "Analyzing…" : "Run analysis"}
                </button>
                <Link to="/app/resume" className="text-xs text-primary inline-flex items-center gap-1 hover:underline">
                  Upload a resume <ChevronRight className="size-3" />
                </Link>
              </div>
            </div>
          )}

          <div className="mt-6 grid grid-cols-3 gap-3">
            <Mini label="Time to target" value={readiness.daysToTarget != null ? `${readiness.daysToTarget} days` : "—"} hint="At your current pace" />
            <Mini label="Expected salary gain" value={salary.growth != null ? `+${salary.growth}%` : "—"} hint="Vs. today" accent />
            <Mini label="Projected salary" value={salary.projected ?? "—"} hint="On reaching target" accent />
          </div>
        </motion.div>
      </div>

      {/* Placement Probability */}
      <section>
        <SectionHeader eyebrow="Your chances by role" title="How likely you are to get hired, by role" description="Your estimated chance of landing each role today, based on your resume, GitHub, and skills." />
        {placementProbability.length === 0 ? (
          <EmptyState title="No placement estimate yet" description="Run analysis to estimate your fit across roles." />
        ) : (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {placementProbability.map((p, i) => (
              <motion.div key={p.role} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay: i * 0.06 }}
                className="card-elev p-5 hover:-translate-y-0.5 transition-transform group cursor-pointer">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm font-medium">{p.role}</span>
                  <ArrowUpRight className="size-3.5 text-muted-foreground group-hover:text-primary transition-colors" />
                </div>
                <div className="flex items-baseline gap-1">
                  <span className="text-3xl font-semibold tracking-tight tabular-nums">{p.value}</span>
                  <span className="text-muted-foreground text-sm">%</span>
                </div>
                <div className="mt-3 h-1.5 rounded-full bg-secondary overflow-hidden">
                  <motion.div initial={{ width: 0 }} animate={{ width: `${p.value}%` }} transition={{ duration: 1, delay: 0.2 + i * 0.06, ease: [0.16, 1, 0.3, 1] }}
                    className="h-full rounded-full" style={{ background: p.color }} />
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </section>

      {/* Skill Radar + Salary/Missions */}
      <div className="grid grid-cols-12 gap-5">
        <div className="col-span-12 lg:col-span-7 card-elev p-7">
          <div className="flex items-start justify-between mb-2">
            <div>
              <div className="text-xs font-medium text-muted-foreground">Skill comparison</div>
              <h3 className="text-xl font-semibold tracking-tight mt-1">Your skills vs. people in similar roles</h3>
            </div>
            <div className="flex items-center gap-3 text-xs">
              <span className="inline-flex items-center gap-1.5"><span className="size-2 rounded-full bg-primary" /> You</span>
              <span className="inline-flex items-center gap-1.5"><span className="size-2 rounded-full bg-muted-foreground" /> Typical peer</span>
            </div>
          </div>
          {skillRadar.some((s) => s.you > 0) ? (
            <div className="h-[320px] -mx-4">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={skillRadar}>
                  <PolarGrid stroke="oklch(1 0 0 / 0.08)" />
                  <PolarAngleAxis dataKey="skill" tick={{ fill: "oklch(0.78 0.02 270)", fontSize: 11 }} />
                  <PolarRadiusAxis stroke="oklch(1 0 0 / 0.1)" tick={false} axisLine={false} />
                  <Radar dataKey="peers" stroke="oklch(0.68 0.02 270)" fill="oklch(0.68 0.02 270)" fillOpacity={0.1} strokeWidth={1.5} />
                  <Radar dataKey="you" stroke="oklch(0.66 0.20 275)" fill="oklch(0.66 0.20 275)" fillOpacity={0.3} strokeWidth={2} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground py-10 text-center">Add skills to your profile to see how you compare to people in similar roles.</p>
          )}
        </div>

        <div className="col-span-12 lg:col-span-5 space-y-5">
          <div className="card-elev p-6">
            <div className="text-sm font-semibold tracking-tight">Estimated salary</div>
            <p className="text-xs text-muted-foreground mb-4">What you could earn now vs. after reaching your target.</p>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="text-xs text-muted-foreground">If you applied today</div>
                <div className="text-2xl font-semibold tracking-tight mt-1">{salary.current ?? "—"}</div>
              </div>
              <div className="rounded-lg bg-gradient-brand/10 border border-primary/20 p-3">
                <div className="text-xs text-primary">After your target</div>
                <div className="text-2xl font-semibold tracking-tight mt-1 text-primary">{salary.projected ?? "—"}</div>
              </div>
            </div>
          </div>

          <div className="card-elev p-6">
            <div className="flex items-center justify-between mb-1">
              <div className="text-sm font-semibold tracking-tight">This week's tasks</div>
              <Pill tone="primary"><Sparkles className="size-3" /> Earn XP</Pill>
            </div>
            <p className="text-xs text-muted-foreground mb-4">Small steps that raise your readiness score.</p>
            {missions.length === 0 ? (
              <p className="text-sm text-muted-foreground">No active tasks yet — run analysis to get personalized ones.</p>
            ) : (
              <ul className="space-y-3">
                {missions.map((m) => (
                  <li key={m.id} className="group">
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-sm font-medium pr-3">{m.name}</span>
                      <span className="font-mono text-[10px] text-muted-foreground shrink-0">+{m.xp} XP</span>
                    </div>
                    <div className="h-1 rounded-full bg-secondary overflow-hidden">
                      <div className={`h-full rounded-full ${m.progress === 100 ? "bg-success" : "bg-gradient-brand"}`} style={{ width: `${m.progress}%` }} />
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      {/* Roadmap timeline */}
      <section>
        <SectionHeader eyebrow="Your roadmap" title="Your week-by-week plan" description="A step-by-step path built for your target role. It updates as you complete tasks." />
        {roadmap.length === 0 ? (
          <EmptyState title="No roadmap yet" description="Generate a roadmap from the Career GPS page once you've added skills or a resume."
            action={<Link to="/app/roadmap" className="rounded-xl bg-primary px-4 py-2 text-sm font-medium text-primary-foreground">Go to roadmap</Link>} />
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4">
            {roadmap.map((r, i) => (
              <motion.div key={r.week} initial={{ opacity: 0, y: 12 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }}
                transition={{ duration: 0.4, delay: i * 0.06 }}
                className={`card-elev p-5 ${r.status === "in_progress" ? "border-primary/40 shadow-glow" : ""}`}>
                <div className="flex items-center justify-between mb-1">
                  <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{r.week}</div>
                  {r.status === "completed" && <Pill tone="success">Done</Pill>}
                  {r.status === "in_progress" && <Pill tone="primary">Live</Pill>}
                  {r.status === "upcoming" && <Pill>Upcoming</Pill>}
                </div>
                <div className="font-semibold mb-3">{r.title}</div>
                <ul className="space-y-2.5">
                  {r.tasks.map((t) => (
                    <li key={t.name} className="flex items-start gap-2 text-xs">
                      <span className={`mt-1 size-1.5 rounded-full shrink-0 ${t.priority === "high" ? "bg-destructive" : "bg-warning"}`} />
                      <div className="flex-1">
                        <div className="text-foreground">{t.name}</div>
                        {t.duration && <div className="font-mono text-[10px] text-muted-foreground mt-0.5">{t.duration}</div>}
                      </div>
                    </li>
                  ))}
                </ul>
              </motion.div>
            ))}
          </div>
        )}
      </section>

      {/* Recruiter simulation + Achievements */}
      <div className="grid grid-cols-12 gap-5">
        <div className="col-span-12 lg:col-span-8 card-elev p-7">
          <div className="flex items-start justify-between mb-5">
            <div>
              <div className="text-xs font-medium text-muted-foreground">Recruiter view</div>
              <h3 className="text-xl font-semibold tracking-tight mt-1">How likely recruiters are to hire you</h3>
            </div>
            <Link to="/app/interviews" className="text-xs text-primary inline-flex items-center gap-1 hover:underline">
              Run a simulation <ChevronRight className="size-3" />
            </Link>
          </div>
          {recruiters.length === 0 ? (
            <p className="text-sm text-muted-foreground">No recruiter simulations yet. Run one to see how Startup, MNC, and FAANG recruiters score you.</p>
          ) : (
            <div className="space-y-3">
              {recruiters.map((r) => (
                <div key={r.id} className="rounded-xl border border-border bg-surface/60 p-4 hover:border-primary/30 transition-colors">
                  <div className="flex items-center justify-between mb-2">
                    <div>
                      <div className="text-sm font-semibold">{r.type}</div>
                      <div className="text-xs text-muted-foreground">{[r.company, r.tone].filter(Boolean).join(" · ")}</div>
                    </div>
                    <div className="text-right">
                      <div className={`text-2xl font-semibold tabular-nums ${r.hireProbability >= 75 ? "text-success" : r.hireProbability >= 55 ? "text-warning" : "text-destructive"}`}>{Math.round(r.hireProbability)}%</div>
                      <div className="text-[10px] text-muted-foreground">chance of hire</div>
                    </div>
                  </div>
                  {r.suggestions && <p className="text-xs text-muted-foreground mt-2"><span className="text-foreground font-medium">Fix:</span> {r.suggestions}</p>}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="col-span-12 lg:col-span-4 card-elev p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="text-sm font-semibold tracking-tight">Achievements</div>
            <span className="text-xs text-muted-foreground">{achievements.filter((a) => a.unlocked).length} of {achievements.length} unlocked</span>
          </div>
          {achievements.length === 0 ? (
            <p className="text-sm text-muted-foreground">Achievements unlock as you make progress.</p>
          ) : (
            <div className="grid grid-cols-3 gap-2">
              {achievements.map((a) => (
                <div key={a.name} title={a.name}
                  className={`aspect-square rounded-xl border p-2 flex flex-col items-center justify-center text-center ${a.unlocked ? "border-primary/30 bg-primary/10 text-primary" : "border-border bg-surface/40 text-muted-foreground opacity-60"}`}>
                  <Trophy className="size-5 mb-1" />
                  <div className="text-[9px] font-medium leading-tight">{a.name}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value, tone }: { label: string; value: string; tone: "success" | "primary" }) {
  return (
    <div className="rounded-lg border border-border bg-surface/60 p-3">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className={`text-sm font-semibold mt-1 leading-tight ${tone === "success" ? "text-success" : "text-primary"}`}>{value}</div>
    </div>
  );
}

function Milestone({ label, body, tone }: { label: string; body: string; tone: "success" | "primary" | "default" }) {
  return (
    <div className="relative pb-6 last:pb-0">
      <div className={`absolute -left-[18px] top-1 size-3 rounded-full border-2 border-background ${tone === "success" ? "bg-success shadow-[0_0_10px_currentColor]" : tone === "primary" ? "bg-primary pulse-ring" : "bg-muted"}`} />
      <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
      <div className="text-sm font-medium mt-0.5">{body}</div>
    </div>
  );
}

function Mini({ label, value, accent, hint }: { label: string; value: string; accent?: boolean; hint?: string }) {
  return (
    <div className={`rounded-lg border p-3 ${accent ? "border-primary/30 bg-primary/5" : "border-border bg-surface/60"}`}>
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className={`text-base font-semibold mt-0.5 ${accent ? "text-primary" : ""}`}>{value}</div>
      {hint && <div className="text-[10px] text-muted-foreground mt-0.5">{hint}</div>}
    </div>
  );
}

// Turns a 0-100 readiness score into a plain-language verdict so the number
// means something to a first-time viewer.
function readinessVerdict(score: number): string {
  if (score <= 0) return "Run analysis to get your score.";
  if (score < 40) return "Early stage — solid foundations to build on.";
  if (score < 60) return "Getting there — a few focused weeks will move the needle.";
  if (score < 80) return "Strong — you're competitive for most openings.";
  return "Excellent — you're ready to apply with confidence.";
}
