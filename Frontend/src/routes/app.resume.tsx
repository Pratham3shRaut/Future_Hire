import { createFileRoute } from "@tanstack/react-router";
import { useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { FileText, Upload, AlertTriangle, CheckCircle2 } from "lucide-react";
import { toast } from "sonner";
import { SectionHeader } from "@/components/dashboard/primitives";
import { EmptyState, LoadingState } from "@/components/dashboard/states";
import { useResume } from "@/lib/api/hooks";
import { useDashboard } from "@/lib/api/dashboard";
import { apiFetch } from "@/lib/api/client";

export const Route = createFileRoute("/app/resume")({
  head: () => ({ meta: [{ title: "Resume Lab · FutureHire AI" }] }),
  component: Page,
});

function Page() {
  const { data, isLoading } = useResume();
  const { data: dashboard } = useDashboard();
  const qc = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    try {
      const form = new FormData();
      form.append("file", file);
      await apiFetch("/resume/upload", { method: "POST", body: form });
      const analyzeForm = new FormData();
      analyzeForm.append("target_role", dashboard?.user.targetRole ?? "Software Engineer");
      await apiFetch("/resume/analyze", { method: "POST", body: analyzeForm });
      await qc.invalidateQueries({ queryKey: ["resume"] });
      await qc.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Resume analyzed.");
    } catch {
      toast.error("Upload failed. Use a PDF, DOCX, or TXT under 5 MB.");
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  const uploadBtn = (
    <>
      <input ref={fileRef} type="file" accept=".pdf,.docx,.txt" hidden onChange={handleUpload} />
      <button
        onClick={() => fileRef.current?.click()}
        disabled={busy}
        className="inline-flex items-center gap-2 rounded-lg bg-gradient-brand px-4 py-2 text-sm font-semibold disabled:opacity-60"
      >
        <Upload className="size-4" /> {busy ? "Analyzing…" : "Upload resume"}
      </button>
    </>
  );

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="Resume Lab"
        title="See how strong your resume is"
        description="We check your resume the way hiring software and recruiters do, then show you exactly what to fix."
        action={uploadBtn}
      />

      {isLoading ? (
        <LoadingState label="Loading resume analysis…" />
      ) : !data ? (
        <EmptyState title="No resume analyzed yet" description="Upload a PDF, DOCX, or TXT to get ATS scoring, keyword analysis, and AI recommendations." action={uploadBtn} />
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { label: "Recruiter-software score", value: data.ats, hint: "How well automated screeners read your resume" },
              { label: "Keyword match", value: data.keywords, hint: "Skills that match the role you want" },
              { label: "Impact statements", value: data.impact, hint: "Bullets that show results, not just duties" },
              { label: "Formatting", value: data.formatting, hint: "Clean, easy-to-scan layout" },
            ].map((m) => (
              <div key={m.label} className="card-elev p-5">
                <div className="text-sm font-medium">{m.label}</div>
                <div className="text-[11px] text-muted-foreground mt-0.5 leading-snug">{m.hint}</div>
                <div className="flex items-baseline gap-1 mt-2">
                  <span className="text-3xl font-semibold tabular-nums">{m.value != null ? Math.round(m.value) : "—"}</span>
                  <span className="text-muted-foreground">/100</span>
                </div>
                <div className="mt-3 h-1.5 rounded-full bg-secondary overflow-hidden">
                  <div className={`h-full rounded-full ${(m.value ?? 0) >= 80 ? "bg-success" : (m.value ?? 0) >= 65 ? "bg-warning" : "bg-destructive"}`} style={{ width: `${m.value ?? 0}%` }} />
                </div>
              </div>
            ))}
          </div>

          <div className="grid lg:grid-cols-2 gap-5">
            <div className="card-elev p-6">
              <div className="flex items-center gap-2 mb-4">
                <AlertTriangle className="size-4 text-warning" />
                <div className="text-sm font-semibold tracking-tight">What's missing or weak</div>
              </div>
              {data.missing.length === 0 ? (
                <p className="text-sm text-muted-foreground">No gaps flagged{data.matched.length ? " — strong keyword coverage." : "."}</p>
              ) : (
                <ul className="space-y-2">
                  {data.missing.map((m) => (
                    <li key={m} className="flex items-center gap-3 rounded-lg border border-border bg-surface/60 p-3">
                      <span className="size-1.5 rounded-full bg-warning" />
                      <span className="text-sm">{m}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="card-elev p-6">
              <div className="flex items-center gap-2 mb-4">
                <CheckCircle2 className="size-4 text-success" />
                <div className="text-sm font-semibold tracking-tight">How to improve it</div>
              </div>
              {data.recommendations.length === 0 ? (
                <p className="text-sm text-muted-foreground">No recommendations — looking good.</p>
              ) : (
                <ul className="space-y-2">
                  {data.recommendations.map((r) => (
                    <li key={r} className="flex items-start gap-3 rounded-lg border border-border bg-surface/60 p-3">
                      <span className="mt-1.5 size-1.5 rounded-full bg-primary shrink-0" />
                      <span className="text-sm">{r}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {data.matched.length > 0 && (
            <div className="card-elev p-6">
              <div className="text-sm font-semibold tracking-tight mb-3 flex items-center gap-2">
                <FileText className="size-3.5" /> Skills we found on your resume
              </div>
              <div className="flex flex-wrap gap-2">
                {data.matched.map((s) => (
                  <span key={s} className="rounded-full border border-border bg-surface/60 px-3 py-1 text-xs">{s}</span>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
