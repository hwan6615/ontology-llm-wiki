# ActivityNet

Type: dataset
Aliases: (none)

## From [[MDMMT: Multidomain Multimodal Transformer for Video Retrieval]]
- The model is trained on ActivityNet as part of a combined dataset. (evidence: Summary)
- Results are reported for the val1+val2 splits of ActivityNet using a single random segment sampled from each video. (evidence: ActivityNet Dataset (Table 4))
- Significant overlap exists between the test and train parts of ActivityNet, requiring cleaning. (evidence: Notes)

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- CLIP4Clip achieves state-of-the-art results on ActivityNet. (evidence: Summary section, first paragraph)
- The model is trained using ActivityNet (denoted as 'A' in the TrainD column). (evidence: Notes section, second bullet point)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The model evaluates on Activitynet using concatenated descriptions and a traditional split. (evidence: Results - MSR-VTT Full, DiDeMo, Activitynet table)
- CAMoE achieves an R@1 of 51.0% for Text-to-Video Retrieval on Activitynet. (evidence: Results - MSR-VTT Full, DiDeMo, Activitynet table)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- The paper does not mention ActivityNet. (evidence: N/A)

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The method achieves a Text $ightarrow$ Video R@1 of 46.2% on the val1 split. (evidence: Table 5)
- Descriptions are concatenated for the test split. (evidence: Table 5)
- CLIP4Clip achieves a Text $ightarrow$ Video R@1 of 41.4% on this dataset. (evidence: Table 5)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The method achieves a Rank@1 of 57.3% for Text-to-Video retrieval on ActivityNet. (evidence: Results table)
- The method achieves a Rank@1 of 57.7% for Video-to-Text retrieval on ActivityNet. (evidence: Results table)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- CenterCLIP (k-medoids++, B₆-4,49) achieves an R@1 of 43.9% on the val1 split for Text → Video retrieval. (evidence: Table 2)
- The method reduces memory cost by 35% and provides a 14% speedup of inference speed on ActivityNet. (evidence: Notes)
- CenterCLIP uses S=4 segments in the best cases for this dataset. (evidence: Notes)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- Retrieval is performed with all captions concatenated for the retrieval task. (evidence: [[Table 5]])
- X-CLIP (ViT-B/16) achieves an R@1 of 46.2 on the Text-to-Video retrieval direction. (evidence: [[Table 5]])
- The full X-CLIP model includes four contrastive modules: Sentence-Video, Sentence-Frame, Word-Video, and Word-Frame. (evidence: [[Ablation Study]])

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The model achieves state-of-the-art results on ActivityNet benchmarks. (evidence: Summary section)
- Results for ActivityNet Captions Text-to-Video Retrieval are reported on the val1 set. (evidence: Results -> ActivityNet Captions Text-to-Video Retrieval table)

## From [[Video-Text Retrieval by Supervised Sparse Multi-Grained Learning]]
- The paper evaluates S3MA on the ActivityNet dataset. (evidence: Summary section: 'demonstrating superior performance on three video-text retrieval benchmarks' (implies ActivityNet based on Results table header); Notes section: 'For ActivityNet, the val1 split is used after concatenating all captions as a paragraph.')
- The evaluation uses the val1 split. (evidence: Results table (ActivityNet section): 'Test Split' column lists 'val1'.)
- S3MA achieves an R@1 of 45.0 on ActivityNet Text-to-Video retrieval using ViT-B/32. (evidence: Results table (ActivityNet section): Row 'S3MA (ViT-B/32) w. Emb | val1 | Text-to-Video Retrieval' shows R@1↑ = 45.0.)

## From [[Unified Coarse-to-Fine Alignment for Video-Text Retrieval]]
- The model is trained on 10,000 videos from the ActivityNet dataset. (evidence: Section: Notes -> Training Data)
- Results are reported on the val1 split of ActivityNet for paragraph-to-video retrieval. (evidence: Table: Text-to-video Retrieval (ActivityNet row))
- For ActivityNet, 64 frames are sampled per video during processing. (evidence: Section: Notes -> Frame Sampling)

## From [[Dual-Modal Attention-Enhanced Text-Video Retrieval with Triplet Partial Margin Contrastive Learning]]
- Evaluated on the val1 split using 20k videos for training. (evidence: Table 4)
- The paper reports R@1, R@5, R@10, MdR, MeanR, and rsum metrics on this dataset. (evidence: Table 4)
