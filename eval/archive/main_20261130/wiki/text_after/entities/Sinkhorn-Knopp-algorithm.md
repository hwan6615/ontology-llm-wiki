# Sinkhorn-Knopp algorithm

Type: method
Aliases: (none)

## From [[Unified Coarse-to-Fine Alignment for Video-Text Retrieval]]
- The method applies the Sinkhorn-Knopp algorithm to normalize similarity scores across different levels before summation. (evidence: Section: Summary)
- It is used in the Multi-granularity Unification Module to balance marginal similarities. (evidence: Section: Proposed method -> Multi-granularity Unification Module)
- The algorithm is applied during inference using the training query set to approximate test set distribution for computing video bias. (evidence: Section: Notes -> Normalization Condition)
