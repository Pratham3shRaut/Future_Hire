import { createFileRoute } from "@tanstack/react-router";
import { Trophy, Lock, Flame } from "lucide-react";
import { SectionHeader, Pill } from "@/components/dashboard/primitives";
import { LoadingState } from "@/components/dashboard/states";
import { useAchievements } from "@/lib/api/hooks";
import { useDashboard } from "@/lib/api/dashboard";

export const Route = createFileRoute("/app/achievements")({
  head: () => ({ meta: [{ title: "Achievements · FutureHire AI" }] }),
  component: Page,
});

function Page() {
  const { data, isLoading } = useAchievements();
  const dash = useDashboard();
  const user = dash.data?.user;
  const achievements = data ?? [];
  const unlocked = achievements.filter((a) => a.unlocked).length;

  return (
    <div className="space-y-8">
      <SectionHeader
        eyebrow="Achievements"
        title="Your progress and badges"
        description="Badges unlock on their own as you use FutureHire — uploading resumes, applying to jobs, practicing interviews, and keeping a daily streak."
      />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Stat label="Level" value={(user?.level ?? 1).toString()} />
        <Stat label="Total XP" value={(user?.xp ?? 0).toLocaleString()} />
        <Stat label="Current Streak" value={`${user?.streak ?? 0} 🔥`} />
        <Stat label="Badges" value={`${unlocked}/${achievements.length}`} />
      </div>

      {isLoading ? (
        <LoadingState label="Loading achievements…" />
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
          {achievements.map((a) => (
            <div key={a.code} className={`card-elev p-5 flex flex-col items-center justify-center text-center ${a.unlocked ? "border-primary/30 bg-primary/5" : "opacity-70"}`}>
              <div className={`size-12 rounded-full grid place-items-center mb-3 ${a.unlocked ? "bg-gradient-brand shadow-glow" : "bg-secondary border border-border"}`}>
                {a.unlocked ? <Trophy className="size-5" /> : <Lock className="size-5 text-muted-foreground" />}
              </div>
              <div className="text-sm font-medium">{a.name}</div>
              {a.description && <div className="text-[11px] text-muted-foreground mt-1">{a.description}</div>}
              {a.unlocked ? (
                <Pill tone="primary" className="mt-2">Unlocked</Pill>
              ) : (
                <div className="mt-3 w-full">
                  <div className="h-1 rounded-full bg-secondary overflow-hidden">
                    <div className="h-full bg-gradient-brand" style={{ width: `${a.progressPct}%` }} />
                  </div>
                  <div className="font-mono text-[10px] text-muted-foreground mt-1">{Math.round(a.progressPct)}%</div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="card-elev p-5">
      <div className="text-sm font-medium text-muted-foreground">{label}</div>
      <div className="text-3xl font-semibold tracking-tight mt-2 inline-flex items-center gap-2">
        {value}
        {label === "Current Streak" && <Flame className="size-5 text-warning" />}
      </div>
    </div>
  );
}
