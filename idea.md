Problem: A four-piece wedding cover band plans a three-hour reception from a Notes app list of 45 songs, but nobody knows whether the list actually fills three hours or whether two slow ballads will land back-to-back at 8:40 pm.
Who: Gigging musicians and cover/wedding bands who plan setlists in Notes, Google Docs, or on paper.
Today: They add song names, guess durations, and reorder by feel; mid-gig they cut songs or stall while the singer decides, and slow clusters empty the dance floor.
Alternatives: BandHelper (paid cloud band-management app with setlists but no automatic key-jump or ballad pacing analysis, and not a local-first CLI) and a shared Google Sheets template (manual duration math, no musical key or energy checks, easy to break).
Why this wins: A local-first Python CLI that reads one small JSON file, sums music plus transition time, flags awkward key jumps and back-to-back ballads, and exports Markdown/JSON the band can print or share; optional local Ollama suggestions with no API keys.
VERDICT: BUILD
