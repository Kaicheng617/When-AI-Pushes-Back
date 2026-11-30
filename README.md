# When AI Pushes Back: Corrective Feedback Framing and Divergent User Judgments in Human–AI Collaborative Planning

Supplementary research materials for the CSCWD 2027 submission.

## Contents

| Directory | Contents |
|---|---|
| `01_Study_Materials` | Study protocol, Task A/B, 24 task constraints, counterbalancing and feedback prompts |
| `02_Questionnaire` | Background questionnaire and Q1–Q32, with English item wording |
| `03_Data` | De-identified main-study paired responses (32 participants), pilot observations (10 participants, 20 trials), background aggregates and data dictionary |
| `04_Statistical_Results` | Archived aggregate analyses and supplementary statistical tables |
| `05_System_Audit` | 16 standardized test inputs, 96 AI response renderings, consensus scores, rubric, metadata and case-level statistics |
| `06_Reproduction` | Analysis code, dependencies, recomputed statistics and manuscript table data |
| `07_Experimental_System` | English release of the experimental application's source, interface, task materials and automated tests |

## Data and analysis

S denotes Supportive Correction (1); C denotes Explicit Challenge (2). Four counterbalanced sequences contain eight participants each. Q1–Q27 are paired ratings on a 1–7 scale; Q28–Q31 are comparative choices; Q32 indicates perceived framing difference (1 = No, 2 = Yes). No equality response was recorded for Q28–Q31. Q1–Q3 were administered after each round; Q4–Q27 after both rounds, for each condition separately. The source response columns were already condition-aligned.

Paired differences are S minus C. Exact two-sided sign tests exclude item-level ties; descriptive statistics retain all participants. Reported p values are unadjusted. The paired bootstrap uses 25,000 resamples, seed 20271124 for participant ratings and seed 20271125 for audit cases. Audit replicates are averaged within case and condition before inference.

Public record identifiers are newly assigned and rows reordered. Original participant identifiers, identifier mappings, interview material, participant interaction logs, recordings and API credentials are not distributed. Task materials, prompts, software and audit response renderings are provided in English; original interactions were conducted in Chinese. Audit scores refer to the original generated responses, not the English renderings.

## Reproduction

Python 3.10 or later:

```sh
python -m pip install -r 06_Reproduction/requirements.txt
python 06_Reproduction/reproduce.py
```

Outputs are written to `06_Reproduction/recomputed/`. These recomputed outputs are the numerical reference for the revised manuscript, including bootstrap intervals generated from the public row order. The earlier aggregate analyses in `04_Statistical_Results` are retained as an archive; their original-order bootstrap endpoints may differ slightly. See `06_Reproduction/OUTPUT_INDEX.md` for the result-to-file mapping.

Manuscript evidence is mapped to Figure 1(II) (pilot testing and system validation), Table I (paired ratings), Table II (comparative judgments), and Table III(I)–(IV) (effort, autonomy, reuse versus preference, and correspondence with overall preference). Extended sequence and sensitivity analyses remain available in the recomputed outputs.

## Experimental system

```sh
cd 07_Experimental_System
python run.py
```

Open `http://127.0.0.1:8765`. The distributed system starts in offline demo mode. See its README for live model configuration and automated tests. The release is an English translation of the experimental software and does not include participant sessions.

`MANIFEST.csv` lists distributed files, byte lengths and SHA-256 checksums.
