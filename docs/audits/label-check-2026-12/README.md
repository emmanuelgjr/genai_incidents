# Label check, December 2026 (plan U8)

Measures how often the attack type and severity of landmark entries are right. The sample is 100 of the 2,123 active landmark
entries in v2.15.0, drawn at random with a fixed seed.

1. Open `label.html` in a browser from a local copy of the repo. It needs no server or network.
2. Label the entries. Answers stay in that browser; use **Save file** to keep a copy or to move to another computer.
3. When all 100 are done, save the file and run
   `python scripts/label_check.py score labels.json --labelled-by person` (or `ai-assisted`, or `ai`). This writes `labels.json`,
   `results.json` and a section in `docs/LABEL_QUALITY.md`. It refuses a partial or altered set.

The page does not include the published labels as fields, but six descriptions state the attack type ("Classified attack
vector: ..."). The results are given with and without them. Some titles name the flaw type, and some source pages show their own ratings.
The meanings on the page were written for this check on 2026-12-24; the project had no severity guide before. If you change
one, change it in `scripts/label_check.py` and run `python scripts/label_check.py draw` before you start labelling.
