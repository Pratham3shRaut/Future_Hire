import { createFileRoute, Link, Outlet, useNavigate, useRouterState } from "@tanstack/react-router";
import {
  LayoutDashboard, Compass, GitBranch, Briefcase, MessageSquareCode,
  FileText, Sparkles, Trophy, LineChart, Settings, Search, Bell, Github, Linkedin,
  HelpCircle,
} from "lucide-react";
import { useEffect } from "react";
import { useDashboard } from "@/lib/api/dashboard";
import { logout } from "@/lib/api/auth";
import { maybeAutoStartTour, startAppTour } from "@/lib/tour";

export const Route = createFileRoute("/app")({
  component: AppLayout,
});

type NavItem = { to: string; label: string; icon: typeof LayoutDashboard; exact?: boolean; tour: string };

const navItems: NavItem[] = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, exact: true, tour: "dashboard" },
  { to: "/app/roadmap", label: "Career GPS", icon: Compass, tour: "roadmap" },
  { to: "/app/interviews", label: "Mock Interviews", icon: MessageSquareCode, tour: "interviews" },
  { to: "/app/opportunities", label: "Opportunities", icon: Search, tour: "opportunities" },
  { to: "/app/jobs", label: "Applications", icon: Briefcase, tour: "jobs" },
  { to: "/app/projects", label: "Projects", icon: Sparkles, tour: "projects" },
  { to: "/app/resume", label: "Resume Lab", icon: FileText, tour: "resume" },
  { to: "/app/github", label: "GitHub Intel", icon: Github, tour: "github" },
  { to: "/app/linkedin", label: "LinkedIn Intel", icon: Linkedin, tour: "linkedin" },
  { to: "/app/market", label: "Market Intel", icon: LineChart, tour: "market" },
  { to: "/app/achievements", label: "Achievements", icon: Trophy, tour: "achievements" },
];

function AppLayout() {
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const navigate = useNavigate();
  const { data } = useDashboard();
  const user = data?.user;

  // First-time users get an interactive walkthrough once their dashboard loads
  // (so the sidebar/header elements the tour points at actually exist).
  useEffect(() => {
    if (user) maybeAutoStartTour();
  }, [user]);

  async function handleExit() {
    await logout();
    navigate({ to: "/" });
  }

  return (
    <div className="min-h-screen bg-background text-foreground flex">
      <aside className="w-64 shrink-0 border-r border-border bg-sidebar h-screen sticky top-0 flex flex-col">
        <div className="p-5 border-b border-border">
          <Link to="/" className="flex items-center gap-2">
            <div className="size-8 rounded-lg bg-gradient-brand grid place-items-center shadow-glow">
              <span className="font-bold text-sm">F</span>
            </div>
            <div className="leading-tight">
              <div className="font-semibold text-sm">FutureHire</div>
              <div className="font-mono text-[9px] uppercase tracking-[0.22em] text-muted-foreground">Career OS</div>
            </div>
          </Link>
        </div>

        <nav className="p-3 space-y-0.5 flex-1 overflow-y-auto">
          {navItems.map((item) => {
            const active = item.exact ? pathname === item.to : pathname.startsWith(item.to);
            return (
              <Link
                key={item.to}
                to={item.to as "/app"}
                data-tour={item.tour}
                className={`group flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  active
                    ? "bg-primary/15 text-primary border border-primary/20"
                    : "text-muted-foreground hover:bg-sidebar-accent hover:text-foreground border border-transparent"
                }`}
              >
                <item.icon className="size-4" />
                <span className="font-medium">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-3 border-t border-border">
          <div data-tour="profile" className="rounded-xl border border-border bg-card p-4">
            <div className="flex items-center gap-3 mb-3">
              <div className="size-9 rounded-full bg-gradient-brand grid place-items-center text-xs font-semibold">
                {user?.initials ?? "—"}
              </div>
              <div className="leading-tight flex-1 min-w-0">
                <div className="text-sm font-medium truncate">{user?.name ?? "Your account"}</div>
                <div className="text-[10px] font-mono uppercase tracking-wider text-muted-foreground">Lvl {user?.level ?? 1} · {user?.streak ?? 0}🔥</div>
              </div>
              <Settings className="size-4 text-muted-foreground" />
            </div>
            <div className="h-1 rounded-full bg-secondary overflow-hidden">
              <div className="h-full bg-gradient-brand" style={{ width: `${user ? (user.xp / user.xpToNext) * 100 : 0}%` }} />
            </div>
            <div className="mt-1.5 font-mono text-[10px] text-muted-foreground">
              {(user?.xp ?? 0).toLocaleString()} / {(user?.xpToNext ?? 1000).toLocaleString()} XP
            </div>
          </div>
        </div>
      </aside>

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-16 border-b border-border bg-background/80 backdrop-blur-xl sticky top-0 z-30 flex items-center justify-between px-6">
          <div className="flex items-center gap-3 flex-1 max-w-md">
            <div data-tour="search" className="relative flex-1">
              <Search className="size-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                placeholder="Search anything…"
                className="w-full h-9 pl-9 pr-16 rounded-lg border border-input bg-card text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring/40"
              />
              <kbd className="absolute right-2 top-1/2 -translate-y-1/2 font-mono text-[10px] text-muted-foreground bg-secondary border border-border px-1.5 py-0.5 rounded">
                ⌘ K
              </kbd>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => startAppTour()}
              className="inline-flex items-center gap-1.5 h-9 px-3 rounded-lg border border-border bg-card text-sm hover:bg-secondary transition-colors"
            >
              <HelpCircle className="size-4" /> Tour
            </button>
            <button className="size-9 rounded-lg border border-border bg-card grid place-items-center hover:bg-secondary transition-colors relative">
              <Bell className="size-4" />
              <span className="absolute top-1.5 right-1.5 size-1.5 rounded-full bg-primary" />
            </button>
            <button
              type="button"
              onClick={handleExit}
              className="text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              Sign out
            </button>
          </div>
        </header>

        <main className="flex-1 p-6 lg:p-8 max-w-[1400px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
