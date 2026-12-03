# Weighted Token-wise Interaction

Type: method
Aliases: WTI

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- WTI is a lightweight module that fully interacts with all sentence tokens and video frame tokens. (evidence: Proposed method)
- It decouples content by adaptively exploiting pair-wise correlations using learned weights for text and video tokens. (evidence: Proposed method)
- The WTI module computes embeddings for text ($e_t$) and video ($e_v$), generates fusion weights using MLPs with SoftMax, normalizes representations, and calculates logits via dot-product followed by max operations over tokens. (evidence: Proposed method)

## From [[Dual-Modal Attention-Enhanced Text-Video Retrieval with Triplet Partial Margin Contrastive Learning]]
- An alternative method to TI used for calculating the final similarity score. (evidence: Section 3.1 (Attention-Enhanced Similarity))
- The paper reports results for variants using Weighted Token-wise Interaction (WTI). (evidence: Notes section)
