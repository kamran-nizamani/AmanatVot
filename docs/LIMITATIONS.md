# Limitations & Scope Boundaries

1. **Not Certified for Statutory/Public Elections**: AmanatVote is a research prototype for campus/institutional elections and experimental evaluation.
2. **No Complete Network Anonymity**: Without an anonymous transport layer (e.g., Tor or a multi-party mixnet), a global network adversary or colluding Identity + Ballot servers observing IP addresses can correlate sessions.
3. **No Coercion Resistance / Receipt-Freeness**: Although receipts do not reveal candidate choices, an over-the-shoulder coercer can observe the voter during casting.
4. **Inclusion Verification != End-to-End Tally Verification**: Merkle inclusion proofs prove that an encrypted ballot was committed and not tampered with post-commitment. They do not mathematically prove that the Tally Service decrypted every ballot honestly (which would require threshold ElGamal + NIZK proofs or verifiable mix-nets).
5. **Offline Biometric Weights**: In environments without internet access to download InsightFace/ArcFace `.onnx` weights, the biometric engine runs its OpenCV/NumPy multi-scale feature descriptor and PAD pipeline; production research benchmarks must load validated ArcFace ONNX weights and evaluate on real human/spoof datasets.
