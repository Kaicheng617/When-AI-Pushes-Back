# Recomputed output index

All paths below are relative to `06_Reproduction/recomputed/`. The Table III filenames retain their original letter suffixes for compatibility with the analysis script; the evidence column gives the current manuscript panel numbers.

| Output | Evidence |
|---|---|
| `paper_tables/figure_1_II_task_and_pilot.csv` | Figure 1(II): task configuration and pilot means |
| `paper_tables/figure_1_II_system_validation.csv` | Figure 1(II): four case-level system-validation metrics; accuracy and completeness are proportions (multiply by 100 for percentages) |
| `paper_tables/table_I_ratings.csv` | Q1–Q27, means, paired differences, direction counts, public-order bootstrap CIs, exact sign tests and paired t-test sensitivity |
| `paper_tables/table_II_comparisons.csv`, `paper_tables/table_II_Q32.csv` | Q28–Q32 comparative judgments |
| `paper_tables/table_III_C_effort.csv` | Table III(I): Q3/Q20/Q21 rating direction by Q29 comparative demand |
| `paper_tables/table_III_D_autonomy.csv` | Table III(II): Q16 autonomy direction among participants with higher Q18/Q19 under C |
| `paper_tables/table_III_A_preference.csv` | Table III(III): Q26 reuse direction by Q31 overall preference |
| `paper_tables/table_III_B_agreement.csv` | Table III(IV): agreement with Q31 for Q26 and Q28; rows are Q26 agreement and columns are Q28 agreement |
| `preference_magnitude_summary.csv`, `reuse_difference_magnitude.csv` | Counts for opposite directions (22/32), one-point differences (19/22), S=7/C=6 with overall C (14/22), and revision helpfulness C (18/20) |
| `participant_patterns.csv`, `agreement.csv` | Participant-level patterns, exact proportion intervals, exact McNemar tests and tie-excluded sensitivity |
| `autonomy_joint_counts.csv` | Full Q18/Q19 direction by Q16 direction |
| `task_order_interactions.csv`, `hc3_full_coefficients.csv` | Eleven exploratory interaction models and all coefficient estimates |
| `group_strata.csv`, `Q32_strata.csv` | Descriptive subgroup counts |
| `pilot_summary.csv`, `pilot_paired_descriptives.csv` | Pilot descriptive statistics and within-participant task differences |
| `audit_case_statistics.csv` | Case-level audit statistics, bootstrap intervals and exact sign-flip tests |
| `ratings.csv`, `comparisons.csv`, `difference_frequencies.csv`, `figure3a_joint_counts.csv`, `figure3b_joint_counts.csv` | Detailed statistical results and additional joint distributions |

For Table I, use the values in `paper_tables/table_I_ratings.csv` or the identical `ratings.csv`. Both use the public row order. The files under `04_Statistical_Results` retain the earlier analytical archive. The reproduction script checks archived statistics that are invariant to row permutation; bootstrap endpoints are recomputed rather than copied.
