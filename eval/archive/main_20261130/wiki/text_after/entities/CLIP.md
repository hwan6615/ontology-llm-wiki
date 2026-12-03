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

## From [[Cap4Video: What Can Auxiliary Captions Do for Text-Video Retrieval?]]
- The system uses a zero-shot video captioner based on frozen CLIP to generate multiple captions for each video. (evidence: Section 2.3 (Caption Generation))
- The visual encoder used in Cap4Video is CLIP ViT-B/32 or ViT-B/16. (evidence: Notes - Implementation Details)

## From [[Revisiting Temporal Modeling for CLIP-based Image-to-Video Knowledge Transferring]]
- The paper uses CLIP visual encoder layers to obtain intermediate outputs at K+1 levels for input construction. (evidence: Section: Proposed method -> Input Construction)
- STAN acts as a branch structure beside the CLIP visual encoder rather than inserting modules into the backbone. (evidence: Section: Proposed method -> How it works)
- The model is pretrained on CLIP-400M image-text pairs for Kinetics-400 and Something-Something-v2 tasks. (evidence: Section: Notes -> Training Data)

## From [[Video-Text Retrieval by Supervised Sparse Multi-Grained Learning]]
- The text encoder for S3MA is from CLIP. (evidence: Notes section: 'The text encoder is also from CLIP.')
- The vision transformer models are initialized with public CLIP checkpoints. (evidence: Notes section: 'The models use a standard vision transformer (ViT) with 12 layers initialized with public CLIP checkpoints.')

## From [[DiffusionRet: Generative Text-Video Retrieval with Diffusion Model]]
- The Text-Frame Attention Encoder uses CLIP ViT-B/32 [CLS] token for text representation. (evidence: Proposed method section)
- CLIP is used to extract joint encoding where text acts as the query and frame representation acts as key and value. (evidence: Proposed method section)

## From [[VLAB: Enhancing Video Language Pre-training by Feature Adapting and Blending]]
- VLAB transfers representations from large-scale image-text models like CLIP to video-text tasks. (evidence: Summary section)
- The final model blends features learned in the adapted model and CLIP's image features. (evidence: Feature Blending subsection)
- VLAB_L is constructed by incorporating CLIP-large. (evidence: Notes section (Model Sizes))

## From [[Unified Coarse-to-Fine Alignment for Video-Text Retrieval]]
- The model uses CLIP encoders to extract features for both text and video inputs. (evidence: Section: Proposed method -> Text and Video Encoders)
- The visual encoder is initialized with CLIP pre-trained weights using the ViT-B/32 architecture. (evidence: Section: Notes -> Encoder Initialization)

## From [[Dual-Modal Attention-Enhanced Text-Video Retrieval with Triplet Partial Margin Contrastive Learning]]
- Used as a backbone to extract sentence-level and word-level textual features, and frame-level and patch-level visual features. (evidence: Section 3.1 (Feature Representation))
- Features are extracted from CLIP for both textual and visual modalities before being processed by the attention modules. (evidence: Section 3.1 (Feature Representation))

## From [[Prototype-based Aleatoric Uncertainty Quantification for Cross-modal Retrieval]]
- Serves as the backbone for all experiments in this paper. (evidence: Table 1, Table 2, Table 3, Table 4)
- The specific variant used is ViT-B/32. (evidence: Table 1, Table 2, Table 3, Table 4)
