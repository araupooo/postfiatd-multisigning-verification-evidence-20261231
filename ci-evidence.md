# Hosted CI status

Workflows:

- `.github/workflows/evidence.yml` (`generate-evidence`, manual dispatch):
  runs `harness.py`, captures `logs/harness.log`, reruns from a clean
  copy and byte-compares with `cmp`, verifies the upstream pin via
  `bash verify_upstream.sh`, generates `MANIFEST.sha256`, runs a
  tamper-abort check, and commits the generated logs and manifest.
- `.github/workflows/verify.yml` (`verify-evidence`, on push): reruns
  the harness and byte-compares against the committed log, checks
  `MANIFEST.sha256` with `sha256sum -c`, runs the tamper-abort check,
  and verifies the upstream pin.

Status at the time this file was first committed: the workflows exist
in the repository; hosted run results are visible under the
repository's Actions tab. No hosted run is claimed here beyond what
the Actions tab shows. The committed `logs/` files and
`MANIFEST.sha256`, when present, are the output of the
`generate-evidence` workflow run that produced them.
