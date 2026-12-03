# MSR-VTT

Type: dataset
Aliases: (none)

## From [[Rudder: A Cross Lingual Video and Text Retrieval Dataset]]
- The paper evaluates the proposed method on this existing benchmark using 1 caption per video. (evidence: Results - MSR-VTT Dataset (1 Caption per Video))
- It is used as a baseline comparison for Text-to-Video and Video-to-Text retrieval tasks. (evidence: Results - MSR-VTT Dataset (1 Caption per Video))

## From [[MDMMT: Multidomain Multimodal Transformer for Video Retrieval]]
- The model is trained on MSR-VTT as part of a combined dataset to improve generalization. (evidence: Summary)
- Results are reported for the full, 1k-A, and 1k-B splits of MSR-VTT. (evidence: MSRVTT Dataset (Table 7))
- A 'clean' split (Mc) is defined by removing overlapping videos from the training part of MSR-VTT. (evidence: Notes)

## From [[Frozen in Time: A Joint Video and Image Encoder for End-to-End Retrieval]]
- The model achieves an R@1 of 31.0 on the 1K-A test split using CC3M and WebVid-2M. (evidence: MSR-VTT Results table)
- Finetuning the 4-frame model for 50 epochs on MSR-VTT takes 10 hours on 2 Quadro RTX 6000 GPUs. (evidence: Notes section: 'Training Efficiency')

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- The paper investigates whether image features are sufficient for video retrieval using MSR-VTT as one of the evaluation datasets. (evidence: Summary section)
- Extensive experiments demonstrate that CLIP4Clip achieves state-of-the-art results on MSR-VTT. (evidence: Summary section)
- The model is evaluated on MSR-VTT using two splits: 'Training-7K' and 'Training-9K', both sharing the same test set ('test 1k-A'). (evidence: Notes section, first bullet point)

## From [[CLIP2Video: Mastering Video-Text Retrieval via Image CLIP]]
- The paper evaluates CLIP2Video on the MSR-VTT dataset. (evidence: Section: Results - MSR-VTT)
- For MSR-VTT, two protocols are used: 1k-A (1,000 video-text pairs for test) and Full (standard split with 2,990 videos for test). (evidence: Section: Notes - Datasets)
- CLIP2Video achieves an R@1 of 45.6 on the MSR-VTT 1k-A split in the Text to Video direction. (evidence: Table: MSR-VTT)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The model is trained on 9k videos and 18w captions from MSR-VTT for the standard setting. (evidence: Results - MSR-VTT table)
- CAMoE achieves an R@1 of 44.6% on the 1K-A split (1k videos) of MSR-VTT. (evidence: Results - MSR-VTT table)
- The model also evaluates on MSR-VTT full with 7k videos for training and 3k for testing. (evidence: Results - MSR-VTT Full, DiDeMo, Activitynet table)

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- The experiments are conducted on the MSR-VTT dataset, which consists of 10,000 videos with 20 captions each. (evidence: Notes - Dataset)
- The paper reports results on the standard full split (6513 training, 497 validating, 2990 testing) and the 1K-A split (9000 training, 1000 testing). (evidence: Notes - Dataset)
- Results are reported for both Text-to-Video and Video-to-Text retrieval directions on MSR-VTT splits. (evidence: Table 1; Table 2)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- The paper uses the MV-test3k split (6,513 train / 497 val / 2,990 test) for evaluation. (evidence: Table 4)
- LAFF achieves an mAP of 0.358 on the MV-test3k split using all features (bow, w2v, gru, clip, bert). (evidence: Table 4)
- The paper also reports results on the MV-test1k split (9k train / 1k test) with an mAP of 0.358. (evidence: Table 7)

## From [[Cross Modal Retrieval with Querybank Normalisation]]
- Used for Text-Video Retrieval experiments with a 1k-A split, showing R@1 of 33.3±0.7 for TT-CE+ (+QB-Norm). (evidence: Table 4)
- Used for Video-Text Retrieval on the full split, showing R@1 of 17.3±0.0 for TT-CE+ (+QB-Norm). (evidence: Table 21)
- Shows a reduction in hubness skewness from 0.939 to 0.509 when using QB-Norm. (evidence: Table 3)

