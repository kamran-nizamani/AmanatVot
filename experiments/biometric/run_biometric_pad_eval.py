#!/usr/bin/env python3
"""
Experiment 1: Biometric Verification (FAR, FRR, EER) & PAD (APCER, BPCER) Evaluation.
Uses a reproducible procedural synthetic face + spoof dataset (bona fide, printed photo,
phone-screen Moire replay, static frame replay). Explicitly labeled as synthetic_procedural.
"""
from __future__ import annotations

import os
os.environ.setdefault("AMANATVOTE_ENV", "development")
os.environ.setdefault("AMANATVOTE_RATE_LIMIT", "off")

import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from shared import biometrics


def gen_identity_face(identity_id: int, variation: int, mode: str = "bona_fide") -> tuple[np.ndarray, np.ndarray]:
    base_rng = np.random.default_rng(1000 + identity_id * 37)
    var_rng = np.random.default_rng(50000 + identity_id * 97 + variation * 13)

    img = np.full((160, 160, 3), int(base_rng.integers(55, 110)), dtype=np.uint8)
    cx = 80 + int(base_rng.integers(-12, 13)) + int(var_rng.integers(-2, 3))
    cy = 80 + int(base_rng.integers(-10, 11)) + int(var_rng.integers(-2, 3))
    rx = int(base_rng.integers(38, 52))
    ry = int(base_rng.integers(48, 62))
    skin = (int(base_rng.integers(100, 175)), int(base_rng.integers(135, 200)), int(base_rng.integers(170, 235)))
    eye_dx = int(base_rng.integers(14, 24))
    eye_y = cy - int(base_rng.integers(8, 16))
    mouth_w = int(base_rng.integers(12, 24))

    cv2.ellipse(img, (cx, cy), (rx, ry), 0, 0, 360, skin, -1)
    cv2.circle(img, (cx - eye_dx, eye_y), int(base_rng.integers(5, 9)), (25, 25, 30), -1)
    cv2.circle(img, (cx + eye_dx, eye_y), int(base_rng.integers(5, 9)), (25, 25, 30), -1)
    cv2.line(img, (cx, cy - 4), (cx, cy + 10), (70, 80, 95), 2)
    cv2.ellipse(img, (cx, cy + 20), (mouth_w, 6), 0, 0, 180, (55, 70, 165), 3)
    # Unique facial hair / brow / glasses geometry per identity
    if identity_id % 2 == 0:
        cv2.rectangle(img, (cx - eye_dx - 9, eye_y - 7), (cx - eye_dx + 9, eye_y + 7), (35, 35, 45), 2)
        cv2.rectangle(img, (cx + eye_dx - 9, eye_y - 7), (cx + eye_dx + 9, eye_y + 7), (35, 35, 45), 2)
    if identity_id % 3 == 0:
        cv2.ellipse(img, (cx, cy + 36), (rx - 12, 12), 0, 0, 180, (40, 40, 45), -1)

    noise = var_rng.normal(0, 13, img.shape).astype(np.int16)
    f1 = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    if mode == "bona_fide":
        # Subtle natural micro-motion in frame 2
        M = np.float32([[1, 0, float(var_rng.uniform(-2.5, 2.5))], [0, 1, float(var_rng.uniform(-2.0, 2.0))]])
        f2 = cv2.warpAffine(f1, M, (160, 160), borderMode=cv2.BORDER_REFLECT)
        f2 = np.clip(f2.astype(np.int16) + var_rng.normal(0, 4, f2.shape).astype(np.int16), 0, 255).astype(np.uint8)
        return f1, f2

    if mode == "printed_photo":
        # Gaussian blur + desaturated paper color gamut + static frame
        blurred = cv2.GaussianBlur(f1, (9, 9), 2.8)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] *= 0.35
        printed = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        return printed, printed.copy()

    if mode == "screen_replay":
        yy, xx = np.meshgrid(np.arange(160), np.arange(160), indexing="ij")
        moire = (32.0 * np.sin(2 * np.pi * xx / 4.0) * np.sin(2 * np.pi * yy / 4.0)).astype(np.int16)
        scr = np.clip(f1.astype(np.int16) + moire[:, :, None], 0, 255).astype(np.uint8)
        scr[12:62, 15:95] = 252  # Specular glare
        return scr, scr.copy()

    raise ValueError(mode)


