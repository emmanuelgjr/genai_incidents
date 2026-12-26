# Check of MIT's harm ratings, December 2026 (plan U12)

MIT's AI Incident Tracker rates the harm in AI Incident Database cases with a language model. This check shows how often a person
gives the same score. The sample is 50 of the ratings on entries that stand, drawn at random with a fixed seed.

1. Open `label.html` in a browser from a local copy of the repo. The page itself needs no server or network; the source links do.
2. For each case, pick the worst harm it directly caused and its score from 1 to 5. The text is short, so open the first link.
3. Answers stay in that browser. When all 50 are done, choose **Save file** and run
   `python scripts/rating_check.py score rating-labels.json --labelled-by person` (or `ai-assisted`, or `ai`).

The page does not show MIT's rating. The scale is shortened from MIT's published
[Severity Scales](https://airisk.mit.edu/ai-incident-tracker/harm-taxonomy) table (MIT AI Risk Initiative, CC BY 4.0), read on
2026-12-26. That table covers ten of the 13 categories; it gives no levels for psychological harm, epistemic harm or child sexual
exploitation and abuse. The explanations of the categories are ours.
