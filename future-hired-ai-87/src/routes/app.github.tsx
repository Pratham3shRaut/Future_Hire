import { createFileRoute } from "@tanstack/react-router";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Github, GitCommit, Flame } from "lucide-react";
import { toast } from "sonner";
import { SectionHeader } from "@/components/dashboard/primitives";
import { ScoreRing } from "@/components/dashboard/score-ring";
import { EmptyState, LoadingState } from "@/components/dashboard/states";
import { useGithub } from "@/lib/api/hooks";
import { apiFetch, ApiError } from "@/lib/api/client";

export const Route = createFileRoute("/app/github")({
  head: () => ({ meta: [{ title: "GitHub Intelligence · FutureHire AI" }] }),
  component: Page,
});

function Connect({ onDone }: { onDone: () => void }) {
  const [username, setUsername] = useState("");
  const [busy, setBusy] = useState(false);

  async function connect() {
    if (!username.trim()) return;
    setBusy(true);
    try {
      await apiFetch("/github/connect", { method: "POST", body: JSON.stringify({ username: username.trim() }) });
      toast.success("GitHub analyzed.");
      onDone();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not analyze that profile.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col sm:flex-row gap-2 max-w-md mx-auto">
      <input
        value={username}
        onChange={(e) => setUsername(e.target.value)}
        placeholder="Your GitHub username"
        className="flex-1 h-10 px-3 rounded-lg border border-input bg-card text-sm focus:outline-none focus:ring-2 focus:ring-ring/40"
      />
      <button onClick={connect} disabled={busy} className="h-10 px-4 rounded-lg bg-gradient-brand text-sm font-semibold disabled:opacity-60">
        {busy ? "Analyzing…" : "Analyze"}
      </button>
    </div>
  );
}

function Page() {
  const { data, isLoading, refetch } = useGithub();

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="GitHub Intel"
        title="What recruiters see on your GitHub"
        description="We look at your real repositories, languages, and activity, then point out what to improve before a recruiter notices."
      />

      {isLoading ? (
        <LoadingState label="Loading GitHub analysis…" />
      ) : !data ? (
        <EmptyState title="Connect your GitHub" description="Enter your GitHub username to pull real repo, language, and star data." action={<Connect onDone={() => refetch()} />} />
      ) : (
        <div className="grid lg:grid-cols-3 gap-5">
          <div className="card-elev p-7 flex flex-col items-center justify-center">
            <div className="flex items-center gap-2 text-sm font-semibold tracking-tight mb-1">
              <Github className="size-3.5" /> Profile health
            </div>
            <p className="text-xs text-muted-foreground mb-4 text-center">Overall strength of your GitHub, out of 100.</p>
            <ScoreRing value={Math.round(data.score)} />
            <div className="mt-5 text-xs text-muted-foreground">Developer maturity: {Math.round(data.developerMaturityScore)}/100</div>
          </div>

          <div className="card-elev p-6 space-y-5">
            <div>
              <div className="text-sm font-semibold tracking-tight mb-2">Your activity</div>
              <div className="flex items-baseline gap-6">
                <div>
                  <div className="text-3xl font-semibold tracking-tight">{data.commits}</div>
                  <div className="text-xs text-muted-foreground mt-1">commits</div>
                </div>
                <div>
                  <div className="text-3xl font-semibold tracking-tight inline-flex items-center gap-1">{data.streak}<Flame className="size-5 text-warning" /></div>
                  <div className="text-xs text-muted-foreground mt-1">day streak</div>
                </div>
              </div>
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight mb-2">Languages you use most</div>
              {data.topLanguages.length === 0 ? (
                <p className="text-xs text-muted-foreground">No language data detected.</p>
              ) : (
                <>
                  <div className="flex h-2 rounded-full overflow-hidden border border-border">
                    {data.topLanguages.map((l, i) => (
                      <div key={l.name} style={{ width: `${l.pct}%`, backgroundColor: `oklch(${0.65 + i * 0.05} 0.18 ${275 - i * 35})` }} />
                    ))}
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                    {data.topLanguages.map((l) => (
                      <div key={l.name} className="flex justify-between text-muted-foreground"><span>{l.name}</span><span className="font-mono">{l.pct}%</span></div>
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>

          <div className="card-elev p-6">
            <div className="text-sm font-semibold tracking-tight mb-3 flex items-center gap-1.5">
              <GitCommit className="size-3.5" /> What's good & what to do next
            </div>
            <ul className="space-y-2.5">
              {[...data.highlights, ...data.recommendations].map((h) => (
                <li key={h} className="text-sm flex items-start gap-2"><span className="size-1.5 rounded-full bg-primary mt-2" /> {h}</li>
              ))}
              {data.highlights.length === 0 && data.recommendations.length === 0 && (
                <li className="text-sm text-muted-foreground">No highlights yet.</li>
              )}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
