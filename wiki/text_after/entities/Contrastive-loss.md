# Contrastive loss

Type: method
Aliases: Cross-modal contrastive loss

## From [[CoCa: Contrastive Captioners are Image-Text Foundation Models]]
- CoCa is pretrained using a weighted sum of contrastive loss and captioning loss. (evidence: Section 3.1 (implied by formula L_CoCa))
- The default weight for contrastive loss ($\lambda_{{Con}}$) is 1.0. (evidence: Section 4.1)

## From [[RoME: Role-aware Mixture-of-Expert Transformer for Text-to-Video Retrieval]]
- The margin ($\Delta$) for contrastive ranking loss is set to 0.2. (evidence: Notes section, Contrastive Loss Margin bullet point.)

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The OCL method uses info-NCE loss to perform contrastive learning. (evidence: Proposed method -> Omnisource Cross-modal Learning (OCL) section)

## From [[Video-Text as Game Players: Hierarchical Banzhaf Interaction for Cross-Modal Representation Learning]]
- The total loss combines cross-modal contrastive loss ($\mathcal{L}_C$). (evidence: [Summary])
