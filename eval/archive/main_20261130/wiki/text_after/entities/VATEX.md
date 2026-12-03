# VATEX

Type: dataset
Aliases: (none)

## From [[CLIP2Video: Mastering Video-Text Retrieval via Image CLIP]]
- The paper evaluates CLIP2Video on the VATEX dataset. (evidence: Section: Results - VATEX)
- For VATEX, since test annotations are inaccessible, the validation protocol from HGR is used which includes 1,500 videos for validation and 1,500 for test. (evidence: Section: Notes - Datasets)
- CLIP2Video achieves an R@1 of 57.3 on the VATEX validation protocol in the Text to Video direction. (evidence: Table: VATEX)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- LAFF is evaluated on the split used in HGR [10]. (evidence: Table 7)
- The method achieves an mAP of 0.358 on VATEX using all features (clip-ft, bow, w2v, gru). (evidence: Table 7)

## From [[Cross Modal Retrieval with Querybank Normalisation]]
- Used for Text-Video Retrieval, showing R@1 of 15.1±1.6 for TT-CE+ (+QB-Norm). (evidence: Table 8)
- The training set used is the standard VATEX training set. (evidence: Table 8)

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The best model achieves a Text $ightarrow$ Video R@1 of 65.7% using WTI + ViT-B/16. (evidence: Table 5)
- The training set size is 25,991 videos. (evidence: Table 5)
- The Video $ightarrow$ Text R@10 metric reaches 99.5% for the proposed method. (evidence: Table 5)

## From [[Cap4Video: What Can Auxiliary Captions Do for Text-Video Retrieval?]]
- Cap4Video is evaluated on the Test split of VATEX containing 1,500 videos. (evidence: Table 4 (VATEX))
- Training includes approximately 26K videos of VATEX. (evidence: Notes - Training Data)

## From [[Unified Coarse-to-Fine Alignment for Video-Text Retrieval]]
- The model is trained on 25,991 videos from the VATEX dataset. (evidence: Section: Notes -> Training Data)
- Results are reported on the Evaluation set of VATEX for text-to-video retrieval. (evidence: Table: Text-to-video Retrieval (VATEX row))
- For VATEX, 12 frames are sampled per video during processing. (evidence: Section: Notes -> Frame Sampling)
