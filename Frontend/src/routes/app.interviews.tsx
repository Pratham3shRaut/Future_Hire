import { createFileRoute } from "@tanstack/react-router";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Mic, Brain, Network, Sparkles, Play } from "lucide-react";
import { toast } from "sonner";
import { SectionHeader, Pill } from "@/components/dashboard/primitives";
import { EmptyState, LoadingState } from "@/components/dashboard/states";
import { useInterviews } from "@/lib/api/hooks";
import { apiFetch, ApiError } from "@/lib/api/client";

export const Route = createFileRoute("/app/interviews")({
  head: () => ({ meta: [{ title: "Mock Interviews · FutureHire AI" }] }),
  component: Page,
});

const TYPES = [
  { icon: Brain, title: "Technical", type: "technical", desc: "Coding questions and deep-dives on the languages and tools you use.", color: "primary" },
  { icon: Network, title: "System Design", type: "system_design", desc: "Design real-world systems, guided by a senior-engineer interviewer.", color: "accent" },
  { icon: Sparkles, title: "Behavioral / HR", type: "behavioral", desc: '"Tell me about a time…" questions, with feedback on your answers.', color: "success" },
] as const;

function fmtDuration(secs: number | null): string {
  if (!secs) return "";
  const m = Math.round(secs / 60);
  return `${m}m`;
}

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function Page() {
  const { data, isLoading } = useInterviews();
  const qc = useQueryClient();
  const [starting, setStarting] = useState<string | null>(null);

  async function start(type: string) {
    setStarting(type);
    try {
      await apiFetch("/interviews/start", {
        method: "POST",
        body: JSON.stringify({ interviewType: type, difficulty: "medium", questionCount: 5 }),
      });
      await qc.invalidateQueries({ queryKey: ["interviews"] });
      toast.success("Interview generated — questions ready.");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not start interview.");
    } finally {
      setStarting(null);
    }
  }

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="Mock Interviews"
        title="Practice interviews and get scored"
        description="Run a realistic AI interview, then get a score and feedback on both your technical answers and how clearly you communicate. Pick a type below to begin."
      />

      <div className="grid md:grid-cols-3 gap-4">
        {TYPES.map((t) => (
          <div key={t.title} className="card-elev p-6 hover:-translate-y-0.5 transition-transform">
            <div className={`size-11 rounded-xl bg-${t.color}/10 text-${t.color} border border-${t.color}/20 grid place-items-center mb-4`}>
              <t.icon className="size-5" />
            </div>
            <div className="font-semibold">{t.title}</div>
            <p className="text-sm text-muted-foreground mt-1">{t.desc}</p>
            <div className="flex items-center justify-end mt-5">
              <button onClick={() => start(t.type)} disabled={starting !== null} className="inline-flex items-center gap-1.5 rounded-lg bg-gradient-brand px-3 py-1.5 text-xs font-semibold disabled:opacity-60">
                <Play className="size-3" fill="currentColor" /> {starting === t.type ? "Starting…" : "Start"}
              </button>
            </div>
          </div>
        ))}
      </div>

      <div className="card-elev p-7">
        <div className="flex items-center justify-between mb-5">
          <div>
            <div className="text-xs font-medium text-muted-foreground">Recent sessions</div>
            <h3 className="text-lg font-semibold tracking-tight mt-1">Your past interviews</h3>
          </div>
          {data && data.length > 0 && <Pill tone="primary"><Mic className="size-3" /> {data.length} total</Pill>}
        </div>

        {isLoading ? (
          <LoadingState label="Loading history…" />
        ) : !data || data.length === 0 ? (
          <EmptyState title="No interviews yet" description="Start a mock interview above to build your history." />
        ) : (
          <div className="divide-y divide-border">
            {data.map((h) => (
              <div key={h.id} className="py-4 flex items-center justify-between first:pt-0 last:pb-0">
                <div>
                  <div className="font-medium text-sm capitalize">{h.type.replace(/_/g, " ")}</div>
                  <div className="text-xs text-muted-foreground mt-0.5">{fmtDate(h.createdAt)}{fmtDuration(h.durationSeconds) && ` · ${fmtDuration(h.durationSeconds)}`} · {h.status.replace(/_/g, " ")}</div>
                </div>
                <div className="text-right">
                  {h.score != null ? (
                    <div className={`text-2xl font-semibold tabular-nums ${h.score >= 75 ? "text-success" : h.score >= 60 ? "text-warning" : "text-destructive"}`}>{Math.round(h.score)}</div>
                  ) : (
                    <div className="text-sm text-muted-foreground">in progress</div>
                  )}
                  <div className="text-[10px] text-muted-foreground">out of 100</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
