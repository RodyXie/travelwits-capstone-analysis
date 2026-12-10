# TravelWits Capstone Analysis — Rody

English-language analysis code for the CMU / TravelWits support process and knowledge base assessment. Branch: `feature/rody-analysis`.

This edition is based on the **37 original Python scripts** supplied by Rody. It replaces the earlier reconstructed workflow as the primary reproduction path. The earlier normalized-CSV utilities remain available as optional examples, not as evidence of the historical calculations.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `src/travelwits_analysis/historical/phase1.py` | Original export cleaning, descriptive statistics, themes and identifier linkage |
| `historical/linkage.py` | Phase 2 conversation-level escalation evidence audit |
| `historical/corpus.py` | Full-corpus task screening, evidence extraction, nine lexical rubric signals and top-five retrieval |
| `historical/retrieval.py` | Original weighted Jira-to-KB top-seven census retrieval |
| `historical/gaps.py` | Reviewed Jira/KB mappings, gap counts and current vs. historical findings |
| `historical/operations.py` | Supplemental operational metrics from the peer-reviewed workbook |
| `historical/priority.py` | Repair queue and original priority scoring |
| `historical/cli.py` | English command-line interface |
| `scripts/stage_originals.py` | Verified, private staging of all 37 source files and available review inputs |
| `scripts/replay_originals.py` | Isolated replay of original analytical scripts, including private manual review rules |
| `src/travelwits_analysis/{io,exploration,linking,process,kb,visualization,cli}.py` | Earlier generic normalized-CSV utilities; not the original reproduction pipeline |
| `docs/SOURCE_INVENTORY.md` | Disposition of every original script |
| `docs/SOURCE_MANIFEST.json` | SHA-256 checksums of the exact supplied source archive |
| `docs/REPRODUCTION_GUIDE.md` | Input dependencies, sequence and limitations |
| `tests/` | Synthetic unit and integration tests |
| `private/`, `outputs/`, `data/` | Local-only source material, data and generated results; not tracked |

## Setup

Python 3.10 or later. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
travelwits-original --help
```

## Original-export workflow

Use the approved original JSONL files, not converted CSVs. Keep the original dataset untouched and stage the historical files in an ignored, separate workspace:

```bash
python scripts/stage_originals.py \
  --archive "$HOME/Desktop/travelwits_original_source.zip" \
  --dataset "$HOME/Documents/2026 Fall/Capstone/dataset"
```

The staging script validates all source checksums and creates `private/replay/`. It prints any missing manual review inputs. Then run the English computational stages:

```bash
W=private/replay
travelwits-original phase1 --dataset "$W" --out "$W/english/phase1"
travelwits-original linkage --dataset "$W" --out "$W/english/linkage"
travelwits-original corpus --dataset "$W" \
  --scene-overrides "$W/local_config/scene_overrides.json" \
  --out "$W/english/corpus"
travelwits-original census --dataset "$W" \
  --packets "$W/outputs/kb_jira_census_20261122/data/jira_review_packets.json" \
  --out "$W/english/census"
```

For the manual decision and final integration steps, run the preserved historical scripts in the private workspace. This requires the original review TSVs, scene design and peer-workbook extraction; code alone cannot recreate those analyst judgments:

```bash
python scripts/replay_originals.py census
python scripts/replay_originals.py integration
```

The English aggregation, operations and priority modules can then independently recompute numerical summaries from those final reviewed files. See the [reproduction guide](docs/REPRODUCTION_GUIDE.md) for full commands and the [source inventory](docs/SOURCE_INVENTORY.md) for the report and visualization scripts retained privately.

## Validation status

- 13 synthetic automated tests pass.
- Phase 1 numeric CSV tables and manifest, Phase 2 core linkage results, and the weighted Jira census candidate rankings were checked against the actual original scripts on synthetic data.
- Full-corpus CSV tables and counts matched in a same-process synthetic comparison; historical vocabulary tie order can differ across Python hash seeds.
- Production exports and several analyst-review inputs were not supplied in the source-code archive. Final report totals and original report layouts have **not** been independently reproduced here.

## Confidentiality

Keep the repository private. Do not commit client exports, case identifiers, hardcoded review notes, evidence excerpts, workbook extracts, final report documents, credentials or derived case-level outputs. Even de-identified records may be confidential. Original source files that embed client-specific decisions remain in the ignored private workspace rather than the shared Git history. Review organizational and client permissions before sharing any code or results. No remote changes are made by the staging or replay scripts.
