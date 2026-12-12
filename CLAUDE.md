# Perjury (project notes for Claude Code)

A logic deduction puzzle, hosted as a static site on GitHub Pages. Nine people sit on a 3x3 board. Each has a name, a job and one statement, and each is secretly **honest** (blue, statement is true) or a **liar** (red, statement is false). One person starts revealed. The player calls the other eight; a wrong call reveals that person but costs a strike, and the third strike loses the case. All statements are visible from the start. A revealed liar shows the truth their statement was hiding.

There is no build step and no framework. The repository root is the website.

**Current state: a sample shelf, not yet a daily game.** The site ships 5 sample puzzles, all unlocked, ordered easiest to hardest. There is no one-per-day unlock, no start date and no streak yet. The owner is still choosing a difficulty level from the samples. See "Turning it into a daily game" before adding either.

## Files

| Path | What it is |
|---|---|
| `index.html` | The whole game UI (CSS + JS inline). Loads `puzzles.js`. |
| `puzzles.js` | The puzzle data the page loads: `window.PERJURY_DATA = { puzzles }`. **Generated. Don't hand-edit.** Answers are XOR-masked so they aren't readable at a glance. |
| `manifest.webmanifest`, `icon-*.png`, `apple-touch-icon.png` | Home Screen / install support. |
| `README.md` | Short public description. |
| `.nojekyll` | Tells GitHub Pages to serve files as-is. |
| `.gitignore` | Keeps `tools/data/` (the answers) out of the repo. |
| `tools/gen.py` | Puzzle generator. |
| `tools/verify.py` | Re-proves every puzzle has exactly one solution, reading the statements as the player sees them. |
| `tools/merge.py` | Appends a new batch to the master list. |
| `tools/pack.py` | Turns the master list into `puzzles.js`. |
| `tools/data/puzzles-source.json` | **The master list of puzzles, with plain answers.** Git-ignored on purpose so the answers aren't public. Lives only on this Mac. Back it up; if it's lost, new puzzles can still be generated, but the existing ones can only be recovered from `puzzles.js`. |

The tools are plain Python 3 (3.8 or newer, no packages). Run them from the `tools/` folder.

## Hard rules

- **Never change a puzzle's `id`, and never reorder, remove or replace existing puzzles.** Saved progress in players' browsers is keyed by puzzle `id` (`n` + the seed, e.g. `n128`), and the numbered shelf shows puzzles in list order. Only ever append.
- **Keep the localStorage key `perjury-v2`.** Renaming it wipes every player's progress. All project sites of one GitHub account share one browser storage area (`<owner>.github.io`), so the key must also stay different from every other game's key (Addy or Josh? uses `addy-or-josh-v1`).
- **Keep the saved shape readable.** The page stores `{ cur, S }`, where `S[id] = { m, n, miss, x, t, on, end }` (revealed tiles, notes, missed tiles, strikes, time in ms, clock started, 0 = open / 1 = solved / 2 = lost). If you add fields, old saves must still load.
- **Never commit `tools/data/`.** It contains the answers.
- **The mask key `23130` appears in two places:** `tools/pack.py` (`KEY`) and `index.html` (function `liar`). Change neither, or both together.
- Always run `tools/verify.py` before publishing. Don't publish a puzzle that fails it.
- Owner's wording rules: no ambiguous statements, speakers say "I" / "me" and never their own name, no statements about other statements. Blue = honest, red = liar.

## Deploying to GitHub Pages (first time)

The owner will tell you which GitHub account to use. Check with `gh auth status` and switch with `gh auth switch` if needed. Then, from this folder:

```bash
git init -b main
git add -A
git commit -m "Perjury initial site"
gh repo create perjury-game --public --source=. --push
gh api -X POST "repos/{owner}/perjury-game/pages" -f "source[branch]=main" -f "source[path]=/"
```

The site appears at `https://<owner>.github.io/perjury-game/` a few minutes later. Confirm with `gh api repos/{owner}/perjury-game/pages`.

