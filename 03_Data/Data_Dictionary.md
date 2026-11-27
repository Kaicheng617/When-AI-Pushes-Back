# Data dictionary

## paired_questionnaire.csv

One row per main-study participant (32). Public record IDs U01–U32 are new labels; records were reordered. No original identifier mapping is released.

| Field | Definition |
|---|---|
| record_id | Public pseudonymous row identifier |
| group | G1–G4; see counterbalancing.csv |
| S_Q1–S_Q27 | Original Supportive Correction ratings, integer 1–7 |
| C_Q1–C_Q27 | Original Explicit Challenge ratings, integer 1–7 |
| Q28 | Perceived revision helpfulness: 1=S, 2=C |
| Q29 | Comparative thinking and time demands: 1=S, 2=C |
| Q30 | Comparative decision autonomy: 1=S, 2=C |
| Q31 | Overall preference for similar future tasks: 1=S, 2=C |
| Q32 | Perceived difference between styles: 1=No, 2=Yes (8 and 24 responses respectively) |

An equal response was offered for Q28–Q31 but never observed; its original numerical code is not reconstructed. Q1–Q3 are immediate post-round ratings. Q4–Q27 are condition-specific ratings collected after both rounds. All 32 paired records are retained, including both Q26 ties. S/C columns were already condition-aligned in the source and have not been exchanged or recoded. High scores denote more of the named experience, not necessarily a positive outcome.

## pilot_trials.csv

One row per pilot task (20 trials from ten participants). `pilot_id` links the two tasks within a pilot participant; `round` is actual order (1 or 2); `task` is A or B; `ai_assistance` is None; `completion_seconds` is elapsed seconds; `requirements_met` and `requirements_total` are counts; `difficulty_1_to_7` is the recorded difficulty rating.

## background_aggregates.csv

Aggregated observed responses only, without linkage to participant rows. `variable` is the background question; `category` is the recorded response translated where necessary; `count` is the frequency. Numeric planning-experience responses are retained as observed values, without reconstructing unverified answer-option labels.
