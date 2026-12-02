# Research Gap — AmanatVote

## Problem framing

Biometric-gated voting prototypes commonly focus on the login step: compare a live face with an enrolled template and then allow access to a conventional ballot. That does not, by itself, solve ballot secrecy. If identity checks and ballot records share identifiers, logs, timestamps or privileged administration paths, a voter may still be linked to a candidate selection.

Cryptographic e-voting work already studies anonymous credentials, blind signatures, encrypted ballots, nullifiers, zero-knowledge proofs and append-only audit structures. Therefore, AmanatVote will not claim that any one of those primitives is novel.

## Scoped research opportunity

AmanatVote will investigate an integrated, campus-scale prototype that connects:

1. Biometric eligibility with measured presentation-attack performance and a non-biometric fallback.
2. Blind-signed, election-specific one-time credentials so the identity gateway need not learn the final credential serial.
3. A separate anonymous ballot service with one-time nullifiers and explicit metadata-minimisation controls.
4. Configurable batch submission to study timing-correlation leakage.
5. Merkle-based ballot inclusion evidence that an independent auditor can verify without receiving voter identity data.

The research contribution is the design, implementation and experimental comparison of these controls as one system—not the invention of face recognition, blind signatures or Merkle trees.

## Research questions

- RQ1: How effectively does a blind-signed credential flow reduce direct identity-to-ballot linkability compared with a face-login baseline?
- RQ2: How much does configurable batching reduce timing-correlation success under defined attacker capabilities?
- RQ3: What biometric verification and presentation-attack error trade-offs appear under the selected test dataset and capture conditions?
- RQ4: Can an independent verifier detect modified or missing ballot commitments using published Merkle checkpoints?
- RQ5: What latency and usability costs are introduced by the privacy and audit controls?

## Evaluation metrics

Biometrics: FAR, FRR, EER, APCER and BPCER.

System: credential issuance and verification latency, ballot submission P50/P95 latency, throughput, concurrency behaviour and availability under test.

Privacy: attacker's voter-to-ballot linkage success under explicitly defined baseline and proposed configurations.

Integrity: inclusion-proof verification success and detection of controlled modification, deletion and reordering.

Usability: task completion rate and a standard usability questionnaire such as SUS, if an approved human-participant study is conducted.

## Boundaries

The exact novelty claim must be confirmed through a systematic literature review before publication. A small campus dataset cannot establish broad demographic fairness or production-election suitability. A Merkle inclusion proof alone does not prove a correct tally. Blind signatures and service separation do not guarantee anonymity against colluding services or a global traffic observer.
