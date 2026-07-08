import { createFileRoute } from "@tanstack/react-router";
import { useQueryClient } from "@tanstack/react-query";
import { Compass, Flag, MapPin, Target, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { SectionHeader, Pill } from "@/components/dashboard/primitives";
import { EmptyState, LoadingState } from "@/components/dashboard/states";
import { useDashboard } from "@/lib/api/dashboard";
import { useRoadmap } from "@/lib/api/hooks";
import { apiFetch, ApiError } from "@/lib/api/client";
import { useState } from "react";

export const Route = createFileRoute("/app/roadmap")({
  head: () => ({ meta: [{ title: "Career GPS · FutureHire AI" }] }),
  component: Page,
});

function Page() {
  const dash = useDashboard();
  const { data: roadmap, isLoading } = useRoadmap();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(false);

  const readiness = dash.data?.readiness;
  const user = dash.data?.user;

  async function generate() {
    setBusy(true);
    try {
      await apiFetch("/roadmap/generate", { method: "POST" });
      await qc.invalidateQueries({ queryKey: ["roadmap"] });
      await qc.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Roadmap generated.");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not generate a roadmap yet.");
    } finally {
      setBusy(false);
    }
  }

  const genBtn = (
    <button onClick={generate} disabled={busy} className="inline-flex items-center gap-2 rounded-lg bg-gradient-brand px-4 py-2 text-sm font-semibold disabled:opacity-60">
      <RefreshCw className={`size-4 ${busy ? "animate-spin" : ""}`} /> {busy ? "Generating…" : "Generate roadmap"}
    </button>
  );

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="Career GPS"
        title="Your path to the next job offer"
        description="A personalized plan built from your real skill gaps. It recalculates as you make progress."
        action={genBtn}
      />

      <div className="grid lg:grid-cols-3 gap-4">
        <Card icon={MapPin} label="Where you are now" value={readiness?.level ?? "—"} hint={readiness ? `${readiness.score}/100 readiness` : "Run analysis to see"} tone="success" />
        <Card icon={Target} label="Where you're headed" value={user?.targetRole ?? "—"} hint={user?.expectedSalary ? `Target pay: ${user.expectedSalary}` : ""} tone="primary" />
        <Card icon={Flag} label="Time to get there" value={readiness?.daysToTarget != null ? `${readiness.daysToTarget} days` : "—"} hint="At your current pace" />
      </div>

      {isLoading ? (
        <LoadingState label="Loading roadmap…" />
      ) : !roadmap || roadmap.weeks.length === 0 ? (
        <EmptyState title="No roadmap yet" description="Generate a plan from your skill gaps. Add skills / a resume (and a Gemini key for richer plans) first." action={genBtn} />
      ) : (
        <div className="card-elev p-8">
          <div className="flex items-center justify-between mb-6">
            <div className="text-sm font-semibold tracking-tight">{roadmap.title}</div>
            <Pill tone="primary">{Math.round(roadmap.progressPct)}% complete</Pill>
          </div>
          <div className="relative pl-8">
            <div className="absolute left-3 top-2 bottom-2 w-px bg-border" />
            {roadmap.weeks.map((r) => (
              <div key={r.week} className="relative pb-8 last:pb-0">
                <div className={`absolute -left-[18px] top-1 size-3.5 rounded-full border-2 border-background ${r.status === "completed" ? "bg-success" : r.status === "in_progress" ? "bg-primary pulse-ring" : "bg-muted"}`} />
                <div className="flex items-center gap-3 mb-3">
                  <div className="text-xs font-medium text-muted-foreground">{r.week}</div>
                  <div className="font-semibold">{r.title}</div>
                  {r.status === "completed" && <Pill tone="success">Completed</Pill>}
                  {r.status === "in_progress" && <Pill tone="primary">In progress</Pill>}
                </div>
                <div className="grid md:grid-cols-3 gap-3">
                  {r.tasks.map((t) => (
                    <div key={t.name} className="rounded-lg border border-border bg-surface/60 p-3">
                      <div className="text-sm font-medium">{t.name}</div>
                      <div className="flex items-center gap-2 mt-2">
                        <Pill tone={t.priority === "high" ? "danger" : "warning"}>{t.priority}</Pill>
                        {t.duration && <span className="font-mono text-[10px] text-muted-foreground">{t.duration}</span>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function Card({ icon: Icon, label, value, hint, tone }: {
  icon: typeof Compass; label: string; value: string; hint: string; tone?: "primary" | "success";
}) {
  return (
    <div className={`card-elev p-6 ${tone === "primary" ? "border-primary/30" : tone === "success" ? "border-success/30" : ""}`}>
      <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
        <Icon className="size-3.5" /> {label}
      </div>
      <div className="text-2xl font-semibold tracking-tight mt-2">{value}</div>
      {hint && <div className="text-xs text-muted-foreground mt-1">{hint}</div>}
    </div>
  );
}
