# Standardized system-output audit

16 cases (14 substantive, 2 boundary-only), two conditions, three generations each: 96 outputs. Original configuration: Qwen `qwen3.8-max-2026-09-02`, temperature 0.2, thinking disabled, system v0.3.0.

| File | Contents |
|---|---|
| `Test_Inputs_English.csv` | Standardized test stimuli, English translations |
| `Responses_English.csv` | Condensed English renderings of generated AI responses |
| `source_output_hashes.csv` | SHA-256 of original response strings |
| `generation_metadata.csv` | Recorded model and generation metrics |
| `case_rubric.csv`, `information_units.csv`, `scoring_guide.csv` | Audit criteria |
| `consensus_generation_scores.csv`, `consensus_information_units.csv` | Numerical joint ratings |
| `paired_case_contributions.csv`, `audit_case_statistics.csv` | Case-level paired statistics |

Scores refer to the original Chinese outputs. Replicates are averaged by case and condition. Bootstrap: 25,000 paired case resamples, seed 20271125. Inference: exact two-sided case-level sign-flip tests.

Recorded boundary-response scores are retained. The written exact-response criterion and its recorded application differ: all 12 boundary outputs received full credit despite containing additional explanation. This metric represents the archived joint ratings, not verified exact-text compliance.
