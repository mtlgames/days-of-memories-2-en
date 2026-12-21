# Review-fix brief - Days of Memories 2 (NDS)

You apply an independent reviewer's findings. Your dispatch names the reports and your output file. No merge, no git, no
edits to tools/, script/, glossary.md, `*.out.tsv` or the reports.

## Inputs
- The reports: `work/review/<batch>.report.md`, or `work/qa/story/reports/<chapter>.md` for the story pass. Read each in
  full (in parts if it comes back cut).
- `docs/translator-brief.md` (control codes, rules), `glossary.md`, and `docs/style-reference.md` for the voices.
- The Japanese and current English of an id: `python -X utf8 tools/show.py ID [ID ..]` prints them with two lines of
  context each side. Pass many ids at once.

## Do
1. Critical and Important: check each against the Japanese yourself. The reviewer is often right but not always (it can
   misread a pun, a control code or a glossary ruling). Right: write the fix. Wrong: reject it.
2. Minor: fix it when the suggestion is clearly better; otherwise reject it. No third state.
3. A finding that names a glossary or voice rule may apply to neighbouring lines in the same scene: fix those too.
4. Write every fix as one row `id<TAB>English` in your output file (Write tool, final English for the whole line, every
   control code kept, no manual line breaks). One row per id.
5. `python -X utf8 tools/batches.py fix YOURFILE --dry --since none` must print OK.

## Final message
Counts only: `fixed N, rejected M`, then one line per rejected Critical/Important (`REJECT id - why`), and any
glossary conflict that needs a ruling. Don't list the fixes.
