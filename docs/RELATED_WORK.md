# Related Work

## 1. Cryptographic & Verifiable E-Voting Systems
- **Chaum (1983)** introduced blind signatures, enabling an authority to sign a blinded message without seeing its contents—forming the cryptographic basis for unlinkable voting tokens. **RFC 9474 (2023)** standardized RSA Blind Signatures (RSABSSA).
- **Helios (Adida, 2008)** demonstrated web-based open-audit voting with homomorphic/mixnet tallying and Benaloh challenges, explicitly targeting low-coercion settings such as university and organizational elections.
- **Civitas (Clarkson, Chong, & Myers, 2008)** formalized coercion-resistant remote voting using designated-verifier proofs and fake credentials—highlighting why simple receipt-based systems do not achieve coercion resistance.
- **Merkle (1987)** introduced hash trees for compact logarithmic-size inclusion proofs, widely adopted in Certificate Transparency (RFC 6962) and append-only audit logs.

## 2. Biometric Authentication & Presentation Attack Detection
- **ArcFace (Deng et al., 2019)** established Additive Angular Margin Loss for highly discriminative face embeddings deployable via InsightFace / ONNX Runtime.
- **ISO/IEC 30107-3** standardizes biometric Presentation Attack Detection (PAD) evaluation using Attack Presentation Classification Error Rate (**APCER**) and Bona Fide Presentation Classification Error Rate (**BPCER**).
- Frequency-domain Moiré analysis, color-space gamut shifts (HSV/YCrCb), and micro-texture/blur metrics provide lightweight complementary cues to deep PAD models against printed-photo and screen-replay spoofs.

## 3. Timing-Correlation & Traffic Analysis
- Mix networks (Chaum, 1981) and threshold/timed batching (Serjantov et al., 2002) demonstrate that anonymity sets depend on batch size and arrival-time obfuscation. In low-volume campus elections, unbatched blind credentials remain vulnerable to first-order timestamp correlation; configurable batching narrows this leakage while remaining vulnerable to global passive adversaries or colluding servers—a limitation AmanatVote explicitly documents and measures.
