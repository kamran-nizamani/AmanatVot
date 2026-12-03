#!/usr/bin/env python3
"""
Experiment 2: Timing-Correlation Privacy Leakage Evaluation.
Compares voter-to-ballot linkage success rate of a passive timing observer across:
  A. Conventional face-authenticated voting baseline (direct voter_id/timestamp linkage)
  B. Blind-signed anonymous credentials WITHOUT batching (exact submission timestamps)
  C. AmanatVote blind-signed credentials WITH configurable batching (B=5, B=10, B=20)
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np


def simulate_timing_attack(n_voters: int = 200, trials: int = 20, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)

    # A: Baseline face-login stores voter_id directly with ballot -> 100% linkage
    baseline_a_linkage = 1.0

    # B: Unbatched blind credentials: voter submits ballot ~U(1.5, 4.5)s after issuance.
    # Nearest-neighbor timestamp matching adversary links issuance_t[i] -> ballot_t[j].
    b_rates = []
    for _ in range(trials):
        arrivals = np.cumsum(rng.exponential(scale=8.0, size=n_voters))  # campus traffic: 1 voter / 8s
        delays = rng.uniform(1.5, 4.5, size=n_voters)
        ballot_times = arrivals + delays
        # Adversary matches each ballot timestamp to closest preceding issuance timestamp
        correct = 0
        used = set()
        for true_i, bt in enumerate(ballot_times):
            candidates = [i for i in range(n_voters) if arrivals[i] <= bt and i not in used]
            if not candidates:
                continue
            guess_i = min(candidates, key=lambda i: bt - arrivals[i])
            used.add(guess_i)
            if guess_i == true_i:
                correct += 1
        b_rates.append(correct / n_voters)

    # C: Batched & shuffled blind credentials for batch sizes B in [5, 10, 20]
    c_results = {}
    for batch_size in (5, 10, 20):
        rates = []
        for _ in range(trials):
            arrivals = np.cumsum(rng.exponential(scale=8.0, size=n_voters))
            delays = rng.uniform(1.5, 4.5, size=n_voters)
            ballot_times = arrivals + delays
            order = np.argsort(ballot_times)
            correct = 0
            for start in range(0, n_voters, batch_size):
                batch_voters = order[start:start + batch_size].tolist()
                shuffled_ballots = batch_voters.copy()
                rng.shuffle(shuffled_ballots)
                # Adversary knows batch membership at best -> random guess within batch
                guesses = batch_voters.copy()
                rng.shuffle(guesses)
                for true_v, guess_v in zip(shuffled_ballots, guesses):
                    if true_v == guess_v:
                        correct += 1
            rates.append(correct / n_voters)
        c_results[f"batch_size_{batch_size}"] = {
            "mean_linkage_rate": round(float(np.mean(rates)), 4),
            "theoretical_1_over_B": round(1.0 / batch_size, 4),
            "anonymity_set_size": batch_size,
        }

    return {
        "experiment": "timing_correlation_privacy_leakage",
        "data_source": "simulated_campus_traffic",
        "n_voters_per_trial": n_voters,
        "trials": trials,
        "mean_inter_arrival_sec": 8.0,
        "system_A_baseline_face_login_linkage": baseline_a_linkage,
        "system_B_blind_unbatched_linkage": round(float(np.mean(b_rates)), 4),
        "system_C_blind_batched": c_results,
        "limitations": "Assumes non-colluding services and no global IP-level traffic observer.",
    }


if __name__ == "__main__":
    res = simulate_timing_attack()
    out = Path(__file__).resolve().parents[1] / "results" / "timing_privacy_results.json"
    out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
