# Cross-entropy loss

Type: method
Aliases: (none)

## From [[CLIP2Video: Mastering Video-Text Retrieval via Image CLIP]]
- The overall loss function is a symmetric cross-entropy loss ($\mathcal{L}_{o}$) combining text-to-video and video-to-text objectives. (evidence: Section: Proposed method)

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- Contrastive learning aligns video and caption representations using cosine similarity and cross-entropy loss within a batch. (evidence: Proposed method - How it works - Framework)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- The paper mentions that the combined loss strategy yields better results than a single loss function, implying comparison with standard losses like cross-entropy. (evidence: Notes (Loss Function))

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The paper mentions Cross-entropy loss as a standard method. (evidence: Proposed method)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The paper lists Cross-entropy loss as an existing method entity, though the specific loss functions used are $L_{hci}$ and $L_{hsm}$. (evidence: Existing pages list)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- The paper mentions Cross-entropy loss as a standard method, though specific usage in CenterCLIP training is implied via baseline comparisons. (evidence: Existing pages list)

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The OCL method uses info-NCE loss, which is a variant or related to cross-modal learning losses often involving cross-entropy concepts in contrastive settings (implied by 'info-NCE' and standard practice, though explicit mention of 'Cross-entropy loss' as a distinct entity isn't in the text, it is a standard method mentioned in the existing pages list). (evidence: Proposed method -> Omnisource Cross-modal Learning (OCL) section)

## From [[DiffusionRet: Generative Text-Video Retrieval with Diffusion Model]]
- The feature extractor is optimized from a discrimination perspective, implying the use of standard discriminative losses like cross-entropy (though explicitly named contrastive/InfoNCE in the text, cross-entropy is the standard baseline for such tasks). (evidence: Proposed method section)
