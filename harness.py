#!/usr/bin/env python3
"""Stdlib-only model of postfiatd multi-signing verification layers.

Layers modelled (see REPORT.md for pinned-commit citations):
 1. Signer-list creation validation (quorum, weights, duplicates, self-signing).
 2. Transactor quorum walk over a Signers array (weight accumulation).
 3. Canonical signer ordering (account-id sort, duplicate rejection).
This is a behavioural model, not a copy of upstream code.
"""
import hashlib
import itertools
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
RESULTS = []


def record(name, got, want):
    ok = got == want
    RESULTS.append((name, got, want, ok))
    print(f"{'PASS' if ok else 'FAIL'} {name} got={got!r} want={want!r}")
    return ok


def validate_signer_list(account, quorum, entries):
    """entries: list of (signer_account, weight). Returns error string or 'ok'."""
    if quorum <= 0:
        return "quorum_not_positive"
    if not entries:
        return "empty_signer_list"
    seen = set()
    total = 0
    for signer, weight in entries:
        if signer == account:
            return "self_signing"
        if signer in seen:
            return "duplicate_signer"
        if weight <= 0:
            return "weight_not_positive"
        seen.add(signer)
        total += weight
    if quorum > total:
        return "quorum_exceeds_total_weight"
    return "ok"


def quorum_walk(quorum, signer_list, signers_array):
    """signer_list: dict account->weight. signers_array: list of accounts that
    actually signed. Returns (met, accumulated_weight, counted_signers).
    Unknown signers contribute zero; duplicates count once."""
    seen = set()
    weight_sum = 0
    counted = 0
    for signer in signers_array:
        if signer in seen:
            continue
        seen.add(signer)
        w = signer_list.get(signer, 0)
        if w:
            weight_sum += w
            counted += 1
    return (weight_sum >= quorum, weight_sum, counted)


def canonical_order(signers_array):
    """Canonical order is ascending account id; duplicates are rejected."""
    if len(set(signers_array)) != len(signers_array):
        return None
    return sorted(signers_array)


def main():
    print(f"pinned_commit={PIN}")
    # --- signer-list validation: explicit expected outcomes ---
    cases = [
        ("valid_2of3", ("rAcct", 2, [("rA", 1), ("rB", 1), ("rC", 1)]), "ok"),
        ("valid_weighted", ("rAcct", 3, [("rA", 2), ("rB", 2)]), "ok"),
        ("quorum_zero", ("rAcct", 0, [("rA", 1)]), "quorum_not_positive"),
        ("quorum_negative", ("rAcct", -1, [("rA", 1)]), "quorum_not_positive"),
        ("empty_list", ("rAcct", 1, []), "empty_signer_list"),
        ("self_signing", ("rAcct", 1, [("rAcct", 1)]), "self_signing"),
        ("duplicate", ("rAcct", 1, [("rA", 1), ("rA", 1)]), "duplicate_signer"),
        ("weight_zero", ("rAcct", 1, [("rA", 0)]), "weight_not_positive"),
        ("weight_negative", ("rAcct", 1, [("rA", -2)]), "weight_not_positive"),
        ("quorum_too_high", ("rAcct", 5, [("rA", 2), ("rB", 2)]), "quorum_exceeds_total_weight"),
        ("quorum_equals_total", ("rAcct", 4, [("rA", 2), ("rB", 2)]), "ok"),
        ("quorum_one_below_total", ("rAcct", 3, [("rA", 2), ("rB", 2)]), "ok"),
        ("single_signer", ("rAcct", 1, [("rA", 1)]), "ok"),
        ("large_weights", ("rAcct", 1000, [("rA", 600), ("rB", 400)]), "ok"),
        ("large_weights_short", ("rAcct", 1001, [("rA", 600), ("rB", 400)]), "quorum_exceeds_total_weight"),
    ]
    for name, args, want in cases:
        record("validate_" + name, validate_signer_list(*args), want)

    # --- quorum walk: boundary cases ---
    sl = {"rA": 2, "rB": 2, "rC": 1}
    walk_cases = [
        ("none_signed", (3, sl, []), (False, 0, 0)),
        ("one_below_quorum", (3, sl, ["rA"]), (False, 2, 1)),
        ("exactly_quorum", (3, sl, ["rA", "rC"]), (True, 3, 2)),
        ("above_quorum", (3, sl, ["rA", "rB"]), (True, 4, 2)),
        ("all_signed", (5, sl, ["rA", "rB", "rC"]), (True, 5, 3)),
        ("unknown_signer_zero", (1, sl, ["rUnknown"]), (False, 0, 0)),
        ("duplicate_counts_once", (3, sl, ["rA", "rA"]), (False, 2, 1)),
        ("duplicate_plus_other", (3, sl, ["rA", "rA", "rC"]), (True, 3, 2)),
        ("quorum_one", (1, sl, ["rC"]), (True, 1, 1)),
    ]
    for name, args, want in walk_cases:
        record("walk_" + name, quorum_walk(*args), want)

    # --- order independence over all permutations of a 4-signer array ---
    sl4 = {"rA": 1, "rB": 2, "rC": 3, "rD": 4}
    base = quorum_walk(6, sl4, ["rA", "rB", "rC", "rD"])
    perm_ok = all(quorum_walk(6, sl4, list(p)) == base
                  for p in itertools.permutations(sl4))
    record("walk_order_independent_24_permutations", perm_ok, True)
    record("walk_base_6_of_10", base, (True, 10, 4))

    # --- monotonicity: adding a signer never un-meets quorum ---
    mono = True
    for r in range(5):
        for subset in itertools.combinations(sl4, r):
            met, _, _ = quorum_walk(6, sl4, list(subset))
            for extra in sl4:
                if extra not in subset:
                    met2, _, _ = quorum_walk(6, sl4, list(subset) + [extra])
                    if met and not met2:
                        mono = False
    record("walk_monotonic_in_signers", mono, True)

    # --- canonical ordering ---
    record("canonical_sorted", canonical_order(["rC", "rA", "rB"]), ["rA", "rB", "rC"])
    record("canonical_already_sorted", canonical_order(["rA", "rB"]), ["rA", "rB"])
    record("canonical_duplicate_rejected", canonical_order(["rA", "rA"]), None)
    record("canonical_empty", canonical_order([]), [])
    canon_perm = all(canonical_order(list(p)) == ["rA", "rB", "rC", "rD"]
                     for p in itertools.permutations(sl4))
    record("canonical_all_permutations_same", canon_perm, True)

    # --- exhaustive subset table for weights 1,2,3 quorum 4 ---
    sl3 = {"rA": 1, "rB": 2, "rC": 3}
    expected = {
        (): False, ("rA",): False, ("rB",): False, ("rC",): False,
        ("rA", "rB"): False, ("rA", "rC"): True, ("rB", "rC"): True,
        ("rA", "rB", "rC"): True,
    }
    for subset, want in sorted(expected.items()):
        met, wsum, _ = quorum_walk(4, sl3, list(subset))
        record(f"subset_{'_'.join(subset) or 'empty'}_weight{wsum}", met, want)

    failed = [r for r in RESULTS if not r[3]]
    print(f"cases={len(RESULTS)} passed={len(RESULTS) - len(failed)} failed={len(failed)}")
    digest = hashlib.sha256(
        "\n".join(f"{n}={g!r}" for n, g, _, _ in RESULTS).encode()).hexdigest()
    print(f"results_sha256={digest}")
    if failed:
        print("HARNESS FAILED")
        return 1
    print("HARNESS OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
