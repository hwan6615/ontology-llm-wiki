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
