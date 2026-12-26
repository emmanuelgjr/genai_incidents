# Impact on every entry: the rule and its first robustness test

Date: 2026-12-25 · Plan task U12 · Ruling D219 · Builds on
[impact-and-loss-types-draft-2026-12-25.md](impact-and-loss-types-draft-2026-12-25.md)

**Status: design. Nothing here is published on entries yet.** The first test failed, and the rule below is the answer to it.

## 1. The rule

1. **Every entry has an impact record**, landmark or feed. If nothing supports one, the record says `not-assessed`.
2. **Every record names its evidence level.** The strongest one available is shown first, and levels are never merged:

| Level | What it means | Source |
|---|---|---|
| `sourced` | A source says this happened | `cia.observed`, `compliance` and `losses`, each with a link |
| `rated` | A third party rated the harm in this incident | MIT AI Incident Tracker ratings (AIID entries) |
| `technical` | What the flaw could affect | CVSS vector |
| `typical` | What this kind of attack often leads to | The attack-type table; expert judgement |
| `not-assessed` | No basis | Stated openly, never left blank |

3. **Only `sourced` may be described as what happened.** The others are shown as potential or typical.
4. **Compliance is never inferred for an entry.** A law appears on an entry only when a source names it. "Laws to check" stays with the
   attack type.
5. **`typical` is not shown on an entry when its attack type is only a default**, because a wrong type gives a wrong profile.
6. **No total and no headline count may mix levels.**
7. **A level is published only after it passes section 4.** Its measured error is published with it.

## 2. What we can cover today

Entries that stand (16,132):

| Basis | Entries |
|---|---|
| Attack type with a loss profile | 10,448 |
| No loss profile, but a CVSS vector | 1,136 |
| Neither | 4,548 |

About 950 of the last group are AIID entries, most of which can use MIT ratings. 2,239 are OECD entries, which have the
weakest basis.

## 3. First robustness test: the attack-type table fails

**Against sourced losses.** Among the cases checked on 2026-12-25 (the new entries and INC-17591), those with a profile have 9 sourced
losses. The table predicts 1. It
missed business interruption after data theft five times. Another 10 losses are on cases with no profile. This is a small
sample of recent attacks.

**Against MIT's harm ratings.** 1,626 entries matched (1,729 of about 1,769 records fetched), 733 of them with a profile. A harm counts
when MIT rates it 3 or more out of 5. "Found" is the share of all such harms that the table covers. "Right" is how often a prediction was
correct, next to the share expected by chance.

| MIT harm | Table prediction | Found | Right | By chance |
|---|---|---|---|---|
| Privacy | Privacy liability | 46% | 10% | 9% |
| Privacy | Confidentiality | 35% | 35% | 9% |
| Financial | Fraud and extortion | 34% | 6% | 5% |
| Toxic content | Content and media liability | 64% | 10% | 8% |
| Child sexual exploitation | Child safety law | 9% | 12% | 8% |
| Unequal treatment | Equal treatment law | 12% | 32% | 2% |
| Physical | Third-party liability | 0% | 0% | 0% |

- **The loss predictions are close to chance.** Confidentiality and equal treatment do better.
- MIT's ratings come from a language model and do not measure losses directly, so this is a comparison, not ground truth.
- The biggest cause of misses is the attack type `other`, which has no profile.

**Against the 100 labelled landmark entries (U8).** The published attack type gives the same profile as the labelled one for 50. 32 have
no profile but should have one. The profiles that are shown overlap well: 81% of the losses shown also follow from the
labelled type.

These figures came from a one-off script. It is not in the repository yet, because MIT's records are not either; U12 adds it as a
repeatable test once U6 has merged.

## 4. Pass marks

Set before the next version is tested. Each level is tested on entries that were not used to design it.

| Check | Pass mark |
|---|---|
| Coverage | 100% of entries carry a level, including `not-assessed` |
| `sourced` | A second reader confirms at least 95% of a sample of 100 against the linked source |
| `rated` | Values equal MIT's records exactly; a sample of 50 is read by a person |
| `technical` | Equals the CVSS vector on every entry |
| `typical` | Right at least twice as often as chance for each loss type shown; types that fail are not shown |
| Wrong inputs | Changing or removing a source, vector or attack type changes the record or fails the build |
| Repeatability | Two builds give the same result; no model or network call in the build |

The new cases and the U8 sample have now been looked at, so they can be used for design but not for the final test. A fresh sample is
needed.

## 5. Next version

- Start from what was affected, not only from the attack type: an outage points to business interruption, exposed data to privacy
  liability and response costs.
- Add business interruption to data theft, and child-safety law to `deepfake` when the case involves minors.
- Use MIT's ratings for AIID entries first, because they are about the incident itself.
- Give the losses of attacks where AI was the tool their own rule.

## 6. What may be new, and what is not

- **Not new:** Coalition, an insurer, has sorted 1,677 AI incidents and 501 lawsuits into 22 loss types and matched them to insurance
  lines ([report](https://riskandinsurance.com/fraud-and-deepfakes-not-copyright-suits-drive-most-a-i-losses-reaching-businesses/)). MIT
  rates harm on AIID incidents.
- **Possibly new:** an open dataset where every entry shows its CIA, compliance and loss evidence, says how strong that evidence is, and
  publishes the measured error. Two searches on 2026-12-25 found no such dataset. That is not proof, so do not claim to be first
  before a proper review.
