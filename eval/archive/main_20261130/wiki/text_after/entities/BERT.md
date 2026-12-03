# BERT

Type: model
Aliases: Bidirectional Encoder Representations from Transformers

## From [[MDMMT: Multidomain Multimodal Transformer for Video Retrieval]]
- The model uses a pretrained BERT model for text encoding. (evidence: Text Encoding)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The semantic side uses Bert pre-trained by CLIP to encode nouns and verbs. (evidence: Proposed method - CAMoE (Corpus Alignment network with single gate Mixture-of-Experts) - Semantic Side)
- The learning rate of Bert is set to 1e-7 in the implementation details. (evidence: Notes - Implementation Details)

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- The text encoder uses a BERT-like transformer from CLIP. (evidence: Proposed method - How it works - Framework)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- BERT features are used as one of the input features for LAFF. (evidence: Table 4, Table 7)
- BERT is ranked as the lowest text feature with a weight of 4.0% on the MV-test3k test set. (evidence: Notes (Interpretability))

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The text encoder uses BERT-BASE. (evidence: Proposed method)
- It is part of the Bi-Encoder architecture initialized from CLIP. (evidence: Proposed method)

## From [[VindLU: A Recipe for Effective Video-and-Language Pretraining]]
- The text encoder uses the first 9 layers of BERT-base. (evidence: Notes - Model Architecture)
- Multimodal fusion module uses the last 3 layers of BERT-base. (evidence: Notes - Model Architecture)