## From [[Bridging Video-text Retrieval with Multiple Choice Questions]]
- The method achieves an R@1 of 26.0 on the MSR-VTT (1K videos) test split in a zero-shot setting. (evidence: Table 1)
- Fine-tuning on MSR-VTT improves performance to an R@1 of 37.6. (evidence: Table 1 (Text-to-Video Retrieval on MSR-VTT (Fine-tune)))

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The paper reports results for Text $ightarrow$ Video R@1 of 53.3% using WTI + ViT-B/16 + QB-Norm. (evidence: Table 4)
- The training data split used is 1k-A (9,000 videos train, 1,000 test). (evidence: Table 4)
- The paper compares its method against CLIP4Clip on this dataset. (evidence: Table 4)

## From [[X-Pool: Cross-Modal Language-Video Attention for Text-Video Retrieval]]
- X-Pool is evaluated on the MSR-VTT dataset, achieving an R@1 of 46.9 with a 9k-Train split. (evidence: Table: MSR-VTT Dataset)
- The online inference strategy for production systems was tested on the MSR-VTT test set. (evidence: Section: Notes -> Online Inference Strategy)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The method achieves a Rank@1 of 55.0% for Text-to-Video retrieval on MSR-VTT. (evidence: Results table)
- The method achieves a Rank@1 of 55.5% for Video-to-Text retrieval on MSR-VTT. (evidence: Results table)

## From [[COTS: Collaborative Two-Stream Vision-Language Pre-Training Model for Cross-Modal Retrieval]]
- COTS achieves state-of-the-art results on text-to-video retrieval on MSR-VTT. (evidence: Summary)
- Comparison to the state-of-the-arts for text-to-video retrieval is reported on MSR-VTT under two splits: the 7K and 1KA splits. (evidence: Table 4)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- CenterCLIP achieves an R@1 of 43.6% on the Text → Video retrieval direction using k-medoids++ with B₆-4,49 configuration. (evidence: Table 3(a))
- The method reduces memory cost by 32% and accelerates inference speed by 6% on MSR-VTT compared to the baseline. (evidence: Notes)
- CenterCLIP uses a training data split of 'training-7K' for its reported results on this dataset. (evidence: Table 3(a))

## From [[CoCa: Contrastive Captioners are Image-Text Foundation Models]]
- CoCa (subset) is evaluated on MSR-VTT Full for zero-shot video-text retrieval. (evidence: Table 5)

## From [[RoME: Role-aware Mixture-of-Expert Transformer for Text-to-Video Retrieval]]
- The 1k-B split uses 6,656 training clips and 1,000 testing clips. (evidence: Notes section, Training Data bullet point.)
- Text-to-video retrieval on the 1k-B split achieves R@1 of 21.1, R@5 of 50.0, R@10 of 63.1, and MdR of 5. (evidence: MSR-VTT Dataset (1k-B Split) table.)
- Text-to-video retrieval on the full split achieves R@1 of 10.7, R@5 of 29.6, R@10 of 41.2, and MdR of 17. (evidence: MSR-VTT Dataset (Full Split) table.)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The paper uses the 'Training-9K' split consisting of 9,000 videos and 180,000 captions for training. (evidence: [[Section 4.1]])
- X-CLIP (ViT-B/32) achieves an R@1 of 46.1 on the Text-to-Video retrieval direction using this split. (evidence: [[Table 1]])
- The optimal temperature parameter ($\tau$) for Softmax was found to be 0.01, achieving specific R@1 scores on this dataset. (evidence: [[Table 9]])

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The model achieves state-of-the-art results on MSR-VTT benchmark. (evidence: Summary section)
- Results for MSR-VTT Text-to-Video Retrieval are reported on the 1K-A test set. (evidence: Results -> MSR-VTT Text-to-Video Retrieval table)
- The model is zero-shot evaluated on MSR-VTT MC Acc. (evidence: Results -> Zero-Shot Downstream Tasks table)

## From [[Expectation-Maximization Contrastive Learning for Compact Video-and-Language Representations]]
- The paper evaluates EMCL-Net on the MSR-VTT dataset using a 1k-A split (9,000 videos for training, 1,000 for testing). (evidence: Table 1 caption and notes)
- Results are reported for text-to-video retrieval directions on MSR-VTT. (evidence: Table 1 rows for MSR-VTT)
- The dataset is used for generalization analysis of EMCL equipped with strong contrastive learning baselines. (evidence: Table 2 caption)
