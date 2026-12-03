# Cosine similarity

Type: method
Aliases: (none)

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- The model calculates cosine similarity without new weights in the Parameter-free type (meanP) mechanism. (evidence: Proposed method section, Similarity Calculator bullet point)

## From [[CLIP2Video: Mastering Video-Text Retrieval via Image CLIP]]
- The method calculates confidence between modal features and shared centers using dot-product (related to cosine similarity in embedding spaces). (evidence: Section: Proposed method)

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- Contrastive learning aligns video and caption representations using cosine similarity and cross-entropy loss within a batch. (evidence: Proposed method - How it works - Framework)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- Features are transformed to a common dimension to ensure compatibility for cosine similarity calculation. (evidence: How it works (Step 1))
- The final similarity is computed using cosine similarity across latent common spaces. (evidence: How it works (Step 4))

## From [[X-Pool: Cross-Modal Language-Video Attention for Text-Video Retrieval]]
- The similarity score between the text embedding and the conditioned video embedding is computed as cosine similarity. (evidence: Section: Proposed method -> How it works -> Similarity)
- Top-k aggregation selects frames based on the highest cosine similarity to the text. (evidence: Section: Proposed method -> How it works -> Attention (paragraph discussing top-k))

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The paper lists Cosine similarity as an existing method entity. (evidence: Existing pages list)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- The similarity score is calculated using dot products, which relates to cosine similarity in normalized spaces. (evidence: Proposed method)

## From [[RoME: Role-aware Mixture-of-Expert Transformer for Text-to-Video Retrieval]]
- Used to calculate the matching score between video and textual embeddings. (evidence: Proposed method section, Text-Video Matching bullet point.)

## From [[Cap4Video: What Can Auxiliary Captions Do for Text-Video Retrieval?]]
- The output score fusion mechanism calculates cosine similarity between the aggregated caption embedding and the query embedding. (evidence: Section 2.3 (Output Score Fusion))

## From [[Video-Text Retrieval by Supervised Sparse Multi-Grained Learning]]
- Cosine similarity is used to calculate similarities between video/frame representations and cluster concepts. (evidence: Notes section: 'Similarity Calculation: Cosine similarity is used to calculate similarities between video/frame representations and cluster concepts.')
- The sparse space is updated using cosine similarities of video/frame and text. (evidence: Proposed method section: 'Loss Functions: ... and a sparse similarity loss minimizing the difference between cosine similarities of video/frame and text.')
- MLPs were tested but found to decrease performance compared to cosine similarity. (evidence: Notes section: 'Similarity Calculation: ... MLPs were tested but found to decrease performance compared to cosine similarity.')

## From [[Unified Coarse-to-Fine Alignment for Video-Text Retrieval]]
- Cosine similarity is used to compute cross-modal similarity for video-sentence alignment. (evidence: Section: Proposed method -> Coarse-to-fine Alignment Module)
- Cosine similarity is used to compute cross-modal similarity for frame-sentence alignment. (evidence: Section: Proposed method -> Coarse-to-fine Alignment Module)
- Cosine similarity is used to compute similarities between selected patch features and word features. (evidence: Section: Proposed method -> Coarse-to-fine Alignment Module)

## From [[Dual-Modal Attention-Enhanced Text-Video Retrieval with Triplet Partial Margin Contrastive Learning]]
- Used to compute self-frame similarity for selecting the top-2 most similar frames via Visual Attention Matrix. (evidence: Section 3.1 (Visual Attention))

## From [[Prototype-based Aleatoric Uncertainty Quantification for Cross-modal Retrieval]]
- Variations of cosine similarities between instances and prototypes are used as belief masses. (evidence: Proposed method section (Uncertainty Modeling))
- Evidence is generated from similarity scores using an exponential function. (evidence: Notes section (Evidence Generation Function))
