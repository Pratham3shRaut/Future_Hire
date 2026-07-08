import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Search, ExternalLink, Plus, MapPin } from "lucide-react";
import { toast } from "sonner";
import { SectionHeader, Pill } from "@/components/dashboard/primitives";
import { EmptyState, LoadingState } from "@/components/dashboard/states";
import { useOpportunities, useCreateApplication, type Opportunity } from "@/lib/api/hooks";

export const Route = createFileRoute("/app/opportunities")({
  head: () => ({ meta: [{ title: "Hidden Opportunities · FutureHire AI" }] }),
  component: Page,
});

function Page() {
  const [term, setTerm] = useState("");
  const [search, setSearch] = useState("");
  const [sourceFilter, setSourceFilter] = useState<string>("All");
  const { data, isLoading, isFetching } = useOpportunities(search);
  const create = useCreateApplication();
  const [saved, setSaved] = useState<Set<string>>(new Set());

  const sources = ["All", ...Array.from(new Set((data ?? []).map((o) => o.source)))];
  const jobs = (data ?? []).filter((o) => sourceFilter === "All" || o.source === sourceFilter);

  async function addToTracker(o: Opportunity) {
    try {
      await create.mutateAsync({
        company: o.company,
        role: o.title,
        stage: "wishlist",
        salary: o.salary ?? undefined,
        fitScore: o.fitScore ?? undefined,
      });
      setSaved((s) => new Set(s).add(o.id));
      toast.success(`Added ${o.company} to your tracker.`);
    } catch {
      toast.error("Could not add to tracker.");
    }
  }

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="Opportunities"
        title="Live job openings matched to you"
        description="Real, currently-open roles aggregated from multiple job boards and ranked by how well they fit your target role and skills. The fit % shows how closely each one matches you."
      />

      <form
        onSubmit={(e) => { e.preventDefault(); setSearch(term.trim()); }}
        className="flex gap-2 max-w-xl"
      >
        <div className="relative flex-1">
          <Search className="size-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={term}
            onChange={(e) => setTerm(e.target.value)}
            placeholder="Search roles (defaults to your target role)…"
            className="w-full h-10 pl-9 pr-3 rounded-lg border border-input bg-card text-sm focus:outline-none focus:ring-2 focus:ring-ring/40"
          />
        </div>
        <button type="submit" className="h-10 px-4 rounded-lg bg-gradient-brand text-sm font-semibold">Search</button>
      </form>

      {data && data.length > 0 && sources.length > 2 && (
        <div className="flex flex-wrap gap-2">
          {sources.map((s) => (
            <button
              key={s}
              onClick={() => setSourceFilter(s)}
              className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                sourceFilter === s
                  ? "border-primary bg-primary/10 text-primary"
                  : "border-border bg-card text-muted-foreground hover:bg-secondary"
              }`}
            >
              {s}
              {s !== "All" && (
                <span className="ml-1.5 opacity-60">{data.filter((o) => o.source === s).length}</span>
              )}
            </button>
          ))}
        </div>
      )}

      {isLoading || isFetching ? (
        <LoadingState label="Finding live openings…" />
      ) : !jobs || jobs.length === 0 ? (
        <EmptyState title="No openings found" description="Try a different search term — these are live roles aggregated from Remotive, Arbeitnow, RemoteOK, and Adzuna." />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {jobs.map((o) => (
            <div key={o.id} className="card-elev p-5 flex flex-col">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="font-semibold leading-tight">{o.title}</div>
                  <div className="text-sm text-muted-foreground mt-0.5">{o.company}</div>
                </div>
                {o.fitScore != null && (
                  <Pill tone={o.fitScore >= 75 ? "success" : "primary"}>{o.fitScore}% fit</Pill>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-3 mt-3 text-xs text-muted-foreground">
                {o.location && <span className="inline-flex items-center gap-1"><MapPin className="size-3" /> {o.location}</span>}
                {o.jobType && <span className="capitalize">{o.jobType.replace(/_/g, " ")}</span>}
                {o.salary && <span className="text-foreground font-mono">{o.salary}</span>}
              </div>

              {o.tags.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {o.tags.slice(0, 5).map((t) => (
                    <span key={t} className="font-mono text-[10px] rounded-md border border-border bg-secondary px-2 py-0.5">{t}</span>
                  ))}
                </div>
              )}

              <div className="mt-4 pt-4 border-t border-border flex items-center justify-between">
                <a href={o.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 text-xs text-primary hover:underline">
                  View on {o.source} <ExternalLink className="size-3" />
                </a>
                <button
                  onClick={() => addToTracker(o)}
                  disabled={saved.has(o.id)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3 py-1.5 text-xs font-medium hover:bg-secondary transition-colors disabled:opacity-60"
                >
                  <Plus className="size-3" /> {saved.has(o.id) ? "Added" : "Add to tracker"}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
