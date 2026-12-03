# KL Divergence

Type: method
Aliases: Kullback-Leibler Divergence

## From [[COTS: Collaborative Two-Stream Vision-Language Pre-Training Model for Cross-Modal Retrieval]]
- Task-level interaction is formulated as minimizing the symmetric Kullback-Leibler (KL) Divergence between the probability distributions of text-to-image and image-to-text retrieval tasks. (evidence: Task-level interaction description)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- The paper lists KL Divergence as a method, though its specific application in CenterCLIP is not detailed in the provided text. (evidence: Existing pages list)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The paper mentions using symmetric InfoNCE loss, which is related to KL divergence in contrastive learning contexts. (evidence: [[Section 5]])
- While not explicitly used as a standalone metric in the tables, the concept of divergence is central to the InfoNCE objective. (evidence: [[Section 5]])
- The model optimizes retrieval by minimizing the loss function which involves probability distributions over batches. (evidence: [[Section 5]])

## From [[DiffusionRet: Generative Text-Video Retrieval with Diffusion Model]]
- The generator is optimized with a generation loss based on Kullback-Leibler (KL) divergence to approximate the data distribution. (evidence: Proposed method section)
- KL divergence was chosen over Mean-Squared Error (MSE) because it better measures distance between probabilities. (evidence: Notes - Loss Type)
