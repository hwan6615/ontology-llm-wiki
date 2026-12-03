# DiDeMo

Type: dataset
Aliases: Dialogue for Dense Video Description

## From [[Rudder: A Cross Lingual Video and Text Retrieval Dataset]]
- The paper evaluates the proposed method on this existing benchmark. (evidence: Results - DiDeMo Dataset)
- It is used as a baseline comparison for Text-to-Video and Video-to-Text retrieval tasks. (evidence: Results - DiDeMo Dataset)

## From [[Frozen in Time: A Joint Video and Image Encoder for End-to-End Retrieval]]
- The model achieves an R@1 of 31.0 without GT proposals and 34.6 with GT proposals on the Standard Split. (evidence: DiDeMo Results table)

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- CLIP4Clip achieves state-of-the-art results on DiDeMo. (evidence: Summary section, first paragraph)
- The model is trained using DiDeMo (denoted as 'D' in the TrainD column). (evidence: Notes section, second bullet point)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The model evaluates on DiDeMo using concatenated captions and a traditional split. (evidence: Results - MSR-VTT Full, DiDeMo, Activitynet table)
- CAMoE achieves an R@1 of 43.8% for Text-to-Video Retrieval on DiDeMo. (evidence: Results - MSR-VTT Full, DiDeMo, Activitynet table)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- The paper does not mention DiDeMo. (evidence: N/A)

## From [[Cross Modal Retrieval with Querybank Normalisation]]
- Used for Text-Video Retrieval, showing R@1 of 24.2±0.7 for TT-CE+ (+QB-Norm). (evidence: Table 6)
- Shows a reduction in hubness skewness from 1.21 to 0.39 when using QB-Norm. (evidence: Table 3)

## From [[Bridging Video-text Retrieval with Multiple Choice Questions]]
- The method achieves an R@1 of 16.6 on the DiDeMo (1,000 videos) test split in a zero-shot setting. (evidence: Table 2(c))
- Fine-tuning on DiDeMo improves performance to an R@1 of 21.1. (evidence: Table 2(c) (Text-to-Video Retrieval on DiDeMo (Fine-tune)))

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The paper reports a Text $ightarrow$ Video R@1 of 49.0% using WTI + ViT-B/16. (evidence: Table 5)
- Sentences are concatenated into a single query for the test split. (evidence: Table 5)
- CLIP4Clip achieves a Text $ightarrow$ Video R@1 of 41.4% on this dataset. (evidence: Table 5)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The method achieves a Rank@1 of 52.1% for Text-to-Video retrieval on DiDemo. (evidence: Results table)
- The method achieves a Rank@1 of 54.8% for Video-to-Text retrieval on DiDemo. (evidence: Results table)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- Retrieval is performed with all captions concatenated for the retrieval task. (evidence: [[Table 4]])
- X-CLIP (ViT-B/16) achieves an R@1 of 47.8 on the Text-to-Video retrieval direction. (evidence: [[Table 4]])
- The model uses symmetric InfoNCE loss over a batch of video-text pairs for optimization. (evidence: [[Section 5]])

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The model achieves state-of-the-art results on DiDeMo benchmark. (evidence: Summary section)
- Results for DiDeMo Text-to-Video Retrieval are reported on the Paragraph-to-video retrieval task. (evidence: Results -> DiDeMo Text-to-Video Retrieval table)

## From [[VindLU: A Recipe for Effective Video-and-Language Pretraining]]
- VindLU achieves state-of-the-art results on text-to-video retrieval tasks like DiDeMo. (evidence: Summary)
- Results are reported for DiDeMo with 12 evaluation frames in Table 4. (evidence: Text-to-Video Retrieval - Table 4)

## From [[Cap4Video: What Can Auxiliary Captions Do for Text-Video Retrieval?]]
- Cap4Video is evaluated on the Test split of DiDeMo (1K-A equivalent). (evidence: Table 1 (DiDeMo))
- Training includes specific splits of DiDeMo as described in Section 3.1. (evidence: Notes - Training Data)

## From [[Revisiting Temporal Modeling for CLIP-based Image-to-Video Knowledge Transferring]]
- The model is trained on DiDemo for video-text retrieval tasks. (evidence: Section: Notes -> Training Data)
- For DiDemo, the frame number is set to 64 due to longer video duration. (evidence: Section: Notes -> Frame Number)
- STAN-conv-B/16* achieves a Recall@1 of 54.6 on DiDemo. (evidence: Table: Video-Text Retrieval: DiDemo)

## From [[DiffusionRet: Generative Text-Video Retrieval with Diffusion Model]]
- DiffusionRet achieves an R@1 of 46.7 using the Protocol in [54] for text-to-video retrieval. (evidence: Table 2)
- DiffusionRet achieves an R@1 of 46.2 using the Protocol in [54] for video-to-text retrieval. (evidence: Table A)
- The model is evaluated on DiDeMo as a target domain in out-of-domain retrieval from MSRVTT. (evidence: Out-Domain Retrieval (MSRVTT -> DiDeMo) table)

## From [[Video-Text as Game Players: Hierarchical Banzhaf Interaction for Cross-Modal Representation Learning]]
- The method achieves an R@1 of 46.9 using the protocol in [37] for Text-to-Video retrieval. (evidence: Table 2 (a))
- The method achieves an R@1 of 46.2 using the protocol in [37] for Video-to-Text retrieval. (evidence: Table 2 (b))

## From [[VLAB: Enhancing Video Language Pre-training by Feature Adapting and Blending]]
- VLAB_L achieves 78.2% accuracy on DiDeMo for video question answering. (evidence: Table 1 in Section 4.3)
- VLAB_L achieves 50.3 CIDEr on DiDeMo for video captioning. (evidence: Table 2 in Section 4.3)
- VLAB_L achieves 224.6 (R1+R5+R10) on DiDeMo for text-to-video retrieval. (evidence: Table 3 in Section 4.3)

## From [[Unified Coarse-to-Fine Alignment for Video-Text Retrieval]]
- The model is trained on 8,395 videos from the DiDeMo dataset. (evidence: Section: Notes -> Training Data)
- Results are reported on the Test set of DiDeMo for paragraph-to-video retrieval. (evidence: Table: Text-to-video Retrieval (DiDeMo row))
- For DiDeMo, 64 frames are sampled per video during processing. (evidence: Section: Notes -> Frame Sampling)

## From [[Dual-Modal Attention-Enhanced Text-Video Retrieval with Triplet Partial Margin Contrastive Learning]]
- Evaluated on the Test split using 10k videos for training. (evidence: Table 3)
- The paper reports R@1, R@5, R@10, MdR, MeanR, and rsum metrics on this dataset. (evidence: Table 3)

## From [[Prototype-based Aleatoric Uncertainty Quantification for Cross-modal Retrieval]]
- Training set consists of 10,611 videos with concatenated captions. (evidence: Table 3 (DiDeMo section))
- Testing follows the standard split configuration. (evidence: Table 3 (DiDeMo section))
