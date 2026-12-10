# Client data and source confidentiality

The repository is intended to be private. Customer records, even de-identified ones, may remain confidential. Original source scripts contain hardcoded ticket IDs, article IDs, case notes and report content; do not add the original source ZIP or staged scripts to Git. The staging script verifies the original source archive and copies it only to `private/`, which is ignored by Git. Source checksums and filenames are tracked; confidential source literals are not intentionally transferred into the shareable historical code.

Place all client data, manual review decisions, generated evidence and intermediate reports in `private/`, `data/` or `outputs/`. Do not override `.gitignore` with `git add -f`. Do not publish any code or derived aggregate externally without client authorization. Review `git status --short` and the staged diff before committing. Ignore rules are not a substitute for a manual confidentiality and secrets review.

The synthetic tests contain fictional records only. The local analysis modules make no network calls. Staging does not modify the original dataset; replay writes only to its staged copy.
