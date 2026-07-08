// Auth + onboarding calls against the FutureHire backend.

import { apiFetch, clearTokens, setTokens } from "./client";

export type AuthUser = {
  id: string;
  email: string;
  fullName: string;
  role: string;
  status: string;
  onboardingStatus: string;
};

type TokenPair = { accessToken: string; refreshToken: string };

export async function register(input: {
  email: string;
  password: string;
  fullName: string;
}): Promise<AuthUser> {
  return apiFetch<AuthUser>("/auth/register", {
    method: "POST",
    body: JSON.stringify({
      email: input.email,
      password: input.password,
      full_name: input.fullName,
    }),
  });
}

export async function login(input: {
  email: string;
  password: string;
}): Promise<AuthUser> {
  const result = await apiFetch<{ user: AuthUser; tokens: TokenPair }>(
    "/auth/login",
    { method: "POST", body: JSON.stringify(input) },
  );
  setTokens(result.tokens.accessToken, result.tokens.refreshToken);
  return result.user;
}

export async function logout(): Promise<void> {
  try {
    await apiFetch("/auth/logout", { method: "POST" });
  } finally {
    clearTokens();
  }
}

export async function me(): Promise<AuthUser> {
  return apiFetch<AuthUser>("/auth/me");
}

// Saves onboarding inputs and kicks off the backend analysis pipeline
// (resume → skill gap → career GPS → readiness → roadmap).
// Backend (`OnboardingSubmitRequest`) is a CamelModel, so it accepts these
// camelCase keys directly. Empty optional fields are stripped before sending.
export type OnboardingInput = {
  targetRole: string;
  expectedSalary?: string;
  careerGoal?: string;
  university?: string;
  graduationYear?: number;
  githubUrl?: string;
  linkedinUrl?: string;
  portfolioUrl?: string;
};

export async function submitOnboarding(input: OnboardingInput): Promise<void> {
  // Drop blank/undefined optionals so backend URL/length validators don't
  // reject empty strings.
  const payload = Object.fromEntries(
    Object.entries(input).filter(([, v]) => v !== undefined && v !== "" && v !== null),
  );
  await apiFetch("/onboarding/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// Uploads a resume file and triggers analysis against the given target role.
// Used by the onboarding wizard's optional resume step.
export async function uploadResume(file: File, targetRole: string): Promise<void> {
  const upload = new FormData();
  upload.append("file", file);
  await apiFetch("/resume/upload", { method: "POST", body: upload });
  const analyze = new FormData();
  analyze.append("target_role", targetRole);
  await apiFetch("/resume/analyze", { method: "POST", body: analyze });
}

// Synchronously runs the analysis pipeline (handy for demos so the dashboard
// is populated with real AI data immediately).
export async function runOnboardingNow(): Promise<void> {
  await apiFetch("/onboarding/run-now", { method: "POST" });
}
