# CLIP

Type: Model
Aliases: Contrastive Language-Image Pretraining, WIT-trained CLIP

## From [[A Straightforward Framework For Video Retrieval Using CLIP]]
- The method encodes individual frames of a video using CLIP's visual encoder function $ω(u)$ to obtain image embeddings $w_i ∈ ℝ^{d}$ (where $d=512$). (evidence: Section: Proposed method, Step 2)
- The final model uses CLIP trained on WIT (WebImageText) without finetuning. (evidence: Section: Proposed method, last paragraph)
- The framework leverages the pre-trained language-image model CLIP to obtain video representations without requiring user annotations or parameter finetuning (Zero-Shot). (evidence: Section: Summary)

## From [[MDMMT-2: Multidomain Multimodal Transformer for Video Retrieval, One More Step Towards Generalization]]
- Used as the visual backbone for processing RGB modality frames. (evidence: Section 4.1, Table 3)
- Used as the text backbone for producing text embeddings. (evidence: Section 4.1, Table 3)
