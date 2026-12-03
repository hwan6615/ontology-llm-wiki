# Softmax

Type: method
Aliases: (none)

## From [[RoME: Role-aware Mixture-of-Expert Transformer for Text-to-Video Retrieval]]
- Applied after a linear layer to calculate weights on the expert encodings. (evidence: Proposed method section, Text-Video Matching bullet point.)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The optimal temperature parameter ($\tau$) for the Softmax in the AOSM module was found to be 0.01. (evidence: [[Table 9]])
- Softmax is used within the Attention Over Similarity Matrix (AOSM) module. (evidence: [[Section 3]])
- The temperature parameter affects the R@1 scores on MSR-VTT, with 0.01 achieving 46.1 for Text-to-Video. (evidence: [[Table 9]])
