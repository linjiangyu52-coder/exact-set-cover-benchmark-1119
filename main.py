#!/usr/bin/env python3
"""Exact minimum set cover, U <= 40 elements, M <= 64 subsets, T <= 64 cases.

Input:  T, then per case "U M" and M lines "k e1 ... ek".
Output: one integer per case -- the smallest number of subsets whose union
is {0..U-1}, or -1 if some element is in no subset.

Angle: reduce, split, then search.  Dominated subsets are dropped and
elements covered by exactly one subset force that subset in (essential-set
propagation, repeated).  What remains is split into connected components of
the element/subset incidence graph and each component is solved on its own,
so independent subproblems never multiply each other's search trees.  Inside
a component a depth-first branch and bound runs with

  * an upper bound from several greedy passes (plain, cost-per-new-element
    with randomised tie-breaking, and a redundancy-removal polish),
  * a lower bound that is the max of a maximal incompatible-element packing
    and a fractional packing bound from greedily raised dual weights,
  * branching on the uncovered element with the fewest covering subsets,
    trying the subsets that cover the most still-uncovered elements first,
  * a memo table keyed by the uncovered mask.

Standard library only, no network, deterministic.
"""

import random
import sys

sys.setrecursionlimit(10000)

INF = 10 ** 9


def greedy(uncovered, masks, rng=None):
    """One greedy cover; returns (count, chosen_indices)."""
    rest = uncovered
    chosen = []
    while rest:
        best_gain = 0
        candidates = []
        for idx, mask in enumerate(masks):
            gain = (mask & rest).bit_count()
            if gain > best_gain:
                best_gain = gain
                candidates = [idx]
            elif gain == best_gain and gain:
                candidates.append(idx)
        if not best_gain:
            return INF, []
        pick = rng.choice(candidates) if rng is not None else candidates[0]
        chosen.append(pick)
        rest &= ~masks[pick]
    return len(chosen), chosen


def polish(uncovered, masks, chosen):
    """Drop redundant subsets from a cover, largest overlap first."""
    chosen = list(chosen)
    improved = True
    while improved:
        improved = False
        for pos in range(len(chosen)):
            rest = uncovered
            for other_pos, idx in enumerate(chosen):
                if other_pos != pos:
                    rest &= ~masks[idx]
            if rest == 0:
                del chosen[pos]
                improved = True
                break
    return len(chosen)


def upper_bound(uncovered, masks):
    best, chosen = greedy(uncovered, masks)
    best = min(best, polish(uncovered, masks, chosen))
    rng = random.Random(0x5EED + uncovered.bit_count() * 131 + len(masks))
    for _ in range(24):
        count, chosen = greedy(uncovered, masks, rng)
        if count < best:
            best = min(best, polish(uncovered, masks, chosen))
    return best


def packing_bound(uncovered, elem_sets, masks):
    """Maximal set of elements pairwise sharing no subset: each needs its
    own subset in any cover."""
    blocked = 0
    bound = 0
    rest = uncovered
    while rest:
        low = rest & -rest
        elem = low.bit_length() - 1
        rest &= ~low
        if blocked & low:
            continue
        bound += 1
        for idx in elem_sets[elem]:
            blocked |= masks[idx]
        rest &= ~blocked
    return bound


def fractional_bound(uncovered, elem_sets, masks, width):
    """Dual-feasible weights: raise element weights greedily while keeping
    every subset's total weight <= 1; the weight sum bounds any cover."""
    slack = [1.0] * len(masks)
    total = 0.0
    rest = uncovered
    elems = []
    while rest:
        low = rest & -rest
        elems.append(low.bit_length() - 1)
        rest &= ~low
    elems.sort(key=lambda e: len(elem_sets[e]))
    for elem in elems:
        room = min(slack[idx] for idx in elem_sets[elem])
        if room > 1e-12:
            total += room
            for idx in elem_sets[elem]:
                slack[idx] -= room
    return total


