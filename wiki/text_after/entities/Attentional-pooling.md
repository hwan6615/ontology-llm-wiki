# Attentional pooling

Type: method
Aliases: (none)

## From [[CoCa: Contrastive Captioners are Image-Text Foundation Models]]
- CoCa adopts task-specific attentional pooling to customize visual representations for global vs. fine-grained features. (evidence: Section 3.2)
- Attentional poolers use $n_{query}=256$ for generative loss and $n_{query}=1$ for contrastive loss during pretraining. (evidence: Section 3.2)
