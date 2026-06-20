// Live dashboard data from the backend. No mock fallback — callers render
// loading / empty states when there's nothing yet.

import { useQuery } from "@tanstack/react-query";

import { apiFetch, isAuthenticated } from "./client";

export type DashboardData = {
  user: {
    name: string;
    initials: string;
    email: string;
    level: number;
    xp: number;
    xpToNext: number;
    streak: number;
    targetRole: string | null;
    expectedSalary: string | null;
  };
  readiness: {
    score: number;
    delta: number;
    level: string;
    daysToTarget: number | null;
    topPercentile: number | null;
  };
  placementProbability: { role: string; value: number; color: string }[];
  salary: { current: string | null; projected: string | null; growth: number | null };
  skillRadar: { skill: string; you: number; peers: number | null }[];
  roadmap: {
    week: string;
    title: string;
    status: string;
    tasks: { name: string; duration: string | null; priority: string }[];
  }[];
  missions: { id: number | string; name: string; xp: number; progress: number }[];
  achievements: { name: string; unlocked: boolean }[];
};

export function fetchDashboard(): Promise<DashboardData> {
  return apiFetch<DashboardData>("/dashboard");
}

export function useDashboard() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: fetchDashboard,
    enabled: isAuthenticated(),
    staleTime: 30_000,
    retry: false,
  });
}
