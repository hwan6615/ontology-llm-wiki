# Triplet

Type: method
Aliases: triplet loss

## From [[Rudder: A Cross Lingual Video and Text Retrieval Dataset]]
- The proposed method consistently outperforms standard triplet losses on Rudder and existing benchmarks. (evidence: Summary)
- It is listed as a baseline comparison against the proposed Partial Order loss. (evidence: Notes - Baseline Comparison)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- The network is trained using a triplet ranking loss. (evidence: Notes (Loss Function))
- The margin alpha in the triplet ranking loss is set to 0.2. (evidence: Notes (Implementation Details))

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- HCMI applies a triplet loss ($L_{hsm}$) focusing on the hardest text sample for a given video and vice versa. (evidence: Proposed method section)
- The final objective function combines the hierarchical cross-modal interaction loss and the marginal sample enhancement loss: $L = L_{hci} + \lambda L_{hsm}$. (evidence: Proposed method section)