def run_eval() -> dict:
    """Detector, PAD and end-to-end outcomes are reported separately so a frame rejected by the
    face detector is never miscounted as a PAD success."""
    n_identities = 25
    enrolled = {}
    bona_fide = []                                    # (face_ok, pad_passed, end_to_end_pass)
    attacks = {"printed_photo": [], "screen_replay": []}
    genuine_sims, impostor_sims = [], []

    def outcome(a):
        return (a.face_ok, a.face_ok and a.pad_passed, a.face_ok and a.quality_passed and a.pad_passed)

    for i in range(n_identities):
        f1, f2 = gen_identity_face(i, variation=0, mode="bona_fide")
        a = biometrics.assess_biometric(f1, f2)
        bona_fide.append(outcome(a))
        if a.face_ok:
            enrolled[i] = a.embedding

        g1, g2 = gen_identity_face(i, variation=1, mode="bona_fide")
        ga = biometrics.assess_biometric(g1, g2)
        bona_fide.append(outcome(ga))
        if a.face_ok and ga.face_ok:
            genuine_sims.append(biometrics.cosine_similarity(enrolled[i], ga.embedding))

        for attack in attacks:
            s1, s2 = gen_identity_face(i, variation=2, mode=attack)
            attacks[attack].append(outcome(biometrics.assess_biometric(s1, s2)))

    ids = sorted(enrolled)
    for x, i in enumerate(ids):
        for j in ids[x + 1:]:
            impostor_sims.append(biometrics.cosine_similarity(enrolled[i], enrolled[j]))

    thresholds = np.linspace(0.50, 0.99, 50)
    best = None
    for th in thresholds:
        far = float(np.mean([v >= th for v in impostor_sims]))
        frr = float(np.mean([v < th for v in genuine_sims]))
        gap = abs(far - frr)
        if best is None or gap < best[0] or (gap == best[0] and th > best[1]):
            best = (gap, float(th), far, frr)
    _, eer_thresh, best_far, best_frr = best

    # ISO/IEC 30107-3: PAD error rates are measured on samples that reached the PAD subsystem.
    bf_detected = [r for r in bona_fide if r[0]]
    bpcer = float(np.mean([not r[1] for r in bf_detected])) if bf_detected else None
    apcer, attack_detector_rejected, attack_end_to_end = {}, {}, {}
    for k, rows in attacks.items():
        reached = [r for r in rows if r[0]]
        apcer[k] = round(float(np.mean([r[1] for r in reached])), 4) if reached else None
        attack_detector_rejected[k] = round(1 - len(reached) / len(rows), 4)
        attack_end_to_end[k] = round(float(np.mean([r[2] for r in rows])), 4)
    measured = [v for v in apcer.values() if v is not None]

    return {
        "experiment": "biometric_and_pad_evaluation",
        "data_source": "synthetic_procedural",
        "face_detector": "opencv_haar_frontalface_default",
        "embedding_backend": "opencv_hog_dct_offline",
        "identities": n_identities,
        "genuine_pairs": len(genuine_sims),
        "impostor_pairs": len(impostor_sims),
        "mean_genuine_similarity": round(float(np.mean(genuine_sims)), 4) if genuine_sims else None,
        "mean_impostor_similarity": round(float(np.mean(impostor_sims)), 4) if impostor_sims else None,
        "calibrated_threshold": round(eer_thresh, 4),
        "FAR_at_calibrated_threshold": round(best_far, 4),
        "FRR_at_calibrated_threshold": round(best_frr, 4),
        "EER": round(0.5 * (best_far + best_frr), 4),
        "bona_fide_face_detection_failure_rate": round(1 - len(bf_detected) / len(bona_fide), 4),
        "BPCER": round(bpcer, 4) if bpcer is not None else None,
        "APCER_by_attack": apcer,
        "APCER_worst_case": round(max(measured), 4) if measured else None,
        "attack_rejected_by_face_detector": attack_detector_rejected,
        "attack_accepted_end_to_end": attack_end_to_end,
        "samples": {"bona_fide": len(bona_fide), "bona_fide_reaching_pad": len(bf_detected),
                    **{f"{k}_reaching_pad": sum(1 for r in v if r[0]) for k, v in attacks.items()}},
        "disclaimer": "Measured on synthetic procedural faces/spoofs offline; replace with LFW/CelebA-Spoof + ArcFace ONNX for thesis publication.",
    }


if __name__ == "__main__":
    res = run_eval()
    out = Path(__file__).resolve().parents[1] / "results" / "biometric_pad_results.json"
    out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
