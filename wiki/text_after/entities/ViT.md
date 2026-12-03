# ViT

Type: model
Aliases: Vision Transformer

## From [[Frozen in Time: A Joint Video and Image Encoder for End-to-End Retrieval]]
- The visual encoder utilizes a transformer-based architecture inspired by ViT. (evidence: Summary section: 'Proposed method' -> 'Architecture')

## From [[CLIP2Video: Mastering Video-Text Retrieval via Image CLIP]]
- The architecture processes video frames encoded by a Vision Transformer (ViT). (evidence: Section: Proposed method)
- The model initializes text and spatial transformers (ViT) with CLIP (ViT-B/32). (evidence: Section: Notes - Implementation Details)
- The architecture consists of two key components where the Temporal Difference Block processes video frames encoded by a Vision Transformer (ViT). (evidence: Section: Proposed method)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The model uses ViT pre-trained by CLIP as the feature extractor. (evidence: Proposed method - CAMoE (Corpus Alignment network with single gate Mixture-of-Experts) - Visual Side)
- In implementation details, the dimension of visual embedding is 512 and ViT-B/32 is used. (evidence: Notes - Implementation Details)

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- The basic video and text encoders are initialized with CLIP(ViT-B-16). (evidence: Notes - Implementation Details)

## From [[Bridging Video-text Retrieval with Multiple Choice Questions]]
- VideoFormer is initialized with ViT weights trained on ImageNet-21k. (evidence: Notes)
- VideoFormer has 12 blocks with patch size P=16 and sequence dimension D=768. (evidence: Notes)

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The video encoder uses ViT-based networks. (evidence: Proposed method)
- Specific variants used include ViT-B/16 and ViT-B/32. (evidence: Table 4, Table 5)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The paper lists ViT as an existing model entity, with aliases including Vision Transformer. (evidence: Existing pages list)

## From [[CoCa: Contrastive Captioners are Image-Text Foundation Models]]
- CoCa utilizes a modified encoder-decoder architecture where the image encoder defaults to Vision Transformer. (evidence: Section 3.2 (implied by 'default Vision Transformer' in text and Table 1 context))
- The largest CoCa model uses a ViT-giant setup with 1B parameters in the image encoder. (evidence: Table 1)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The visual encoder is a Vision Transformer (ViT) frame encoder initialized with CLIP checkpoints. (evidence: [[Section 3]])
- Two variants are used: ViT-B/32 and ViT-B/16, both achieving state-of-the-art performance. (evidence: [[Table 1], [Table 2]])
- The model generates fine-grained frame-level features and coarse-grained video-level features (averaged frame features). (evidence: [[Section 3]])

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The method introduces learnable video proxy tokens to adapt a Vision Transformer (ViT) backbone for both images and videos. (evidence: Proposed method -> Video Proxy Mechanism section)
- Images or single frames are treated as special single-frame videos using linear interpolation for positional embeddings within the ViT architecture. (evidence: Proposed method -> Video Proxy Mechanism section)
- The baseline model is specified as 'Base CLIP-ViT-B/32'. (evidence: Results tables (MSR-VTT, DiDeMo))

## From [[Expectation-Maximization Contrastive Learning for Compact Video-and-Language Representations]]
- EMCL is integrated as a plug-and-play module that can be used with ViT encoders. (evidence: Proposed method - Integration section)

## From [[VindLU: A Recipe for Effective Video-and-Language Pretraining]]
- The vision encoder is based on ViT-B/16 initialized with BEiT-base weights. (evidence: Notes - Model Architecture)
- An isotropic ViT encoder scaled from base to large sizes is used for scaling. (evidence: Proposed method - Scaling)

## From [[DiffusionRet: Generative Text-Video Retrieval with Diffusion Model]]
- Frame representation is extracted from ViT [CLS] tokens aggregated by a 4-layer transformer. (evidence: Proposed method section)
- The final video representation is computed via attention using ViT [CLS] tokens. (evidence: Proposed method section)
