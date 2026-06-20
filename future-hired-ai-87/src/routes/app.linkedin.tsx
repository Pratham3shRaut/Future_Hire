import { createFileRoute } from "@tanstack/react-router";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Linkedin } from "lucide-react";
import { toast } from "sonner";
import { SectionHeader, Pill } from "@/components/dashboard/primitives";
import { ScoreRing } from "@/components/dashboard/score-ring";
import { EmptyState, LoadingState } from "@/components/dashboard/states";
import { useLinkedin } from "@/lib/api/hooks";
import { apiFetch, ApiError } from "@/lib/api/client";

export const Route = createFileRoute("/app/linkedin")({
  head: () => ({ meta: [{ title: "LinkedIn Intelligence · FutureHire AI" }] }),
  component: Page,
});

function ProfileForm({ onDone }: { onDone: () => void }) {
  const [url, setUrl] = useState("");
  const [headline, setHeadline] = useState("");
  const [summary, setSummary] = useState("");
  const [skills, setSkills] = useState("");
  const [connections, setConnections] = useState("");
  const [busy, setBusy] = useState(false);

  async function save() {
    if (!url.trim()) return toast.error("Add your LinkedIn URL.");
    setBusy(true);
    try {
      await apiFetch("/linkedin", {
        method: "PUT",
        body: JSON.stringify({
          profileUrl: url.trim(),
          headline: headline.trim() || null,
          summary: summary.trim() || null,
          skills: skills.split(",").map((s) => s.trim()).filter(Boolean),
          connections: Number(connections) || 0,
        }),
      });
      toast.success("LinkedIn analyzed.");
      onDone();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not save profile.");
    } finally {
      setBusy(false);
    }
  }

  const input = "w-full h-10 px-3 rounded-lg border border-input bg-card text-sm focus:outline-none focus:ring-2 focus:ring-ring/40";
  return (
    <div className="card-elev p-6 space-y-3 max-w-xl mx-auto">
      <input className={input} placeholder="LinkedIn profile URL" value={url} onChange={(e) => setUrl(e.target.value)} />
      <input className={input} placeholder="Headline" value={headline} onChange={(e) => setHeadline(e.target.value)} />
      <textarea className={`${input} h-20 py-2`} placeholder="Summary / about" value={summary} onChange={(e) => setSummary(e.target.value)} />
      <input className={input} placeholder="Skills (comma separated)" value={skills} onChange={(e) => setSkills(e.target.value)} />
      <input className={input} placeholder="Connections" type="number" value={connections} onChange={(e) => setConnections(e.target.value)} />
      <button onClick={save} disabled={busy} className="w-full h-10 rounded-lg bg-gradient-brand text-sm font-semibold disabled:opacity-60">
        {busy ? "Analyzing…" : "Analyze profile"}
      </button>
    </div>
  );
}

function Page() {
  const { data, isLoading, refetch } = useLinkedin();
  const qc = useQueryClient();
  const [editing, setEditing] = useState(false);

  const done = () => { setEditing(false); refetch(); qc.invalidateQueries({ queryKey: ["linkedin"] }); };

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="LinkedIn Intel"
        title="Make your LinkedIn profile stand out"
        description="We score how complete and compelling your profile is, then give you specific tips to strengthen it."
        action={
          data && (
            <button onClick={() => setEditing((v) => !v)} className="rounded-lg border border-border bg-card px-4 py-2 text-sm font-medium hover:bg-secondary">
              {editing ? "Cancel" : "Update profile"}
            </button>
          )
        }
      />

      {isLoading ? (
        <LoadingState label="Loading LinkedIn analysis…" />
      ) : editing || !data ? (
        !data && !editing ? (
          <EmptyState title="Add your LinkedIn profile" description="LinkedIn has no open API, so paste your details to get a strength score and optimization tips." action={<button onClick={() => setEditing(true)} className="rounded-xl bg-primary px-4 py-2 text-sm font-medium text-primary-foreground">Add profile</button>} />
        ) : (
          <ProfileForm onDone={done} />
        )
      ) : (
        <div className="grid lg:grid-cols-3 gap-5">
          <div className="card-elev p-7 flex flex-col items-center justify-center">
            <div className="flex items-center gap-2 text-sm font-semibold tracking-tight mb-1">
              <Linkedin className="size-3.5" /> Profile strength
            </div>
            <p className="text-xs text-muted-foreground mb-4 text-center">How complete and compelling your profile is, out of 100.</p>
            <ScoreRing value={Math.round(data.linkedinScore)} />
            <Pill tone={data.linkedinScore >= 75 ? "success" : "warning"} className="mt-5">
              {data.linkedinScore >= 75 ? "Strong" : "Needs work"}
            </Pill>
            <div className="mt-3 text-xs text-muted-foreground">Networking: {Math.round(data.networkingScore)}/100</div>
          </div>
          <div className="card-elev p-6 lg:col-span-2">
            <div className="text-sm font-semibold tracking-tight mb-4">Changes that will help the most</div>
            {data.optimizationSuggestions.length === 0 ? (
              <p className="text-sm text-muted-foreground">No fixes — your profile looks complete.</p>
            ) : (
              <ul className="space-y-2">
                {data.optimizationSuggestions.map((s) => (
                  <li key={s} className="flex items-center gap-3 rounded-lg border border-border bg-surface/60 p-3">
                    <span className="size-1.5 rounded-full bg-primary" />
                    <span className="text-sm flex-1">{s}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
