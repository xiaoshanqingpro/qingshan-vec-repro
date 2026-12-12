# Release scope

| Included files | Purpose |
| --- | --- |
| `README.md`, `requirements.txt`, `.gitignore` | Installation, data sources, pinned direct dependencies and a file allowlist |
| `docs/SOURCE_MANIFEST.md`, `docs/RELEASE_AUDIT.md` | Methods and release scope |
| `src/run.py` | Local input checks, task dispatch and H5AD output |
| `src/nov01_heart.py`, `src/nov17_t1.py`, `src/nov17_embryo.py`, `src/nov17_t3.py` | Four selected forecasts |
| `tests/smoke_test.py` | Independent synthetic inputs and command-line checks |

## Exclusions

- Training data, validation answers, test targets, predictions, derived references and weights.
- The panel files and index supplied by the organisers, distribution archives, third-party evaluators, community tools and compatibility shims.
- Earlier baselines, unselected candidates, scoring wrappers, experiment logs, submission reports and account records.
- Word report originals, form attachments, browser automation, session exports, prompts, credentials, local configuration, private paths and prior Git history.

## Local verification

The smoke test ran all four forecasts twice on generated sparse inputs and read back the output matrices. The same fixtures were also compared locally against the selected functions from the archived harnesses. Expression values matched for every entry. Three-dimensional coordinates matched for the three spatial entries. The harness comparison requires private archives and is separate from the self-contained smoke test.

The checks concern synthetic inputs. They do not establish identical output file hashes on competition data or reproduce the organisers’ evaluation.
