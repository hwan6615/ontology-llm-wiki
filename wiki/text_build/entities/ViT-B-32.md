# ViT-B/32

Type: model
Aliases: Mean

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- The video encoder extracts frames and encodes them using a ViT-B/32 backbone initialized with CLIP's image encoder. (evidence: Proposed method section, Video Encoder bullet point)

## From [[CLIP2Video: Mastering Video-Text Retrieval via Image CLIP]]
- The model initializes text and spatial transformers (ViT) with CLIP (ViT-B/32). (evidence: Section: Notes - Implementation Details)

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- The basic video and text encoders are initialized with CLIP(ViT-B-16). (evidence: Notes - Implementation Details)

## From [[X-Pool: Cross-Modal Language-Video Attention for Text-Video Retrieval]]
- X-Pool uses CLIP's ViT-B/32 image encoder for video frame embeddings. (evidence: Section: Notes -> Implementation Details)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The paper lists ViT-B/32 as an existing model entity, though the results table specifically uses ViT-B/16 and ViT-L/14 variants. (evidence: Existing pages list)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- The number of clusters/centers (K) is kept constant at 49 for this model. (evidence: Notes)
- Clustering is performed right after the 6th transformer block (B₆) for this model. (evidence: Notes)
- The method uses B₆-4,49 and B₆-3,49 configurations which imply ViT-B/32 architecture. (evidence: Table 3(a))

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The MSR-VTT results report Mean values of 69.6, 67.0, and 65.1. (evidence: Results -> MSR-VTT Text-to-Video Retrieval table)
- The DiDeMo results report Mean values of 69.8, 63.4, and 61.8. (evidence: Results -> DiDeMo Text-to-Video Retrieval table)
- The baseline model is specified as 'Base CLIP-ViT-B/32'. (evidence: Results tables (MSR-VTT, DiDeMo))

## From [[Expectation-Maximization Contrastive Learning for Compact Video-and-Language Representations]]
- The experiments utilize CLIP (ViT-B/32) equipped with Temporal Transformer as the pre-trained Bi-Encoder. (evidence: Notes - Implementation Details)
