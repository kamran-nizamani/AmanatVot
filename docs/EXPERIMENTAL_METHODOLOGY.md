# Experimental Methodology — AmanatVote

## 1. Research Questions
- **RQ1 (Biometric & PAD)**: What FAR, FRR, EER, APCER, and BPCER are achieved across calibrated thresholds under genuine, impostor, printed-photo, and screen-replay conditions?
- **RQ2 (Timing Privacy)**: How much does privacy-aware batching reduce timing-correlation linkage compared to (A) conventional face-login voting and (B) unbatched blind credentials?
- **RQ3 (Concurrency & Integrity)**: Does atomic nullifier enforcement prevent 100% of concurrent duplicate-vote race conditions, and what are P50/P95 verification and submission latencies?
- **RQ4 (Auditability)**: Does the Merkle audit engine detect 100% of post-commitment modification, deletion, and reordering attacks?

## 2. Experimental Configurations
1. **System A (Baseline Face-Login Voting)**: Direct voter-to-ballot write with exact timestamp.
2. **System B (Blind Credentials, Unbatched)**: Blind RSA credentials, immediate ballot persistence with exact timestamp.
3. **System C (AmanatVote — Blind Credentials + Privacy-Aware Batching)**: Blind RSA credentials + configurable batch size `B` and randomized shuffle within batch window `W`.

## 3. Data Labeling & Honesty Policy
- All offline experiments executed in this repository use **synthetic voter identities and procedurally generated biometric/spoof image sets** (clearly labeled `"data_source": "synthetic_procedural"` in every JSON report).
- No accuracy metric or latency figure is ever fabricated; all reported numbers are measured directly by running the scripts in `experiments/`.
- For real-world thesis evaluation, plug in public research datasets (e.g., LFW / CelebA-Spoof / Replay-Attack) and ONNX ArcFace (`w600k_r50.onnx`) weights into the exact same calibration pipeline.
