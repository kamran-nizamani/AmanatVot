"""Domain-separated SHA-256 Merkle Tree for AmanatVote ballot integrity auditing."""
from __future__ import annotations

import hashlib
from typing import Dict, List


def hash_leaf(commitment_hex: str) -> str:
    return hashlib.sha256(b"\x00" + commitment_hex.encode("utf-8")).hexdigest()


def hash_node(left_hex: str, right_hex: str) -> str:
    return hashlib.sha256(b"\x01" + left_hex.encode("utf-8") + right_hex.encode("utf-8")).hexdigest()


class MerkleTree:
    def __init__(self, commitments: List[str]) -> None:
        if not commitments:
            raise ValueError("Cannot build MerkleTree from empty commitments list")
        self.commitments = list(commitments)
        self.levels: List[List[str]] = []
        current = [hash_leaf(c) for c in self.commitments]
        self.levels.append(current)
        while len(current) > 1:
            nxt: List[str] = []
            for i in range(0, len(current), 2):
                left = current[i]
                right = current[i + 1] if i + 1 < len(current) else current[i]
                nxt.append(hash_node(left, right))
            self.levels.append(nxt)
            current = nxt

    @property
    def root(self) -> str:
        return self.levels[-1][0]

    def get_proof(self, index: int) -> List[Dict[str, str]]:
        if index < 0 or index >= len(self.commitments):
            raise IndexError("Leaf index out of range")
        proof: List[Dict[str, str]] = []
        idx = index
        for level in self.levels[:-1]:
            if idx % 2 == 0:
                sibling_idx = idx + 1 if idx + 1 < len(level) else idx
                proof.append({"position": "right", "hash": level[sibling_idx]})
            else:
                proof.append({"position": "left", "hash": level[idx - 1]})
            idx //= 2
        return proof

    @staticmethod
    def verify_proof(commitment_hex: str, proof: List[Dict[str, str]], expected_root: str) -> bool:
        current = hash_leaf(commitment_hex)
        for step in proof:
            pos = step["position"]
            sib = step["hash"]
            if pos == "right":
                current = hash_node(current, sib)
            elif pos == "left":
                current = hash_node(sib, current)
            else:
                return False
        return current == expected_root
