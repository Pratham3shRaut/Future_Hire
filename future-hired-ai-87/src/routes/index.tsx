import { createFileRoute, Link } from "@tanstack/react-router";
import { motion } from "framer-motion";
import {
  ArrowRight, Sparkles, Brain, Target, Compass, Trophy, Zap,
  CheckCircle2, PlayCircle, GitBranch, MessageSquareCode, LineChart,
  Rocket, Shield, Star,
} from "lucide-react";
import { ScoreRing } from "@/components/dashboard/score-ring";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "FutureHire AI — Your Career Operating System" },
      { name: "description", content: "Upload your resume. Get an AI-powered roadmap, mock interviews, recruiter simulation, and a job-readiness score — built for engineering students." },
      { property: "og:title", content: "FutureHire AI — Your Career Operating System" },
      { property: "og:description", content: "The intelligent layer between graduation and your first engineering offer." },
    ],
  }),
  component: Landing,
});

function Landing() {
  return (
    <div className="min-h-screen bg-background text-foreground selection:bg-primary/30">
      <Nav />
      <Hero />
      <SocialProof />
      <Problem />
      <Solution />
      <DashboardPreview />
      <FeatureShowcase />
      <Testimonials />
      <Pricing />
      <CTA />
      <Footer />
    </div>
  );
}

function Nav() {
  return (
    <nav className="sticky top-0 z-50 border-b border-border bg-background/70 backdrop-blur-xl">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2">
          <div className="size-8 rounded-lg bg-gradient-brand grid place-items-center shadow-glow">
            <span className="font-bold text-sm">F</span>
          </div>
          <span className="font-semibold tracking-tight">FutureHire AI</span>
        </Link>
        <div className="hidden md:flex items-center gap-8 text-sm text-muted-foreground">
          <a href="#features" className="hover:text-foreground transition-colors">Platform</a>
          <a href="#dashboard" className="hover:text-foreground transition-colors">Product</a>
          <a href="#pricing" className="hover:text-foreground transition-colors">Pricing</a>
          <a href="#testimonials" className="hover:text-foreground transition-colors">Customers</a>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/login" className="text-sm text-muted-foreground hover:text-foreground transition-colors">
            Login
          </Link>
          <Link
            to="/register"
            className="rounded-full bg-foreground text-background px-4 py-2 text-sm font-semibold hover:opacity-90 transition-opacity"
          >
            Get Started
          </Link>
        </div>
      </div>
    </nav>
  );
}

function Hero() {
  return (
    <section className="relative pt-24 pb-16 overflow-hidden">
      <div className="absolute inset-0 grid-bg opacity-40 [mask-image:radial-gradient(ellipse_at_top,black,transparent_70%)]" />
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[900px] h-[600px] bg-gradient-glow -z-10" />

      <div className="max-w-7xl mx-auto px-6 text-center relative">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="inline-flex items-center gap-2 rounded-full border border-primary/25 bg-primary/10 px-3 py-1 text-[11px] font-mono uppercase tracking-[0.18em] text-primary mb-8"
        >
          <span className="size-1.5 rounded-full bg-primary animate-pulse" />
          Now in private beta · 12,400 engineering students
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.05 }}
          className="text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-semibold tracking-tighter text-balance text-gradient leading-[0.95]"
        >
          Your AI Career<br />Operating System
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.15 }}
          className="mt-6 text-lg md:text-xl text-muted-foreground max-w-2xl mx-auto leading-relaxed text-balance"
        >
          Upload your resume and get a complete roadmap to your next job. Career GPS,
          mock interviews, recruiter simulation — engineered for engineering students.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.25 }}
          className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-3"
        >
          <Link
            to="/register"
            className="group inline-flex items-center gap-2 rounded-xl bg-gradient-brand h-12 px-6 font-semibold shadow-glow transition-transform hover:-translate-y-px"
          >
            Get Started Free
            <ArrowRight className="size-4 group-hover:translate-x-0.5 transition-transform" />
          </Link>
          <Link
            to="/register"
            className="inline-flex items-center gap-2 rounded-xl border border-border bg-card h-12 px-6 font-semibold hover:bg-secondary transition-colors"
          >
            <PlayCircle className="size-4" />
            Take the guided tour
          </Link>
        </motion.div>

        <div className="mt-6 flex items-center justify-center gap-6 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="size-3.5 text-success" /> No credit card</span>
          <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="size-3.5 text-success" /> Free forever tier</span>
          <span className="hidden sm:inline-flex items-center gap-1.5"><CheckCircle2 className="size-3.5 text-success" /> Resume in &lt; 30s</span>
        </div>
      </div>

      {/* Hero dashboard visualization */}
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.9, delay: 0.35, ease: [0.16, 1, 0.3, 1] }}
        className="mt-20 max-w-6xl mx-auto px-6"
      >
        <HeroDashboard />
      </motion.div>
    </section>
  );
}

