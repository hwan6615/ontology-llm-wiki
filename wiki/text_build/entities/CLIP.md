# CLIP

Type: model
Aliases: (none)

## From [[MDMMT: Multidomain Multimodal Transformer for Video Retrieval]]
- The model uses CLIP ViT-B/32 for RGB input. (evidence: Architecture and Components)
- CLIP is used as a pretrained model for text encoding where the output [CLS] token is used. (evidence: Text Encoding)
- Results are reported for CLIP on MSR-VTT, LSMDC, and ActivityNet datasets. (evidence: MSRVTT Dataset (Table 7), LSMDC Dataset (Table 8), ActivityNet Dataset (Table 4))

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- The model is constructed on top of the pre-trained CLIP (ViT-B/32) backbone. (evidence: Proposed method section, first paragraph)
- The text encoder directly applies the text encoder from CLIP, which is a 12-layer Transformer with 512-wide model and 8 attention heads. (evidence: Proposed method section, Text Encoder bullet point)

## From [[CLIP2Video: Mastering Video-Text Retrieval via Image CLIP]]
- The method utilizes the pretrained CLIP model as initialization for text and spatial transformers. (evidence: Section: Proposed method)
- The model initializes text and spatial transformers (ViT) with CLIP (ViT-B/32). (evidence: Section: Notes - Implementation Details)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The authors use pre-trained part-of-speech tagging and BERT pre-trained by CLIP for the semantic side. (evidence: Proposed method - CAMoE (Corpus Alignment network with single gate Mixture-of-Experts) - Semantic Side)
- The visual feature extractor uses ViT pre-trained by CLIP. (evidence: Proposed method - CAMoE (Corpus Alignment network with single gate Mixture-of-Experts) - Visual Side)
- BERT, ViT (ViT-B/32), and logit scaling l are the same as CLIP in implementation details. (evidence: Notes - Implementation Details)

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- The framework uses a CLIP model as the multi-modal encoder and follows the CLIP4Clip basic structure. (evidence: Proposed method - How it works - Framework)
- The basic video and text encoders are initialized with CLIP(ViT-B-16). (evidence: Notes - Implementation Details)
- Frame position embedding is initialized from CLIP's text encoder. (evidence: Notes - Implementation Details)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- CLIP features are used as one of the input features (clip-ft) for LAFF. (evidence: Table 4, Table 7)
- CLIP is ranked as the top text feature with a weight of 64.3% on the MV-test3k test set. (evidence: Notes (Interpretability))

## From [[Bridging Video-text Retrieval with Multiple Choice Questions]]
- The method can be initialized with CLIP weights, achieving an R@1 of 33.2 on MSR-VTT. (evidence: Table 6)
- CLIP initialization is used as a variant to improve zero-shot performance. (evidence: Multiple tables (e.g., Table 6))

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The proposed method utilizes a Bi-Encoder architecture initialized from CLIP. (evidence: Proposed method)
- CLIP is used as the training data source for all experiments listed in the tables. (evidence: Table 4, Table 5)
- The paper cites CLIP with reference [35]. (evidence: Table 4, Table 5)

## From [[X-Pool: Cross-Modal Language-Video Attention for Text-Video Retrieval]]
- X-Pool bootstraps from a pre-trained joint text-image model, specifically CLIP. (evidence: Section: Proposed method -> How it works -> Embedding)
- The model uses CLIP's ViT-B/32 image encoder and CLIP's transformer base text encoder. (evidence: Section: Notes -> Implementation Details)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The method leverages pre-trained CLIP encoders for both visual and text modalities. (evidence: Summary section)
- The basic visual and text encoders adopt pre-trained weights from CLIP (ViT-B/16 and ViT-L/14). (evidence: Notes section)
- The basic visual and text encoders adopt pre-trained weights from CLIP (ViT-B/16 and ViT-L/14). (evidence: Notes section)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- CenterCLIP is designed to reduce computation costs in text-video retrieval compared to standard CLIP-based baselines. (evidence: Summary)
- The method maintains spatio-temporal relations while accelerating inference speed compared to standard CLIP-based baselines. (evidence: Summary)
- CenterCLIP learns segment-level semantic alignment between video and text representations via attention among tokens from within-segment frames, building upon CLIP concepts. (evidence: Proposed method)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The text encoder and frame encoder are initialized with public CLIP checkpoints. (evidence: [[Section 4.2.1]])
- X-CLIP addresses limitations of previous methods by introducing cross-grained contrast, unlike standard CLIP which focuses on coarse or fine-grained contrasts. (evidence: [[Summary]])
- The model outperforms all variants of CLIP4Clip on the five evaluated datasets. (evidence: [[Abstract], [Table 1]])

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The paper addresses the challenge of adapting pre-trained image-text models (like CLIP) to video-text tasks. (evidence: Summary section)
- The proposed framework adapts a Vision Transformer (ViT) backbone for both images and videos with minimal modification, building upon CLIP pre-training dynamics. (evidence: Proposed method -> Video Proxy Mechanism section)
- Results are compared against baselines including 'None (Base CLIP-ViT-B/32)', indicating the use of a CLIP model as a baseline. (evidence: Results tables (MSR-VTT, DiDeMo, ActivityNet))

## From [[Expectation-Maximization Contrastive Learning for Compact Video-and-Language Representations]]
- The experiments utilize CLIP (ViT-B/32) equipped with Temporal Transformer as the pre-trained Bi-Encoder. (evidence: Notes - Implementation Details)
- EMCL is incorporated into trained baselines including CLIP4Clip as an out-of-the-box inference module. (evidence: Table 2 rows for CLIP4Clip)
