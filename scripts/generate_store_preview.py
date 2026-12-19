#!/usr/bin/env python3
"""Build the real popup and inject a local mock runtime for store screenshots."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent.parent
PREVIEW_SCRIPT = r"""
(() => {
  const now = Date.now();
  const today = new Date().toDateString();
  const state = {
    onBreak: false,
    breakStartTime: null,
    breakEndTime: null,
    currentBreakDuration: null,
    cooldownEndTime: null,
    unlockCategories: [],
    unlockAll: false,
    breakWhitelist: [],
    blockedSites: [
      'facebook.com', 'instagram.com', 'x.com', 'twitter.com', 'reddit.com',
      'youtube.com', 'tiktok.com', 'theguardian.com', 'strava.com', 'chess.com'
    ],
    siteCategories: {
      'facebook.com': 'Social', 'instagram.com': 'Social', 'x.com': 'Social',
      'twitter.com': 'Social', 'reddit.com': 'Social', 'youtube.com': 'Video',
      'tiktok.com': 'Video', 'theguardian.com': 'News', 'strava.com': 'Sports',
      'chess.com': 'Games'
    },
    todayOnlyBlockedSites: ['medium.com'],
    todayOnlyBlockedSitesDate: today,
    rememberedTodayOnlySites: [
      { domain: 'medium.com', blockedAt: now - 60000 },
      { domain: 'substack.com', blockedAt: now - 3600000 },
      { domain: 'reddit.com', blockedAt: now - 86400000 }
    ],
    nogoList: ['shein.com', 'temu.com', 'wish.com', 'x.com'],
    nogoListRemovalTimers: {},
    whitelistedSites: ['music.youtube.com', 'consent.youtube.com'],
    breakDuration: 5,
    cooldownDuration: 30,
    breakWarningTime: 2,
    challengeType: 'rickroll',
    vocabLanguage: 'en_fr',
    redirectType: 'gif',
    snoozeLimit: 2,
    snoozeCount: 0,
    dailyGoals: [
      { id: 1, text: 'Read 30 pages of "The Pragmatic Programmer"', completed: true, boosted: false },
      { id: 2, text: 'Finish Q3 Analytics Report', completed: true, boosted: false },
      { id: 3, text: 'Review 5 Pull Requests', completed: false, boosted: true },
      { id: 4, text: 'Call Mom', completed: true, boosted: false },
      { id: 5, text: 'Prepare Slide Deck for Monday', completed: false, boosted: false }
    ],
    previousDayGoals: [],
    showPreviousGoals: false,
    lastGoalDate: today,
    hasSetGoalsToday: true,
    todayTimeline: [
      { type: 'break', timestamp: now - 6 * 3600000, totalDuration: 2, plannedDuration: 2, snoozeCount: 0 },
      { type: 'goal', timestamp: now - 5.5 * 3600000, goalText: 'Read 30 pages of "The Pragmatic Programmer"' },
      { type: 'break', timestamp: now - 4.5 * 3600000, totalDuration: 5, plannedDuration: 5, snoozeCount: 0 },
      { type: 'break', timestamp: now - 3 * 3600000, totalDuration: 12, plannedDuration: 5, snoozeCount: 2 },
      { type: 'goal', timestamp: now - 2.5 * 3600000, goalText: 'Finish Q3 Analytics Report' },
      { type: 'goal', timestamp: now - 1.5 * 3600000, goalText: 'Call Mom' }
    ],
    backlog: [
      { id: 11, text: 'Organize project notes', addedToBacklogDate: today, addedToBacklogTs: now - 86400000 },
      { id: 12, text: 'Review budget', addedToBacklogDate: today, addedToBacklogTs: now - 172800000 },
      { id: 13, text: 'Plan next week', addedToBacklogDate: today, addedToBacklogTs: now - 259200000 }
    ],
    timelineHistory: {},
    vocabulary: [],
    blockStats: {
      totalBlocksToday: 42,
      blocksByDomain: {
        'twitter.com': 15,
        'instagram.com': 12,
        'youtube.com': 8,
        'facebook.com': 5,
        'reddit.com': 2
      }
    },
    vocabStats: { manuallyAdded: 0, manuallyRemoved: 0 },
    customDictionaries: {}
  };

  const respond = request => {
    switch (request.action) {
      case 'getState':
        return { state, isFirstBreak: false };
      case 'addTodayOnlyBlockedSite': {
        const domain = String(request.pattern || '').trim().toLowerCase();
        if (state.blockedSites.includes(domain)) {
          return {
            success: true,
            added: false,
            status: 'already-permanently-blocked',
            message: 'This site is already in Focus Saboteurs.'
          };
        }
        if (state.todayOnlyBlockedSites.includes(domain)) {
          return {
            success: true,
            added: false,
            status: 'already-blocked-today',
            message: 'This site is already blocked today.'
          };
        }
        state.todayOnlyBlockedSites.push(domain);
        state.rememberedTodayOnlySites = state.rememberedTodayOnlySites
          .filter(site => site.domain !== domain);
        state.rememberedTodayOnlySites.unshift({ domain, blockedAt: Date.now() });
        return { success: true, added: true, status: 'added' };
      }
      case 'removeTodayOnlyBlockedSite':
        state.todayOnlyBlockedSites = state.todayOnlyBlockedSites
          .filter(site => site !== request.domain);
        return { success: true };
      case 'resetTodayOnlyBlockedSites':
        state.rememberedTodayOnlySites = [];
        return { success: true };
      case 'addGoal':
        state.dailyGoals.push({
          id: Date.now(),
          text: String(request.goalText || '').trim(),
          completed: false,
          boosted: false
        });
        return { success: true };
      case 'toggleGoal': {
        const goal = state.dailyGoals.find(item => item.id === request.goalId);
        if (goal) goal.completed = !goal.completed;
        return { success: Boolean(goal) };
      }
      case 'removeGoal':
        state.dailyGoals = state.dailyGoals.filter(item => item.id !== request.goalId);
        return { success: true };
      case 'updateSiteCategory':
        state.siteCategories[request.domain] = request.category;
        return { success: true };
      default:
        return { success: true };
    }
  };

  window.chrome = {
    runtime: {
      id: 'gorudo-store-preview',
      lastError: null,
      sendMessage: async request => respond(request)
    }
  };

  const temporarySiteInput = document.getElementById('newTodayOnlySiteInput');
  if (temporarySiteInput) temporarySiteInput.value = 'me';
})();
"""

SCREENSHOT_STYLE = """
<style>
  body { min-height: 600px; max-height: none; overflow-y: visible; }
  .status {
    background: linear-gradient(to bottom, #2a2a2a, #1a1a1a);
    color: #fff;
    border-color: #000;
  }
</style>
"""


def main():
    with tempfile.TemporaryDirectory(prefix="gorudo-store-preview-") as temp_dir:
        build_root = Path(temp_dir)
        shutil.copytree(ROOT / "src", build_root / "src")
        (build_root / "scripts").mkdir()
        for filename in ("build.py", "config.py"):
            shutil.copy2(ROOT / "scripts" / filename, build_root / "scripts" / filename)

        subprocess.run(
            [sys.executable, str(build_root / "scripts" / "build.py"), "prod"],
            cwd=build_root,
            check=True,
        )

        production_dir = build_root / "dist" / "prod"
        preview_root = ROOT / "build" / "store-preview"
        popup_dir = preview_root / "popup"
        popup_dir.mkdir(parents=True, exist_ok=True)

        for asset_dir in ("assets", "data"):
            shutil.copytree(
                production_dir / asset_dir,
                preview_root / asset_dir,
                dirs_exist_ok=True,
            )
        for filename in ("popup.css", "popup.js"):
            shutil.copy2(production_dir / "popup" / filename, popup_dir / filename)

        template = production_dir / "popup" / "popup.html"
        output = popup_dir / "store-preview.html"
        if not template.is_file():
            raise FileNotFoundError(f"Production popup template not found: {template}")

        html = template.read_text(encoding="utf-8")
        popup_script_tag = '<script src="popup.js"></script>'
        if html.count(popup_script_tag) != 1:
            raise RuntimeError("Expected exactly one popup.js script tag in popup.html")
        if "</head>" not in html:
            raise RuntimeError("Popup template has no closing head tag")

        html = html.replace("</head>", SCREENSHOT_STYLE + "\n</head>", 1)
        injected_runtime = f"<script>\n{PREVIEW_SCRIPT}\n</script>\n{popup_script_tag}"
        html = html.replace(popup_script_tag, injected_runtime, 1)
        output.write_text(html, encoding="utf-8")
        print(f"Store preview generated: {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
