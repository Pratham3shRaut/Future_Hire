import { createFileRoute } from "@tanstack/react-router";
import { Sparkles, Clock } from "lucide-react";
import { toast } from "sonner";
import { SectionHeader, Pill } from "@/components/dashboard/primitives";
import { EmptyState, LoadingState } from "@/components/dashboard/states";
import { useProjects, useGenerateProjects } from "@/lib/api/hooks";
import { ApiError } from "@/lib/api/client";

export const Route = createFileRoute("/app/projects")({
  head: () => ({ meta: [{ title: "AI Project Generator · FutureHire AI" }] }),
  component: Page,
});

function Page() {
  const { data, isLoading } = useProjects();
  const generate = useGenerateProjects();

  async function onGenerate() {
    try {
      await generate.mutateAsync(3);
      toast.success("Projects generated.");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Generation failed.");
    }
  }

  const genBtn = (
    <button onClick={onGenerate} disabled={generate.isPending} className="inline-flex items-center gap-2 rounded-lg bg-gradient-brand px-4 py-2 text-sm font-semibold disabled:opacity-60">
      <Sparkles className="size-4" /> {generate.isPending ? "Generating…" : "Generate projects"}
    </button>
  );

  const tone = (d: string) => (d === "hard" ? "danger" : d === "medium" ? "warning" : "success");

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="Projects"
        title="Portfolio project ideas built for you"
        description="Real, resume-worthy project ideas matched to your skill level and target role — each one comes with the tech to use and how long it should take."
        action={genBtn}
      />
      {isLoading ? (
        <LoadingState label="Loading your projects…" />
      ) : !data || data.length === 0 ? (
        <EmptyState title="No projects yet" description="Generate AI project ideas tailored to your target role. Requires a Gemini key on the backend." action={genBtn} />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {data.map((p) => (
            <div key={p.id} className="card-elev p-6 hover:-translate-y-0.5 transition-transform">
              <div className="flex items-start justify-between mb-3">
                <div className="font-semibold text-lg pr-3">{p.title}</div>
                <Pill tone={tone(p.difficulty)}>{p.difficulty}</Pill>
              </div>
              {p.problemStatement && <p className="text-sm text-muted-foreground">{p.problemStatement}</p>}
              {p.impact && <p className="text-xs text-primary mt-2">{p.impact}</p>}
              <div className="mt-4 flex flex-wrap gap-1.5">
                {p.techStack.map((s) => (
                  <span key={s} className="font-mono text-[10px] rounded-md border border-border bg-secondary px-2 py-0.5">{s}</span>
                ))}
              </div>
              {p.estimatedDuration && (
                <div className="mt-5 pt-4 border-t border-border flex items-center justify-between">
                  <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground"><Clock className="size-3.5" /> {p.estimatedDuration}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
