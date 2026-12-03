# LSMDC

Type: dataset
Aliases: (none)

## From [[MDMMT: Multidomain Multimodal Transformer for Video Retrieval]]
- The model is trained on LSMDC as part of a combined dataset. (evidence: Summary)
- Results are reported for the public test split of LSMDC. (evidence: LSMDC Dataset (Table 8))

## From [[Frozen in Time: A Joint Video and Image Encoder for End-to-End Retrieval]]
- The model achieves an R@1 of 15.0 on the Standard Split using CC3M and WebVid-2M. (evidence: LSMDC Results table)

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- CLIP4Clip achieves state-of-the-art results on LSMDC. (evidence: Summary section, first paragraph)
- The model is trained using datasets including LSMDC (denoted as 'L' in the TrainD column). (evidence: Notes section, second bullet point)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The model is trained on 109673 videos and tested on 1000 videos from LSMDC. (evidence: Results - LSMDC table)
- CAMoE+DSL achieves an R@1 of 25.9% on the test split of LSMDC. (evidence: Results - LSMDC table)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- The paper does not mention LSMDC. (evidence: N/A)

## From [[Cross Modal Retrieval with Querybank Normalisation]]
- Used for Text-Video Retrieval, showing R@1 of 17.8±0.4 for TT-CE+ (+QB-Norm). (evidence: Table 7)
- Shows a reduction in hubness skewness from 0.715 to 0.321 when using QB-Norm. (evidence: Table 3)

## From [[Bridging Video-text Retrieval with Multiple Choice Questions]]
- The method achieves an R@1 of 1.4 on the LSMDC (1,000 videos) test split in a zero-shot setting. (evidence: Table 2(b))
- Fine-tuning on LSMDC improves performance to an R@1 of 12.9. (evidence: Table 2(b) (Text-to-Video Retrieval on LSMDC (Fine-tune)))

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The paper reports a Text $ightarrow$ Video R@1 of 26.5% with WTI + ViT-B/16. (evidence: Table 5)
- The training data consists of 109,673 videos. (evidence: Table 5)
- CLIP4Clip is listed as a baseline with a Text $ightarrow$ Video R@1 of 22.6%. (evidence: Table 5)

## From [[X-Pool: Cross-Modal Language-Video Attention for Text-Video Retrieval]]
- X-Pool is evaluated on the LSMDC dataset, achieving an R@1 of 25.2 on the test set. (evidence: Table: LSMDC Dataset)
- Training for X-Pool on LSMDC used 101,079 videos for training and 1,000 for testing. (evidence: Table: LSMDC Dataset -> Training Data column)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The method achieves a Rank@1 of 29.7% for Text-to-Video retrieval on LSMDC. (evidence: Results table)
- The method achieves a Rank@1 of 30.1% for Video-to-Text retrieval on LSMDC. (evidence: Results table)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- CenterCLIP (k-medoids++, B₆-6,49) achieves an R@1 of 21.9% on the Text → Video retrieval direction. (evidence: Table 3(a))
- The method reports a MdR of 10.0 when using the training-7K data split. (evidence: Table 3(a))
- CenterCLIP achieves an R@5 score of 41.1% with the k-medoids++ algorithm and B₆-6,49 configuration. (evidence: Table 3(a))

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The training set consists of 109,673 videos. (evidence: [[Section 4.1]])
- Evaluation is performed on a test split of 1,000 videos. (evidence: [[Table 3]])
- X-CLIP (ViT-B/16) achieves an R@1 of 26.1 on the Text-to-Video retrieval direction. (evidence: [[Table 3]])

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The model achieves state-of-the-art results on LSMDC benchmark. (evidence: Summary section)
- Results for LSMDC Text-to-Video Retrieval are reported on the Test set (1,000 videos disjoint from train/val). (evidence: Results -> LSMDC Text-to-Video Retrieval table)
- The model is zero-shot evaluated on LSMDC MC Acc. (evidence: Results -> Zero-Shot Downstream Tasks table)

## From [[Expectation-Maximization Contrastive Learning for Compact Video-and-Language Representations]]
- The paper evaluates EMCL-Net on the LSMDC dataset using a split with 1,000 videos for testing. (evidence: Table 1 caption)
- Results are reported for both text-to-video and video-to-text retrieval directions on LSMDC. (evidence: Table 1 rows for LSMDC)

## From [[Revisiting Temporal Modeling for CLIP-based Image-to-Video Knowledge Transferring]]
- The model is trained on LSMDC for video-text retrieval tasks. (evidence: Section: Notes -> Training Data)
- Results for LSMDC are reported with 12 frames and a token length of 32. (evidence: Section: Notes -> Frame Number / Token Length)
- STAN-self-B/16* achieves the highest Recall@1 of 29.2 on LSMDC. (evidence: Table: Video-Text Retrieval: LSMDC)

## From [[DiffusionRet: Generative Text-Video Retrieval with Diffusion Model]]
- DiffusionRet achieves an R@1 of 24.4 on the Split of [24] (1,000 test) for text-to-video retrieval. (evidence: Table 2)
- DiffusionRet achieves an R@1 of 23.0 on the Split of [24] (1,000 test) for video-to-text retrieval. (evidence: Table A)
- The model is evaluated on LSMDC as a target domain in out-of-domain retrieval from MSRVTT. (evidence: Out-Domain Retrieval (MSRVTT -> LSMDC) table)
