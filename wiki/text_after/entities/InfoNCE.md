# InfoNCE

Type: method
Aliases: Noise-Contrastive Estimation

## From [[Frozen in Time: A Joint Video and Image Encoder for End-to-End Retrieval]]
- The model minimizes the sum of video-to-text and text-to-video contrastive losses in an InfoNCE-style manner. (evidence: Summary section: 'Proposed method' -> 'Loss Function')

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- A matching head composed of LN-FC-ReLU-FC calculates the matching score using an InfoNCE loss. (evidence: Proposed method - How it works - Multi-Modal Fusion)

## From [[Bridging Video-text Retrieval with Multiple Choice Questions]]
- The model is trained using a contrastive objective (Noise-Contrastive Estimation). (evidence: Proposed method section)
- This objective maximizes similarity between the generated answer representation and the correct erased phrase. (evidence: Proposed method section)

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The CDCR loss is added to the InfoNCE loss during training. (evidence: Proposed method)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- The paper lists InfoNCE as a method, likely relevant to contrastive learning objectives in CLIP-based models. (evidence: Existing pages list)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The objective function uses symmetric InfoNCE loss over a batch of video-text pairs. (evidence: [[Section 5]])
- This loss is used to optimize the retrieval model alongside the multi-grained contrastive learning strategy. (evidence: [[Section 3]])
- The method helps filter out unnecessary information by calculating correlations between coarse and fine-grained features. (evidence: [[Summary]])

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The Omnisource Cross-modal Learning (OCL) method uses info-NCE loss to perform contrastive learning on various input combinations. (evidence: Proposed method -> Omnisource Cross-modal Learning (OCL) section)
- The OCL method uses info-NCE loss to perform contrastive learning on video sequences, single frames, subtitles, and captions. (evidence: Proposed method -> Omnisource Cross-modal Learning (OCL) section)

## From [[Expectation-Maximization Contrastive Learning for Compact Video-and-Language Representations]]
- The compact, low-rank reconstructed features are used for contrastive learning using InfoNCE loss to bridge the modality gap. (evidence: Proposed method section)

## From [[Video-Text Retrieval by Supervised Sparse Multi-Grained Learning]]
- The objective function includes a symmetric InfoNCE contrastive loss. (evidence: Proposed method section: 'Loss Functions: The objective consists of three losses: a symmetric InfoNCE contrastive loss...')
- The loss is part of the overall objective combined with alignment and sparse similarity losses. (evidence: Notes section: 'Loss Components: The overall objective is a linear combination of contrastive loss ($\ell_{sim}$), alignment loss ($\ell_{align}$), and sparse similarity loss ($\ell_{sparse}$).')

## From [[DiffusionRet: Generative Text-Video Retrieval with Diffusion Model]]
- The feature extractor is optimized with a contrastive loss based on InfoNCE. (evidence: Proposed method section)
- InfoNCE is used for token-level alignment between text words and video frames to ensure discriminative semantic information. (evidence: Proposed method section)

## From [[Dual-Modal Attention-Enhanced Text-Video Retrieval with Triplet Partial Margin Contrastive Learning]]
- The paper introduces a variant called Negative-aware InfoNCE (NegNCE) loss. (evidence: Section 3.1 (NegNCE Loss))
- NegNCE identifies hard negative pairs by calculating a marginal similarity score and penalizes them more heavily than standard InfoNCE. (evidence: Section 3.1 (NegNCE Loss))