def solve_component(uncovered, masks, elem_sets, width):
    """Exact optimum for one connected component."""
    best = [upper_bound(uncovered, masks)]
    lower = max(
        packing_bound(uncovered, elem_sets, masks),
        int(fractional_bound(uncovered, elem_sets, masks, width) + 1e-9),
    )
    if lower >= best[0]:
        return best[0]
    memo = {}

    def search(rest, chosen):
        if rest == 0:
            if chosen < best[0]:
                best[0] = chosen
            return
        if chosen + 1 >= best[0]:
            return
        seen_at = memo.get(rest)
        if seen_at is not None and seen_at <= chosen:
            return
        memo[rest] = chosen
        bound = packing_bound(rest, elem_sets, masks)
        if chosen + bound >= best[0]:
            return
        # Branch on the scarcest uncovered element.
        options = None
        scan = rest
        while scan:
            low = scan & -scan
            elem = low.bit_length() - 1
            scan &= ~low
            covering = elem_sets[elem]
            if options is None or len(covering) < len(options):
                options = covering
                if len(covering) <= 2:
                    break
        ordered = sorted(
            options, key=lambda i: -(masks[i] & rest).bit_count()
        )
        for idx in ordered:
            search(rest & ~masks[idx], chosen + 1)

    search(uncovered, 0)
    return best[0]


def solve_one(universe_size, raw_masks):
    full = (1 << universe_size) - 1
    if full == 0:
        return 0
    masks = []
    seen = set()
    for mask in raw_masks:
        mask &= full
        if mask and mask not in seen:
            seen.add(mask)
            masks.append(mask)
    union = 0
    for mask in masks:
        union |= mask
    if union != full:
        return -1

    # Dominance: a subset of another subset is never needed.
    masks.sort(key=lambda m: -m.bit_count())
    kept = []
    for mask in masks:
        if not any(mask | other == other for other in kept):
            kept.append(mask)
    masks = kept

    forced = 0
    uncovered = full
    # Essential-set propagation: an uncovered element in exactly one subset
    # forces that subset; repeat until no such element remains.
    while True:
        freq = {}
        owner = {}
        for idx, mask in enumerate(masks):
            rest = mask & uncovered
            while rest:
                low = rest & -rest
                elem = low.bit_length() - 1
                freq[elem] = freq.get(elem, 0) + 1
                owner[elem] = idx
                rest &= ~low
        forced_now = [
            owner[elem] for elem, count in freq.items() if count == 1
        ]
        if not forced_now:
            break
        progressed = False
        for idx in set(forced_now):
            if masks[idx] & uncovered:
                forced += 1
                uncovered &= ~masks[idx]
                progressed = True
        if not progressed or uncovered == 0:
            break
    if uncovered == 0:
        return forced

    live = [mask & uncovered for mask in masks if mask & uncovered]
    # Re-apply dominance on the reduced masks.
    live = sorted(set(live), key=lambda m: -m.bit_count())
    kept = []
    for mask in live:
        if not any(mask | other == other for other in kept):
            kept.append(mask)
    live = kept

    elem_sets = [[] for _ in range(universe_size)]
    for idx, mask in enumerate(live):
        rest = mask
        while rest:
            low = rest & -rest
            elem_sets[low.bit_length() - 1].append(idx)
            rest &= ~low

    # Split into connected components (elements linked by a shared subset).
    total = forced
    remaining = uncovered
    while remaining:
        seed = remaining & -remaining
        component = seed
        frontier = seed
        while frontier:
            low = frontier & -frontier
            elem = low.bit_length() - 1
            frontier &= ~low
            for idx in elem_sets[elem]:
                new = live[idx] & remaining & ~component
                component |= live[idx] & remaining
                frontier |= new
        comp_masks = []
        comp_elem_sets = [[] for _ in range(universe_size)]
        for mask in live:
            piece = mask & component
            if piece:
                comp_elem_sets_idx = len(comp_masks)
                comp_masks.append(piece)
                rest = piece
                while rest:
                    low = rest & -rest
                    comp_elem_sets[low.bit_length() - 1].append(
                        comp_elem_sets_idx
                    )
                    rest &= ~low
        total += solve_component(
            component, comp_masks, comp_elem_sets, universe_size
        )
        remaining &= ~component
    return total


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    pos = 0
    cases = data[pos]
    pos += 1
    answers = []
    for _ in range(cases):
        if pos >= len(data):
            break
        universe_size, subset_count = data[pos], data[pos + 1]
        pos += 2
        masks = []
        for _ in range(subset_count):
            size = data[pos]
            pos += 1
            mask = 0
            for _ in range(size):
                mask |= 1 << data[pos]
                pos += 1
            masks.append(mask)
        answers.append(str(solve_one(universe_size, masks)))
    sys.stdout.write("\n".join(answers) + ("\n" if answers else ""))


if __name__ == "__main__":
    main()
