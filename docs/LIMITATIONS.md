# Limitations & Scope Boundaries

1. **Not Certified for Statutory/Public Elections**: AmanatVote is a research prototype for campus/institutional elections and experimental evaluation.
2. **No Complete Network Anonymity**: Without an anonymous transport layer (e.g., Tor or a multi-party mixnet), a global network adversary or colluding Identity + Ballot servers observing IP addresses can correlate sessions.
3. **No Coercion Resistance / Receipt-Freeness**: Although receipts do not reveal candidate choices, an over-the-shoulder coercer can observe the voter during casting.
4. **Inclusion Verification != End-to-End Tally Verification**: Merkle inclusion proofs prove that an encrypted ballot was committed and not tampered with post-commitment. They do not mathematically prove that the Tally Service decrypted every ballot honestly (which would require threshold ElGamal + NIZK proofs or verifiable mix-nets).
5. **Offline Biometric Weights**: In environments without internet access to download InsightFace/ArcFace `.onnx` weights, the biometric engine runs its OpenCV/NumPy multi-scale feature descriptor and PAD pipeline; production research benchmarks must load validated ArcFace ONNX weights and evaluate on real human/spoof datasets.
6. **Liveness is weak.** The server's liveness cue is frame-to-frame motion plus texture/moiré/glare heuristics. Replaying a moving video of the enrolled person, or a 3D mask, is expected to pass. Face verification is therefore a convenience gate and the in-person manual-review path is the stronger control.
7. **Face detector accuracy is unmeasured on real faces.** Detection behaviour on non-face inputs is tested; its miss/false-accept rate on real people, skin tones and lighting is not.
