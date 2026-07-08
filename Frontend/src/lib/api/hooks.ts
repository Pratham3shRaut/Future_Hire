// React Query hooks for every backend feature. All data is live — no mock
// fallback. Components render loading / empty states when there's no data yet.

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiFetch, isAuthenticated } from "./client";

const authed = () => isAuthenticated();

// ---- Resume ----
export type ResumeAnalysis = {
  ats: number | null;
  keywords: number | null;
  impact: number | null;
  formatting: number | null;
  matched: string[];
  missing: string[];
  recommendations: string[];
};
export const useResume = () =>
  useQuery({
    queryKey: ["resume"],
    queryFn: () => apiFetch<ResumeAnalysis>("/resume/analysis"),
    enabled: authed(),
    retry: false,
  });

// ---- GitHub ----
export type GitHub = {
  score: number;
  developerMaturityScore: number;
  commits: number;
  streak: number;
  prsMerged: number;
  topLanguages: { name: string; pct: number }[];
  highlights: string[];
  recommendations: string[];
};
export const useGithub = () =>
  useQuery({
    queryKey: ["github"],
    queryFn: () => apiFetch<GitHub>("/github"),
    enabled: authed(),
    retry: false,
  });

// ---- LinkedIn ----
export type LinkedIn = {
  profileUrl: string;
  headline: string | null;
  linkedinScore: number;
  networkingScore: number;
  optimizationSuggestions: string[];
  skills: string[];
};
export const useLinkedin = () =>
  useQuery({
    queryKey: ["linkedin"],
    queryFn: () => apiFetch<LinkedIn>("/linkedin"),
    enabled: authed(),
    retry: false,
  });

// ---- Market ----
export type Market = {
  role: string;
  region: string;
  trendingSkills: { name: string; demand: number; growth: string }[];
  salaryTrend: { month: string; entry: number; mid: number; senior: number }[];
  insights: string[];
  generated: boolean;
};
export const useMarket = () =>
  useQuery({
    queryKey: ["market"],
    queryFn: () => apiFetch<Market>("/market"),
    enabled: authed(),
    retry: false,
  });

// ---- Interviews ----
export type InterviewSummary = {
  id: string;
  type: string;
  score: number | null;
  status: string;
  createdAt: string;
  durationSeconds: number | null;
};
export const useInterviews = () =>
  useQuery({
    queryKey: ["interviews"],
    queryFn: () => apiFetch<InterviewSummary[]>("/interviews"),
    enabled: authed(),
    retry: false,
  });

// ---- Recruiter ----
export type RecruiterSim = {
  id: string;
  mode: string;
  type: string;
  company: string | null;
  tone: string | null;
  hireProbability: number;
  strengths: string[];
  weaknesses: string[];
  riskFactors: string[];
  suggestions: string | null;
};
export const useRecruiters = () =>
  useQuery({
    queryKey: ["recruiters"],
    queryFn: () => apiFetch<RecruiterSim[]>("/recruiter"),
    enabled: authed(),
    retry: false,
  });

// ---- Projects ----
export type Project = {
  id: string;
  title: string;
  problemStatement: string | null;
  impact: string | null;
  features: string[];
  techStack: string[];
  deploymentPlan: string | null;
  difficulty: string;
  estimatedDuration: string | null;
};
export const useProjects = () =>
  useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<Project[]>("/projects"),
    enabled: authed(),
    retry: false,
  });
export const useGenerateProjects = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (count: number) =>
      apiFetch<Project[]>("/projects/generate", {
        method: "POST",
        body: JSON.stringify({ count }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });
};

// ---- Achievements ----
export type Achievement = {
  code: string;
  name: string;
  description: string | null;
  icon: string | null;
  xpReward: number;
  unlocked: boolean;
  progressPct: number;
};
export const useAchievements = () =>
  useQuery({
    queryKey: ["achievements"],
    queryFn: () => apiFetch<Achievement[]>("/achievements"),
    enabled: authed(),
    retry: false,
  });

// ---- Applications (Kanban) ----
export type Application = {
  id: string;
  company: string;
  role: string;
  stage: string;
  salary: string | null;
  fitScore: number | null;
  interviewStage: string | null;
  offerDeadline: string | null;
  rejectionReason: string | null;
  notes: string | null;
};
export type ApplicationBoard = {
  wishlist: Application[];
  applied: Application[];
  interviewing: Application[];
  offer: Application[];
  rejected: Application[];
  counts: Record<string, number>;
};
export const useApplicationBoard = () =>
  useQuery({
    queryKey: ["applications"],
    queryFn: () => apiFetch<ApplicationBoard>("/applications/board"),
    enabled: authed(),
    retry: false,
  });
export const useCreateApplication = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Partial<Application>) =>
      apiFetch<Application>("/applications", { method: "POST", body: JSON.stringify(body) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["applications"] }),
  });
};

// ---- Opportunities (live job postings) ----
export type Opportunity = {
  id: string;
  title: string;
  company: string;
  location: string | null;
  salary: string | null;
  url: string;
  category: string | null;
  jobType: string | null;
  tags: string[];
  publishedAt: string | null;
  fitScore: number | null;
  source: string;
};
export const useOpportunities = (search: string) =>
  useQuery({
    queryKey: ["opportunities", search],
    queryFn: () =>
      apiFetch<Opportunity[]>(`/opportunities${search ? `?search=${encodeURIComponent(search)}` : ""}`),
    enabled: authed(),
    staleTime: 5 * 60_000,
    retry: false,
  });

// ---- Roadmap ----
export type RoadmapWeek = {
  week: string;
  title: string;
  status: string;
  tasks: { name: string; duration: string | null; priority: string }[];
};
export type Roadmap = {
  id: string;
  title: string;
  progressPct: number;
  estimatedOutcome: string | null;
  weeks: RoadmapWeek[];
};
export const useRoadmap = () =>
  useQuery({
    queryKey: ["roadmap"],
    queryFn: () => apiFetch<Roadmap>("/roadmap"),
    enabled: authed(),
    retry: false,
  });
