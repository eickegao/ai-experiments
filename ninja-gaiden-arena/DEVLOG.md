# Dev log — how we got an AI to play Ninja Gaiden II

Material for the episode "How we got an AI to play a game" (我们怎么让 AI 打游戏). The key question of that episode: a chat model only answers questions (text/picture in, text out), so how does it end up playing a game? Answer: the harness gives it eyes (a screenshot every turn), turns its words into fingers (it must answer in a fixed JSON format that our program converts into button presses), and stops time (the game is paused while it thinks, turning a real-time game into a turn-based one); the system prompt is the game manual, and the loop runs thousands of times. One entry per change or failure; keep screenshots under `results/<run>/frames/`.

## 2026-12-04
- **Emulator**: stable-retro 1.0.2 (FCEUmm core). Our cartridge dump is the Famicom version (暗黒の邪神剣, mapper 4, sha1 030ca026…), not the US ROM the bundled integration expects, so we ship a custom integration `integration/NinjaGaiden2CN-Nes/` (RAM vars copied from stable-retro: health 0x80, lives 0xA5, score 0xA1). ROM is gitignored.
- **Boot**: pressing START too early plays the intro cut-scene (第一章). Working sequence: START 30f, wait 90f, START 30f, wait 120f → Stage 1-1. Saved as `Stage1.state`.
- **First probe**: holding RIGHT and jumping now and then, Ryu jumps into the red pillar, clings to it and never comes off. Wall-clinging is the first thing a naive player (or model) will get stuck on — the prompt now explains how to jump off a wall.
- **Harness**: pause every decision, send a 2x screenshot + a status line, model answers JSON `{"buttons", "frames" (1-30), "why"}`. All frames go to a 60 fps replay mp4, so the paused play looks real-time.
- **Act detection**: the HUD's "1-1" digits (rows 8-15, cols 160-191) are watched; a change means the act changed. First attempt watched the TIMER row by mistake and fired every second.
- **Dry run** (free scripted agent, 150 decisions, ~25 s of game time): health 16→14, no act change.
