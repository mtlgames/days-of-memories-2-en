# Translator brief - Days of Memories 2 (NDS, SNK Playmore)

You translate part of the Japanese script into natural English for a fan patch. The game holds three SNK dating sims
with fighting-game characters: script/4 (a high-school girl and eight SNK heroes), script/5 (a photographer and eight
SNK heroines) and script/6 (a boy in a strange hospital). Light, warm romantic comedy with in-jokes, some drama.
Work only on the batches named in your dispatch, in the order given, each to a passing check before the next. Do all
translation yourself: no subagents, no machine-translation tool, no scripts that write English.
Read files over ~4 KB in parts (Read with offset/limit): a whole read may come back cut by a trimming plugin.

## Read first
1. `docs/style-reference.md` - character voices (your scenario's table).
2. `glossary.md` - all of it once: rulings, style rules, names, decisions. Binding.
3. `docs/synopsis.md` if it exists - your scenario's part.

## Input: `work/tl/<batch>.txt`
`row<TAB>speaker<TAB>Japanese`; a `# file` line marks a new script file. Speaker `{giv}` is the player; `-` is narration
(or an unnamed voice); `[choice]` is a choice box. Lines run in story order, but a file can hold both branches of a
choice one after the other. Within a route, S files are early scenes, M map events, L later dates, X the finale.

## Output: `work/tl/<batch>.out.tsv`, written with your Write tool (never a shell heredoc)
`row<TAB>English`, every row number once, same order, no `#` lines, no speaker, no blank lines. No tabs inside.

## Format rules (the check enforces them)
- Write only what is said: the game adds the speaker's name and no quotation marks. No quotes around a whole line.
- No line breaks: the engine wraps. A box holds 3 rows, about 110-120 characters in all. Prefer to fit one box; when a
  line truly needs more, put `{page}` between sentences to start a second box. Never abbreviate to fit.
- `{giv}` / `{fam}` are the player's names. "{giv}-kun", "{giv}'s" are fine. They may become "you", or be left out where
  English would. Never add one the Japanese line doesn't have. `{fam}{giv}` -> `{giv} {fam}`.
- Keep every other `{...}` code exactly. In the few lines that show `Mr.BIG{r}...`, keep `Mr. Big{r}` in front.
- Choices: options separated by `#`, same number and order, each at most about 38 characters.
- Plain ASCII plus ♪ ☆ ♥ and accented letters (é, ü). Type `...` and `--`.
- Dry run for one line: `python -X utf8 tools/batches.py fit "text" --id <id>` (ids are in `work/tl/<batch>.tsv`).

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id (it prints ids; the row number
is that id's line in `<batch>.tsv`) with the Edit tool until it prints OK. Never run `merge`, `fix` or git: the
controller does (parallel merges lose lines). A glossary complaint where the Japanese word isn't the term: rephrase so it passes only if that reads
naturally, else report it.

## Style
- Faithful: same information, same order of ideas; adapt idiom, add nothing, skip nothing. Wordplay must still land as a
  joke (no translator notes).
- Read like dialogue written in English. Don't translate word order, don't start every line with "Well," or "Ah,", don't
  repeat a name in every line because the Japanese does.
- Keep each speaker audible (style reference). Register markers must become English devices, not neutral prose.
- Who is the subject? Japanese drops it: read the neighbours before you pick I / you / he / she.
- Sound effects and actions: short English in asterisks, `*Click*`, `*Turns away*`.
- Keep a sentence that runs over several rows readable in sequence.
- Tone stays as tame as the original. All content is a light romance.

## Mistakes reviewers found (grows between waves)
- Don't let a common noun trip a name rule (舞 "dance", 静か "quiet", 涼しい "cool").

## Report (your final message, only this, under 40 lines)
Batches done and row counts; `NEW TERM: jp -> en`; `VOICE: name - correction`; `UNSURE: id - note`; then `SYNOPSIS:` 6-12
lines for the route you translated: what happens in order, who is who, reveals, how the endings differ.
