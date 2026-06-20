// Interactive product tour: spotlights the real sidebar tabs + key UI so a new
// user understands the whole app in ~60 seconds. Powered by driver.js.
import { driver, type DriveStep } from "driver.js";
import "driver.js/dist/driver.css";
import "./tour.css"; // FutureHire dark theme overrides — must load after driver.css

const TOUR_FLAG = "fh_tour_seen";

const steps: DriveStep[] = [
  {
    popover: {
      title: "Welcome to FutureHire 👋",
      description:
        "This is your AI Career OS. Quick 60-second tour of everything you can do — hit Next, or skip anytime.",
    },
  },
  {
    element: '[data-tour="dashboard"]',
    popover: {
      title: "Dashboard",
      description:
        "Your home base: a live job-readiness score, skill radar, and roadmap — all built from your real data.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="roadmap"]',
    popover: {
      title: "Career GPS",
      description:
        "Your week-by-week plan to your target role, plus a skill-gap breakdown of exactly what to learn next.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="interviews"]',
    popover: {
      title: "Mock Interviews",
      description: "AI generates role-specific questions, you answer, and it scores depth + communication.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="opportunities"]',
    popover: {
      title: "Opportunities",
      description: "Live remote job openings pulled from real boards and matched to your target role.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="jobs"]',
    popover: {
      title: "Applications",
      description: "Track every application on a Kanban board — wishlist, applied, interviewing, offer.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="projects"]',
    popover: {
      title: "Projects",
      description: "AI suggests portfolio projects with full tech stacks and deployment plans for your goal.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="resume"]',
    popover: {
      title: "Resume Lab",
      description: "Your ATS score, matched & missing keywords, and concrete fixes. Re-upload anytime to track progress.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="github"]',
    popover: {
      title: "GitHub Intel",
      description: "Auto-pulled from the GitHub link you gave at setup — repos, languages, and a developer score.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="linkedin"]',
    popover: {
      title: "LinkedIn Intel",
      description: "Pre-filled from onboarding. Add your headline & summary for a stronger profile score.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="market"]',
    popover: {
      title: "Market Intel",
      description: "Trending skills and salary trends for your role, so you know where the market is heading.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="achievements"]',
    popover: {
      title: "Achievements",
      description: "Earn XP and level up as you upload, practice, apply, and ship. Your progress, gamified.",
      side: "right",
      align: "start",
    },
  },
  {
    element: '[data-tour="search"]',
    popover: {
      title: "Jump anywhere",
      description: "Search to move fast between sections without hunting through the sidebar.",
      side: "bottom",
      align: "start",
    },
  },
  {
    element: '[data-tour="profile"]',
    popover: {
      title: "Your progress",
      description: "Your level, streak, and XP toward the next level live here.",
      side: "top",
      align: "start",
    },
  },
  {
    popover: {
      title: "You're all set 🚀",
      description:
        "Start with Resume Lab or Career GPS. You can replay this tour anytime from the “Tour” button up top.",
    },
  },
];

export function startAppTour(): void {
  const d = driver({
    showProgress: true,
    allowClose: true,
    popoverClass: "fh-tour",
    overlayColor: "#08080c",
    overlayOpacity: 0.72,
    stagePadding: 6,
    stageRadius: 10,
    nextBtnText: "Next →",
    prevBtnText: "← Back",
    doneBtnText: "Done",
    steps,
    onDestroyed: () => {
      try {
        window.localStorage.setItem(TOUR_FLAG, "1");
      } catch {
        /* ignore */
      }
    },
  });
  d.drive();
}

// Auto-run once for a first-time user. Safe to call on every /app mount.
export function maybeAutoStartTour(): void {
  try {
    if (window.localStorage.getItem(TOUR_FLAG)) return;
  } catch {
    return;
  }
  // Mark immediately so it never double-fires, then start on the next frame
  // once the sidebar/header have painted.
  try {
    window.localStorage.setItem(TOUR_FLAG, "1");
  } catch {
    /* ignore */
  }
  setTimeout(startAppTour, 600);
}
