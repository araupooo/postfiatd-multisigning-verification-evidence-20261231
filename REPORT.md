# Multi-signing verification in postfiatd — technical report

Pinned upstream commit: `0085a1ff885d6a446369cf73a4430f75af22be55`
(postfiatorg/postfiatd). All file:line citations below were read in the
GitHub blob view of that pinned tree.

## Layers

1. **STTx Signers layer** — `src/libxrpl/protocol/STTx.cpp:581`
   (`STTx::checkMultiSign`) validates the transaction's Signers array
   entries before quorum accounting; the adjacent batch variant is at
   `src/libxrpl/protocol/STTx.cpp:555` (`checkBatchMultiSign`).
2. **Transactor quorum walk** — `src/xrpld/app/tx/detail/Transactor.cpp:893`
   (`Transactor::checkMultiSign`) loads the account's signer list, walks
   the Signers array accumulating signer weights (`weightSum`), and
   compares the accumulated weight against the signer-list quorum.
   Signers not present in the signer list contribute no weight, and a
   signer appearing twice must not be counted twice.
3. **Signer-list creation validation** —
   `src/xrpld/app/tx/detail/SetSignerList.cpp:261`
   (`validateQuorumAndSignerEntries`) rejects signer lists whose quorum
   cannot be met by the sum of signer weights, entries with
   non-positive weight, duplicate signer accounts, and an account
   listing itself as its own signer. Operation determination
   (create / modify / delete) precedes validation in the same file.

## Model

`harness.py` is a stdlib-only behavioural model of the three layers:

- `validate_signer_list` — quorum positivity, non-empty list,
  self-signing, duplicates, weight positivity, and
  quorum-not-exceeding-total-weight, each with an explicit expected
  outcome (including quorum exactly equal to total weight, and quorum
  one above total weight).
- `quorum_walk` — weight accumulation with unknown signers contributing
  zero, duplicates counted once, and boundary cases one below quorum,
  exactly at quorum, and above quorum. Order independence is checked
  over all 24 permutations of a 4-signer array, and monotonicity
  (adding a signer never un-meets quorum) over all subsets.
- `canonical_order` — ascending account-id ordering, duplicate
  rejection, and identical output for every permutation.
- An exhaustive subset table for weights (1, 2, 3) at quorum 4.

## Evidence

- `logs/harness.log` — unedited harness output, including the full
  64-hex-char SHA-256 of the canonical results table.
- `logs/clean-copy.log` — rerun from a clean copy; byte-identical to
  `logs/harness.log` (checked with `cmp` in CI).
- `logs/tamper.log` — manifest check after deliberate tampering;
  verification must fail (abort) on the tampered copy.
- `MANIFEST.sha256` — SHA-256 of every tracked evidence file; verify
  with `sha256sum -c MANIFEST.sha256`.
- `verify_upstream.sh` — run via `bash verify_upstream.sh`; confirms
  the pinned commit exists in postfiatorg/postfiatd via the GitHub API.
- `.github/workflows/verify.yml` — reruns the harness, diffs against
  the committed log, checks the manifest, and runs the tamper-abort
  check on every push.
- `ci-evidence.md` — honest hosted-CI status.

## How to run

```sh
python3 harness.py
sha256sum -c MANIFEST.sha256
bash verify_upstream.sh
```

## Scope limits

The model covers validation and quorum arithmetic only. It does not
perform cryptographic signature verification, does not model reserve
or owner-count accounting, and does not reproduce upstream constants
that were not verified at the pinned commit.
