# Cross-attention

Type: method
Aliases: (none)

## From [[CoCa: Contrastive Captioners are Image-Text Foundation Models]]
- CoCa omits cross-attention in the first half of the decoder layers ($n_{uni}$) to encode unimodal text representations. (evidence: Section 3.2)
- The remaining decoder layers ($n_{multi}$) cascade and cross-attend to the image encoder for multimodal representations. (evidence: Section 3.2)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The model calculates similarity scores for cross-grained contrasts such as Video-Word and Sentence-Frame. (evidence: [[Section 3]])
- These cross-grained contrasts involve calculating correlations between coarse-grained and fine-grained features. (evidence: [[Summary]])
- The final similarity score is the average of the four contrastive similarity scores including these cross-grained types. (evidence: [[Section 3]])
