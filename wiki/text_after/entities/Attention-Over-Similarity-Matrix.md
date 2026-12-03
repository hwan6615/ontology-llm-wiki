# Attention Over Similarity Matrix

Type: method
Aliases: AOSM

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- X-CLIP proposes an Attention Over Similarity Matrix (AOSM) module to aggregate multi-grained similarity scores effectively. (evidence: [[Summary]])
- Instead of using Mean-Max strategies, AOSM applies an attention mechanism over similarity vectors and matrices. (evidence: [[Section 3]])
- This module dynamically weights fine-grained features based on their relevance to the query before aggregation. (evidence: [[Section 3]])
