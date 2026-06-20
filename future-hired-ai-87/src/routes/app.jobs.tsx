import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Briefcase } from "lucide-react";
import { toast } from "sonner";
import { SectionHeader, Pill } from "@/components/dashboard/primitives";
import { LoadingState } from "@/components/dashboard/states";
import { useApplicationBoard, useCreateApplication, type Application } from "@/lib/api/hooks";

export const Route = createFileRoute("/app/jobs")({
  head: () => ({ meta: [{ title: "Applications · FutureHire AI" }] }),
  component: Page,
});

const COLS = [
  { key: "wishlist", title: "Want to apply", tone: "default" as const },
  { key: "applied", title: "Applied", tone: "primary" as const },
  { key: "interviewing", title: "Interviewing", tone: "warning" as const },
  { key: "offer", title: "Offer", tone: "success" as const },
  { key: "rejected", title: "Rejected", tone: "danger" as const },
] as const;

function Page() {
  const { data, isLoading } = useApplicationBoard();
  const create = useCreateApplication();
  const [adding, setAdding] = useState(false);
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");

  async function addApplication() {
    if (!company.trim() || !role.trim()) return;
    try {
      await create.mutateAsync({ company: company.trim(), role: role.trim(), stage: "wishlist" });
      setCompany(""); setRole(""); setAdding(false);
      toast.success("Application added to wishlist.");
    } catch {
      toast.error("Could not add application.");
    }
  }

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="Applications"
        title="Track every job you apply to"
        description="Move each job across the columns as you progress — from a role you'd like, to applied, interviewing, and offer."
        action={
          <button onClick={() => setAdding((v) => !v)} className="inline-flex items-center gap-2 rounded-lg bg-gradient-brand px-4 py-2 text-sm font-semibold">
            <Briefcase className="size-4" /> Add Application
          </button>
        }
      />

      {adding && (
        <div className="card-elev p-4 flex flex-col sm:flex-row gap-2">
          <input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Company" className="flex-1 h-10 px-3 rounded-lg border border-input bg-card text-sm" />
          <input value={role} onChange={(e) => setRole(e.target.value)} placeholder="Role" className="flex-1 h-10 px-3 rounded-lg border border-input bg-card text-sm" />
          <button onClick={addApplication} disabled={create.isPending} className="h-10 px-4 rounded-lg bg-gradient-brand text-sm font-semibold disabled:opacity-60">Add</button>
        </div>
      )}

      {isLoading ? (
        <LoadingState label="Loading your pipeline…" />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-3">
          {COLS.map((c) => {
            const items = (data?.[c.key] ?? []) as Application[];
            return (
              <div key={c.key} className="card-elev p-4 flex flex-col gap-3 min-h-[360px]">
                <div className="flex items-center justify-between">
                  <div className="text-sm font-semibold tracking-tight">{c.title}</div>
                  <Pill tone={c.tone}>{items.length}</Pill>
                </div>
                <div className="space-y-2">
                  {items.length === 0 && <div className="text-xs text-muted-foreground py-4 text-center">Empty</div>}
                  {items.map((it) => (
                    <div key={it.id} className="rounded-lg border border-border bg-surface/60 p-3 hover:border-primary/30 transition-colors">
                      <div className="text-sm font-semibold">{it.company}</div>
                      <div className="text-xs text-muted-foreground mt-0.5">{it.role}</div>
                      <div className="flex items-center justify-between mt-3">
                        {it.salary && <span className="font-mono text-[11px] text-foreground">{it.salary}</span>}
                        {it.fitScore != null && <Pill tone={it.fitScore > 80 ? "success" : "primary"}>{Math.round(it.fitScore)}% fit</Pill>}
                      </div>
                      {it.interviewStage && <div className="mt-2 text-[11px] text-warning">{it.interviewStage}</div>}
                      {it.offerDeadline && <div className="mt-2 text-[11px] text-success">Respond in {it.offerDeadline}</div>}
                      {it.rejectionReason && <div className="mt-2 text-[11px] text-muted-foreground">{it.rejectionReason}</div>}
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
