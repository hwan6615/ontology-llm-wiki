# MSVD

Type: dataset
Aliases: MSVC

## From [[MDMMT: Multidomain Multimodal Transformer for Video Retrieval]]
- The model is trained on MSVD as part of a combined dataset. (evidence: Summary)

## From [[Frozen in Time: A Joint Video and Image Encoder for End-to-End Retrieval]]
- The model achieves an R@1 of 33.7 on the Standard Split using CC3M and WebVid-2M. (evidence: MSVD Results table)

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- The paper refers to MSVC as MSVD in the tables. (evidence: Summary section, first paragraph)
- CLIP4Clip achieves state-of-the-art results on MSVD (referred to as MSVC). (evidence: Summary section, first paragraph)

## From [[CLIP2Video: Mastering Video-Text Retrieval via Image CLIP]]
- The paper evaluates CLIP2Video on the MSVD dataset. (evidence: Section: Results - MSVD)
- For MSVD, the test split includes multiple captions per video. (evidence: Section: Notes - Datasets)
- CLIP2Video achieves an R@1 of 47.0 on the MSVD test split in the Text to Video direction. (evidence: Table: MSVD)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The model is trained on 1200 videos and tested on 670 videos from MSVD. (evidence: Results - MSVD table)
- CAMoE+DSL achieves an R@1 of 49.8% on the test split of MSVD. (evidence: Results - MSVD table)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- LAFF is evaluated on the official MSVD split. (evidence: Table 7)
- The method achieves an mAP of 0.358 on MSVD using all features (clip-ft, bow, w2v, gru). (evidence: Table 7)

## From [[Cross Modal Retrieval with Querybank Normalisation]]
- Used for Text-Video Retrieval, showing R@1 of 26.6±0.9 for TT-CE+ (+QB-Norm). (evidence: Table 5)
- The training set used is the standard MSVD training set. (evidence: Table 5)

## From [[Bridging Video-text Retrieval with Multiple Choice Questions]]
- The method achieves an R@1 of 12.2 on the MSVD (670 videos) test split in a zero-shot setting. (evidence: Table 2(a))
- Fine-tuning on MSVD improves performance to an R@1 of 17.9. (evidence: Table 2(a) (Text-to-Video Retrieval on MSVD (Fine-tune)))

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The paper achieves a Text $ightarrow$ Video R@1 of 50.0% with WTI + ViT-B/16. (evidence: Table 5)
- The test split used contains 670 videos. (evidence: Table 5)
- CLIP4Clip achieves a Text $ightarrow$ Video R@1 of 45.2% on this dataset. (evidence: Table 5)

## From [[X-Pool: Cross-Modal Language-Video Attention for Text-Video Retrieval]]
- X-Pool achieves an R@1 of 47.2 on the MSVD dataset using varying captions per video. (evidence: Table: MSVD Dataset)
- Video-to-text retrieval results for X-Pool on MSVD show an R@1 of 66.4. (evidence: Table: Video-to-Text Retrieval (v2t) Results -> MSVD dataset row)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The method achieves a Rank@1 of 58.2% for Text-to-Video retrieval on MSVD. (evidence: Results table)
- The method achieves a Rank@1 of 69.1% for Video-to-Text retrieval on MSVD. (evidence: Results table)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- CenterCLIP (k-medoids++, B₆-4,49) achieves an R@1 of 47.6% on the Text → Video retrieval direction. (evidence: Table 1)
- The method achieves a MnR of 7.6 under the baseline setting configuration. (evidence: Table 1)
- CenterCLIP maintains an R@10 score of 86.0% using the k-medoids++ algorithm with B₆-4,49. (evidence: Table 1)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The evaluation uses 100 videos for validation and 670 for testing. (evidence: [[Table 2]])
- X-CLIP (ViT-B/32) achieves an R@1 of 47.1 on the Text-to-Video retrieval direction. (evidence: [[Table 2]])
- The model is initialized with public CLIP checkpoints for both text and frame encoders. (evidence: [[Section 4.2.1]])