function HeroDashboard() {
  const features = [
    { icon: Compass, label: "AI Career GPS" },
    { icon: Target, label: "Job Readiness Score" },
    { icon: Brain, label: "Recruiter Simulation" },
    { icon: GitBranch, label: "Personalized Roadmaps" },
    { icon: MessageSquareCode, label: "AI Mock Interviews" },
  ];

  return (
    <div className="rounded-3xl border border-border bg-card/60 backdrop-blur-xl p-3 shadow-2xl">
      <div className="rounded-2xl bg-background/80 border border-border overflow-hidden">
        {/* Top bar */}
        <div className="flex items-center justify-between border-b border-border px-5 py-3">
          <div className="flex items-center gap-2">
            <div className="size-2.5 rounded-full bg-destructive/70" />
            <div className="size-2.5 rounded-full bg-warning/70" />
            <div className="size-2.5 rounded-full bg-success/70" />
            <span className="ml-4 font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground">
              futurehire.ai / dashboard
            </span>
          </div>
          <span className="font-mono text-[10px] text-success">● LIVE</span>
        </div>

        <div className="grid lg:grid-cols-[280px_1fr] gap-0">
          {/* Mini sidebar */}
          <aside className="border-r border-border p-4 space-y-1 bg-sidebar">
            {["Overview", "Career GPS", "Roadmap", "Interviews", "Jobs", "Resume"].map((l, i) => (
              <div
                key={l}
                className={`px-3 py-2 rounded-lg text-sm flex items-center gap-2 ${
                  i === 0 ? "bg-primary/15 text-primary" : "text-muted-foreground"
                }`}
              >
                <div className="size-1.5 rounded-full bg-current opacity-60" />
                {l}
              </div>
            ))}
          </aside>

          {/* Body */}
          <div className="p-6">
            <div className="grid md:grid-cols-2 gap-6 items-center">
              <div className="flex justify-center">
                <ScoreRing value={72} size={200} />
              </div>
              <div className="space-y-3">
                {features.map((f, i) => (
                  <motion.div
                    key={f.label}
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.7 + i * 0.08, duration: 0.5 }}
                    className="flex items-center gap-3 rounded-xl border border-border bg-background/60 px-4 py-3"
                  >
                    <div className="size-8 rounded-lg bg-primary/10 text-primary grid place-items-center">
                      <f.icon className="size-4" />
                    </div>
                    <span className="text-sm font-medium">{f.label}</span>
                    <CheckCircle2 className="size-4 text-success ml-auto" />
                  </motion.div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function SocialProof() {
  const stats = [
    { value: "850+", label: "Students Hired" },
    { value: "14,200+", label: "Resumes Analyzed" },
    { value: "42k", label: "Interviews Conducted" },
    { value: "$24M", label: "Salary Negotiated" },
  ];
  return (
    <section className="border-y border-border bg-surface/40 py-12">
      <div className="max-w-7xl mx-auto px-6 grid grid-cols-2 md:grid-cols-4 gap-8">
        {stats.map((s) => (
          <div key={s.label}>
            <div className="text-3xl font-semibold tracking-tight">{s.value}</div>
            <div className="mt-1 font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground">{s.label}</div>
          </div>
        ))}
      </div>
    </section>
  );
}

function Problem() {
  const items = [
    { title: "What should I actually learn?", body: "Tutorials are infinite. Roadmaps are vague. You guess and lose months." },
    { title: "What projects will impress recruiters?", body: "Another todo app won't get you hired. But what will — and at what depth?" },
    { title: "Why am I getting rejected?", body: "Silence from recruiters is the loudest signal. You need the why, not the maybe." },
    { title: "How close am I to an offer?", body: "Without a number, you can't optimize. You're flying blind for 4 years." },
  ];
  return (
    <section className="py-24 px-6">
      <div className="max-w-6xl mx-auto">
        <div className="text-center mb-14">
          <div className="font-mono text-[11px] uppercase tracking-[0.22em] text-destructive/80 mb-3">The Problem</div>
          <h2 className="text-3xl md:text-5xl font-semibold tracking-tight text-balance">
            Engineering students are flying blind.
          </h2>
        </div>
        <div className="grid md:grid-cols-2 gap-4">
          {items.map((it) => (
            <div key={it.title} className="card-elev p-6">
              <div className="text-lg font-semibold mb-2">{it.title}</div>
              <p className="text-muted-foreground text-sm leading-relaxed">{it.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function Solution() {
  const items = [
    { icon: Brain, title: "Resume Analysis", body: "ATS scoring, keyword gaps, and rewrites — in seconds, not hours." },
    { icon: Compass, title: "Career Roadmaps", body: "Week-by-week plans calibrated to your level and target role." },
    { icon: Rocket, title: "Project Recommendations", body: "AI-generated projects with full architecture, not toy demos." },
    { icon: MessageSquareCode, title: "Mock Interviews", body: "Voice-first technical, behavioral, and system design rounds." },
    { icon: Target, title: "Application Tracking", body: "Kanban for your pipeline with hidden-job discovery built in." },
  ];
  return (
    <section className="py-24 px-6 bg-surface/30 border-y border-border" id="features">
      <div className="max-w-6xl mx-auto">
        <div className="text-center mb-14">
          <div className="font-mono text-[11px] uppercase tracking-[0.22em] text-primary mb-3">The Solution</div>
          <h2 className="text-3xl md:text-5xl font-semibold tracking-tight text-balance">
            One platform. From resume to offer letter.
          </h2>
        </div>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((it, i) => (
            <motion.div
              key={it.title}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: i * 0.06 }}
              className="card-elev p-6 group hover:border-primary/30 transition-colors"
            >
              <div className="size-10 rounded-xl bg-primary/10 text-primary grid place-items-center mb-4 border border-primary/20">
                <it.icon className="size-5" />
              </div>
              <div className="text-lg font-semibold mb-1.5">{it.title}</div>
              <p className="text-muted-foreground text-sm">{it.body}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function DashboardPreview() {
  return (
    <section className="py-32 px-6 relative" id="dashboard">
      <div className="max-w-6xl mx-auto text-center">
        <div className="font-mono text-[11px] uppercase tracking-[0.22em] text-primary mb-3">The Dashboard</div>
        <h2 className="text-3xl md:text-5xl font-semibold tracking-tight text-balance mb-4">
          Your career, instrumented.
        </h2>
        <p className="text-muted-foreground max-w-2xl mx-auto mb-12">
          Stop guessing. Every signal — your code, your applications, your interviews — flows into one
          executive view.
        </p>

        <div className="rounded-3xl border border-border bg-card/60 p-2 shadow-2xl backdrop-blur-xl">
          <div className="rounded-2xl bg-background border border-border p-6 text-left">
            <div className="grid md:grid-cols-3 gap-4 mb-4">
              <MetricCard label="Readiness" value="72" trend="+8" />
              <MetricCard label="Top Percentile" value="14%" trend="↑ 3%" />
              <MetricCard label="Days to Target" value="47" trend="-12" />
            </div>
            <div className="rounded-xl border border-border bg-surface/60 p-8">
              <div className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground mb-4">
                Career Trajectory · Last 6 Months
              </div>
              <TrajectorySpark />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function MetricCard({ label, value, trend }: { label: string; value: string; trend: string }) {
  return (
    <div className="rounded-xl border border-border bg-surface/60 p-5">
      <div className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground">{label}</div>
      <div className="mt-2 flex items-baseline gap-2">
        <span className="text-3xl font-semibold tracking-tight">{value}</span>
        <span className="text-xs font-mono text-success">{trend}</span>
      </div>
    </div>
  );
}

function TrajectorySpark() {
  const points = [22, 28, 35, 42, 48, 56, 63, 72];
  const max = 100;
  const w = 800, h = 180;
  const step = w / (points.length - 1);
  const path = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${i * step} ${h - (p / max) * h}`)
    .join(" ");
  const area = `${path} L ${w} ${h} L 0 ${h} Z`;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-auto">
      <defs>
        <linearGradient id="sparkArea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="oklch(0.66 0.20 275)" stopOpacity="0.4" />
          <stop offset="100%" stopColor="oklch(0.66 0.20 275)" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={area} fill="url(#sparkArea)" />
      <path d={path} fill="none" stroke="oklch(0.78 0.16 195)" strokeWidth="2.5" strokeLinecap="round" />
      {points.map((p, i) => (
        <circle key={i} cx={i * step} cy={h - (p / max) * h} r="3" fill="oklch(0.78 0.16 195)" />
      ))}
    </svg>
  );
}

function FeatureShowcase() {
  const cards = [
    { icon: Compass, title: "AI Career GPS", body: "Know your current position, target, and the exact distance — recalculated daily.", tone: "text-primary bg-primary/10 border-primary/20" },
    { icon: Brain, title: "Recruiter Simulation", body: "Brutally honest screens from Startup, MNC, and FAANG personas with hire probabilities.", tone: "text-success bg-success/10 border-success/20" },
    { icon: MessageSquareCode, title: "Voice Mock Interviews", body: "Technical, HR, system design — with confidence, communication, and technical scores.", tone: "text-warning bg-warning/10 border-warning/20" },
    { icon: GitBranch, title: "GitHub Intelligence", body: "Repo quality, commit frequency, language mastery — distilled into a health score.", tone: "text-accent bg-accent/10 border-accent/20" },
    { icon: Trophy, title: "Weekly Missions + XP", body: "Gamified roadmap with streaks, badges, and tangible progress every week.", tone: "text-primary bg-primary/10 border-primary/20" },
    { icon: LineChart, title: "Market Intelligence", body: "Trending skills, salary trends, and hiring heat by region — updated live.", tone: "text-success bg-success/10 border-success/20" },
  ];
  return (
    <section className="py-24 px-6">
      <div className="max-w-7xl mx-auto">
        <div className="text-center mb-14">
          <div className="font-mono text-[11px] uppercase tracking-[0.22em] text-primary mb-3">Capabilities</div>
          <h2 className="text-3xl md:text-5xl font-semibold tracking-tight text-balance">
            Eleven products. One unified surface.
          </h2>
        </div>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {cards.map((c, i) => (
            <motion.div
              key={c.title}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-50px" }}
              transition={{ duration: 0.5, delay: i * 0.05 }}
              className="card-elev p-6 hover:-translate-y-0.5 transition-transform"
            >
              <div className={`size-10 rounded-xl grid place-items-center border ${c.tone} mb-4`}>
                <c.icon className="size-5" />
              </div>
              <div className="font-semibold mb-1.5">{c.title}</div>
              <p className="text-muted-foreground text-sm">{c.body}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function Testimonials() {
  const t = [
    { quote: "Got my Razorpay SDE-1 offer in 6 weeks. The recruiter simulation alone was worth it.", name: "Priya R.", role: "SDE-1 @ Razorpay" },
    { quote: "Career GPS told me exactly what to learn. No more tutorial hell.", name: "Arjun M.", role: "Frontend @ Postman" },
    { quote: "The mock interviews are uncomfortably realistic. Best $24 I've spent in college.", name: "Sneha K.", role: "SWE @ Atlassian" },
  ];
  return (
    <section className="py-24 px-6 bg-surface/30 border-y border-border" id="testimonials">
      <div className="max-w-7xl mx-auto">
        <div className="text-center mb-14">
          <div className="font-mono text-[11px] uppercase tracking-[0.22em] text-primary mb-3">Outcomes</div>
          <h2 className="text-3xl md:text-5xl font-semibold tracking-tight text-balance">
            Loved by future engineers.
          </h2>
        </div>
        <div className="grid md:grid-cols-3 gap-4">
          {t.map((x) => (
            <div key={x.name} className="card-elev p-6 flex flex-col gap-4">
              <div className="flex gap-0.5">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Star key={i} className="size-4 text-warning fill-warning" />
                ))}
              </div>
              <p className="text-foreground leading-relaxed">"{x.quote}"</p>
              <div className="mt-auto flex items-center gap-3 pt-2 border-t border-border">
                <div className="size-9 rounded-full bg-gradient-brand grid place-items-center text-xs font-semibold">
                  {x.name.split(" ").map(s => s[0]).join("")}
                </div>
                <div>
                  <div className="text-sm font-medium">{x.name}</div>
                  <div className="text-xs text-muted-foreground">{x.role}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function Pricing() {
  const tiers = [
    {
      name: "Free", price: "₹0", cadence: "forever",
      desc: "Get the basics. Ship a stronger resume this week.",
      cta: "Start free", featured: false,
      features: ["Resume ATS analysis", "Basic skill gap radar", "5 mock interviews / month", "Community access"],
    },
    {
      name: "Pro", price: "₹499", cadence: "/ month",
      desc: "For students serious about getting hired.",
      cta: "Go Pro", featured: true,
      features: ["Everything in Free", "Unlimited mock interviews", "AI Career GPS + roadmap", "Recruiter simulation (all 3 tiers)", "GitHub & LinkedIn intelligence", "Hidden opportunities feed"],
    },
    {
      name: "Ultimate", price: "₹1,499", cadence: "/ month",
      desc: "FAANG-track. White-glove support.",
      cta: "Apply for Ultimate", featured: false,
      features: ["Everything in Pro", "1:1 referral pipeline", "Salary negotiation coach", "Guaranteed interview pipeline", "Priority human review"],
    },
  ];
  return (
    <section className="py-24 px-6" id="pricing">
      <div className="max-w-6xl mx-auto">
        <div className="text-center mb-14">
          <div className="font-mono text-[11px] uppercase tracking-[0.22em] text-primary mb-3">Pricing</div>
          <h2 className="text-3xl md:text-5xl font-semibold tracking-tight text-balance">
            Invest in your trajectory.
          </h2>
          <p className="text-muted-foreground mt-3">Average user lifts their first offer by 34%.</p>
        </div>
        <div className="grid md:grid-cols-3 gap-4">
          {tiers.map((t) => (
            <div
              key={t.name}
              className={`card-elev p-7 flex flex-col ${t.featured ? "border-primary/40 bg-primary/[0.04] shadow-glow" : ""}`}
            >
              {t.featured && (
                <div className="self-start mb-4 inline-flex items-center gap-1.5 rounded-full bg-primary/15 text-primary border border-primary/30 px-2.5 py-0.5 text-[10px] font-mono uppercase tracking-wider">
                  <Sparkles className="size-3" /> Most Popular
                </div>
              )}
              <div className="font-semibold text-lg">{t.name}</div>
              <p className="text-sm text-muted-foreground mt-1">{t.desc}</p>
              <div className="mt-5 flex items-baseline gap-1">
                <span className="text-4xl font-semibold tracking-tight">{t.price}</span>
                <span className="text-muted-foreground text-sm">{t.cadence}</span>
              </div>
              <ul className="mt-6 space-y-3 text-sm flex-1">
                {t.features.map((f) => (
                  <li key={f} className="flex items-start gap-2">
                    <CheckCircle2 className="size-4 text-success shrink-0 mt-0.5" />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>
              <Link
                to="/register"
                className={`mt-7 inline-flex items-center justify-center rounded-xl h-11 font-semibold transition-all ${
                  t.featured
                    ? "bg-gradient-brand shadow-glow hover:-translate-y-px"
                    : "border border-border bg-card hover:bg-secondary"
                }`}
              >
                {t.cta}
              </Link>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function CTA() {
  return (
    <section className="py-24 px-6">
      <div className="max-w-5xl mx-auto card-elev p-12 md:p-16 text-center relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-glow opacity-60" />
        <div className="relative">
          <Shield className="size-10 text-primary mx-auto mb-5" />
          <h2 className="text-3xl md:text-5xl font-semibold tracking-tight text-balance">
            Stop guessing. Start shipping toward your offer.
          </h2>
          <p className="text-muted-foreground mt-4 max-w-xl mx-auto">
            Upload your resume in 30 seconds. Get your Career OS in 60.
          </p>
          <Link
            to="/register"
            className="mt-8 inline-flex items-center gap-2 rounded-xl bg-gradient-brand h-12 px-7 font-semibold shadow-glow hover:-translate-y-px transition-transform"
          >
            <Zap className="size-4" />
            Get Started Free
          </Link>
        </div>
      </div>
    </section>
  );
}

function Footer() {
  return (
    <footer className="border-t border-border py-16 px-6">
      <div className="max-w-7xl mx-auto grid md:grid-cols-4 gap-10">
        <div className="md:col-span-2">
          <div className="flex items-center gap-2 mb-4">
            <div className="size-8 rounded-lg bg-gradient-brand grid place-items-center">
              <span className="font-bold text-sm">F</span>
            </div>
            <span className="font-semibold">FutureHire AI</span>
          </div>
          <p className="text-sm text-muted-foreground max-w-sm">
            The career operating system for the next generation of engineers.
          </p>
        </div>
        <div>
          <div className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground mb-4">Product</div>
          <ul className="space-y-3 text-sm text-muted-foreground">
            <li><a href="#features" className="hover:text-foreground">Features</a></li>
            <li><a href="#dashboard" className="hover:text-foreground">Dashboard</a></li>
            <li><a href="#pricing" className="hover:text-foreground">Pricing</a></li>
          </ul>
        </div>
        <div>
          <div className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground mb-4">Company</div>
          <ul className="space-y-3 text-sm text-muted-foreground">
            <li><a href="#" className="hover:text-foreground">About</a></li>
            <li><a href="#" className="hover:text-foreground">Careers</a></li>
            <li><a href="#" className="hover:text-foreground">Privacy</a></li>
            <li><a href="#" className="hover:text-foreground">Terms</a></li>
          </ul>
        </div>
      </div>
      <div className="max-w-7xl mx-auto mt-12 pt-6 border-t border-border flex flex-col sm:flex-row justify-between gap-4 text-xs font-mono text-muted-foreground uppercase tracking-widest">
        <span>© 2026 FutureHire AI</span>
        <span>Built for engineers</span>
      </div>
    </footer>
  );
}
