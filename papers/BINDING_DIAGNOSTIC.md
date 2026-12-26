# Reading the authority rule · post-pilot diagnostic

**19 December 2026, 21:06 UTC.** The new local results are already known. The paid reader missed 133 of 289 unmarked conflicts with unseen layouts and 151 with familiar layouts at seed 11. This diagnostic is recorded after those results and before evaluating the edits below. It tests a possible mechanism for the errors. It cannot supply new independent test evidence or alter any pilot result.

## Fixed comparison

Use every primary test notice tagged `binding`, both hard and familiar, with the existing local cheap, bigram and paid readers at each of the three saved seeds. Score the original text and two edited versions. Do not refit any parameters, select cases by success, run workflows with modified assignments, or change the stopping rule.

1. Exchange the two source names in the authority sentence only, including repeated mentions. Preserve the two report sentences exactly. Since the claims conflict, the correct label flips. A reader that follows the authority rule should be correct on both versions.
2. Exchange the two names everywhere. The source identities change consistently and the label stays fixed. A reader that relies on the relation should preserve its answer.

Decode both edited notices with the independent text checker. Require original scores to match the sealed readings. Report the number of changed decisions, both correct, both wrong, unchanged feature vectors and mean absolute probability change. Report how often the two edits together give the expected answers. A label switch can be accidental. In clauses mentioning a source more than once, an authority edit can change unigram counts. Separate the subset preserving bag counts. These are notice-level results with repeated models and related examples. A flipped bit could violate the workflow's constraints, so no claim about downstream accuracy or calibration follows from these edits.

## Interpretation

Generalization to new surface forms and binding a source to a status are distinct tasks. The matched lexical evidence can show a reader's insensitivity to a decisive edit. Even a correct reaction on this diagnostic cannot demonstrate robust general reasoning. Revisit the test with independently authored notices and a new locked split before making wider claims.