Pages needs a **public** repo on a free account. Before the first commit, run `git status` and check that nothing under `tools/data/` is listed.

## Adding new puzzles

1. Pick seeds that aren't already used. Used seeds: `python3 -c "import json;print(*[p['seed'] for p in json.load(open('data/puzzles-source.json'))])"` (run in `tools/`). So far: 1, 105, 107, 128, 212. Use a fresh range, e.g. 3001+.
2. Generate, from `tools/`. Two processes in parallel use two cores:
   ```bash
   cd tools
   python3 gen.py 3001 4 8 data/new-a.json 5 6 &
   python3 gen.py 3005 3 8 data/new-b.json 5 6 &
   wait
   ```
   Arguments: first seed, how many seeds to try, seconds spent hardening each puzzle, output file, then optionally the lowest and highest allowed "opening" (see Difficulty). Seeds outside the range are skipped, so a batch can come back smaller than asked.
3. Check them: `python3 verify.py data/new-a.json data/new-b.json`
4. Append: `python3 merge.py data/new-a.json data/new-b.json`
5. Rebuild the page data: `python3 pack.py`
6. Verify the whole list: `python3 verify.py`
7. Open `index.html` through a local server (`python3 -m http.server` in the project root) and play one new puzzle.
8. Commit and push only the site files (`puzzles.js` is normally the only one that changes):
   ```bash
   git add puzzles.js && git commit -m "Add puzzles N–M" && git push
   ```

The shelf under the board draws one numbered button per puzzle and wraps onto more lines. Its caption in `index.html` ("Five samples, each harder than the last.") is fixed text: update it when the list changes. Past a dozen or so puzzles the shelf needs a redesign (see next section).

## Turning it into a daily game

Not built yet. When the owner asks for it, follow the Addy or Josh? pattern (`../addy-or-josh/CLAUDE.md`):

- Add a `start` date to `PERJURY_DATA` (written by `pack.py`); puzzle `i` is shown on `start + i` days, unlocking at local midnight.
- Once a start date ships, never change it and never reorder the list: a streak depends on which puzzle belongs to which day.
- Keep reading existing saves (`perjury-v2`, keyed by puzzle `id`), so the samples people already solved stay solved.
- When the list runs out, show "No puzzle today" and don't break the streak.
- Ask the owner whether the 5 samples become days 1–5 or stay a separate practice set. Don't decide that alone.

## Difficulty settings (in tools/gen.py)

- Difficulty is measured as "how many statements must be combined to prove the next person". `rate()` returns the list of steps; the first number of the first step is the **opening**.
- The samples, in order: `n128` opens at 4, `n107` at 5, `n212` at 5 (three 5-steps in a row), `n105` at 6, `n1` at 6 (three 6-steps in a row). The original Hearsay game the owner found too easy opens at 1.
- More seconds per puzzle makes puzzles harder: in test runs 0.4 s gave openings of mostly 5 (range 4–6) and 8 s mostly 6 (range 4–7). Use the min/max opening arguments to pin a level.
- 3 to 6 of the nine are liars. Each job has exactly three people.
- `CAPS` limits how many statements of one kind a puzzle can have, so boards stay varied.
- The owner has not yet said which sample level is right, or whether three strikes is the right limit. Ask before generating a big batch.

## Notes on the page

- Progress is saved in `localStorage` (key `perjury-v2`), per browser. There is no backup code for moving progress between devices yet.
- The two lines near the end of `index.html` that mention `window.claude?.hot` are for when the page runs as a Claude artifact. On GitHub Pages `window.claude` is undefined and they do nothing.
- Fonts (Bricolage Grotesque, Newsreader) load from Google Fonts; without a connection the page falls back to system fonts and still works.
- "Copy result" copies a spoiler-free grid: black = the given person, yellow = called right, red = strike, white = never called (case lost).
- Notes mode tags a person without calling them; notes are never checked.
- Light and dark themes follow the device setting.
