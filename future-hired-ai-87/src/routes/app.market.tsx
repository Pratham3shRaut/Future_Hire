import { createFileRoute } from "@tanstack/react-router";
import { SectionHeader, Pill } from "@/components/dashboard/primitives";
import { EmptyState, LoadingState } from "@/components/dashboard/states";
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip, CartesianGrid } from "recharts";
import { useMarket } from "@/lib/api/hooks";
import { useDashboard } from "@/lib/api/dashboard";

export const Route = createFileRoute("/app/market")({
  head: () => ({ meta: [{ title: "Market Intelligence · FutureHire AI" }] }),
  component: Page,
});

function Page() {
  const { data, isLoading } = useMarket();
  const dash = useDashboard();
  const radar = dash.data?.skillRadar ?? [];

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="Market Intel"
        title="What's in demand and what it pays"
        description="A look at salaries and the fastest-growing skills for your target role, so you know where to focus."
      />

      {isLoading ? (
        <LoadingState label="Loading market intelligence…" />
      ) : !data || (data.trendingSkills.length === 0 && data.salaryTrend.length === 0) ? (
        <EmptyState
          title="Market data needs an AI key"
          description="Add GEMINI_API_KEY to the backend to generate live trending skills and salary trends for your target role."
        />
      ) : (
        <div className="grid lg:grid-cols-3 gap-5">
          <div className="card-elev p-6 lg:col-span-2">
            <div className="flex items-center justify-between mb-2">
              <div>
                <div className="text-xs font-medium text-muted-foreground">Salary over time</div>
                <h3 className="text-lg font-semibold tracking-tight mt-1">{data.role} · {data.region} (LPA = lakhs per year)</h3>
              </div>
              <div className="flex items-center gap-3 text-xs">
                <Legend color="oklch(0.78 0.16 195)" label="Entry" />
                <Legend color="oklch(0.66 0.20 275)" label="Mid" />
                <Legend color="oklch(0.72 0.17 155)" label="Senior" />
              </div>
            </div>
            {data.salaryTrend.length === 0 ? (
              <p className="text-sm text-muted-foreground py-10 text-center">No salary trend available.</p>
            ) : (
              <div className="h-[280px] mt-4">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.salaryTrend}>
                    <CartesianGrid stroke="oklch(1 0 0 / 0.06)" />
                    <XAxis dataKey="month" stroke="oklch(0.68 0.02 270)" tick={{ fontSize: 11 }} />
                    <YAxis stroke="oklch(0.68 0.02 270)" tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={{ background: "oklch(0.17 0.014 270)", border: "1px solid oklch(1 0 0 / 0.1)", borderRadius: 12 }} />
                    <Line type="monotone" dataKey="entry" stroke="oklch(0.78 0.16 195)" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="mid" stroke="oklch(0.66 0.20 275)" strokeWidth={2.5} dot={false} />
                    <Line type="monotone" dataKey="senior" stroke="oklch(0.72 0.17 155)" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="card-elev p-6">
            <div className="text-sm font-semibold tracking-tight mb-1">Skills rising in demand</div>
            <p className="text-xs text-muted-foreground mb-4">Worth learning for your target role.</p>
            <ul className="space-y-3">
              {data.trendingSkills.map((s) => (
                <li key={s.name}>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-medium">{s.name}</span>
                    <Pill tone="success">{s.growth}</Pill>
                  </div>
                  <div className="h-1.5 rounded-full bg-secondary overflow-hidden">
                    <div className="h-full rounded-full bg-gradient-brand" style={{ width: `${s.demand}%` }} />
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Placement heatmap — real you-vs-peers from your skill gap analysis */}
      {radar.some((r) => r.peers != null) && (
        <div className="card-elev p-6">
          <div className="text-sm font-semibold tracking-tight mb-1">Your skills vs. peers</div>
          <p className="text-xs text-muted-foreground mb-4">The bar is you; the green line is a typical peer. Bar past the line means you're ahead.</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {radar.filter((r) => r.peers != null).map((b) => (
              <div key={b.skill} className="rounded-xl border border-border bg-surface/60 p-4">
                <div className="text-sm font-medium">{b.skill}</div>
                <div className="mt-3 relative h-2 rounded-full bg-secondary overflow-hidden">
                  <div className="absolute inset-y-0 left-0 bg-primary rounded-full" style={{ width: `${b.you}%` }} />
                  <div className="absolute inset-y-0 w-px bg-success" style={{ left: `${b.peers}%` }} />
                </div>
                <div className="flex justify-between mt-2 text-[11px] text-muted-foreground">
                  <span>You {b.you}</span>
                  <span className="text-success">Peers {b.peers}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="size-2 rounded-full" style={{ background: color }} />
      <span className="text-muted-foreground">{label}</span>
    </span>
  );
}
