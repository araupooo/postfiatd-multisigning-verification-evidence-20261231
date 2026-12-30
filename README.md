# postfiatd multi-signing verification — model and evidence

Technical model of multi-signing verification in postfiatd at pinned
commit `0085a1ff885d6a446369cf73a4430f75af22be55`:
signer-list creation validation, the Transactor quorum walk over a
Signers array, and canonical signer ordering.

## Contents

- `REPORT.md` — layer-by-layer findings with file:line citations
  against the pinned commit.
- `harness.py` — stdlib-only runnable model with explicit expected
  outcomes, permutation and monotonicity checks, and an exhaustive
  subset table; prints a full SHA-256 of its results table.
- `logs/harness.log` — unedited harness output.
- `logs/clean-copy.log` — clean-copy rerun, byte-identical to
  `logs/harness.log`.
- `logs/clean-copy-check.log`, `logs/upstream-pin.log`,
  `logs/tamper.log` — byte-compare, pin, and tamper-abort transcripts.
- `MANIFEST.sha256` — SHA-256 manifest of the evidence files.
- `verify_upstream.sh` — pinned-commit check (run via bash).
- `ci-evidence.md` — hosted-CI status.
- `.github/workflows/` — evidence generation and verification
  workflows (harness rerun, manifest check, tamper-abort).

## Run

```sh
python3 harness.py
sha256sum -c MANIFEST.sha256
bash verify_upstream.sh
```
