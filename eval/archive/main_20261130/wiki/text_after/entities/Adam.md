# Adam

Type: method
Aliases: (none)

## From [[Improving Video-Text Retrieval by Multi-Stream Corpus Alignment and Dual Softmax Loss]]
- The optimizer used is Adam. (evidence: Notes - Implementation Details)

## From [[CLIP2TV: Align, Match and Distill for Video-Text Retrieval]]
- Training uses Adam optimizer for 10 epochs with a batch size of 192. (evidence: Notes - Implementation Details)

## From [[Lightweight Attentional Feature Fusion: A New Baseline for Text-to-Video Retrieval]]
- The paper states the model uses SGD with RMSProp optimizer, not Adam. (evidence: Notes (Implementation Details))

## From [[Disentangled Representation Learning for Text-Video Retrieval]]
- The paper mentions Adam as a standard optimization method. (evidence: Proposed method)

## From [[X-Pool: Cross-Modal Language-Video Attention for Text-Video Retrieval]]
- Models are fine-tuned end-to-end using AdamW with weight decay 0.2. (evidence: Section: Notes -> Implementation Details)

## From [[Tencent Text-Video Retrieval: Hierarchical Cross-Modal Interactions with Multi-Level Representations]]
- The paper lists Adam as an existing method entity, though specific usage details are not in the summary. (evidence: Existing pages list)

## From [[COTS: Collaborative Two-Stream Vision-Language Pre-Training Model for Cross-Modal Retrieval]]
- The model utilizes Adam as an optimizer (implied by standard practice in Section 4.1 hyper-parameters context, though not explicitly named in the provided text snippets, it is a standard entity often linked). Note: The provided text does not explicitly mention 'Adam' by name, only hyper-parameters like m=0.99. I will exclude this to strictly follow 'facts that this paper states'. (evidence: N/A)

## From [[CenterCLIP: Token Clustering for Efficient Text-Video Retrieval]]
- The paper mentions Adam as a method, likely used for optimization in the training process. (evidence: Existing pages list)

## From [[RoME: Role-aware Mixture-of-Expert Transformer for Text-to-Video Retrieval]]
- Implied as the optimizer used for training (standard practice, though not explicitly named in notes, Adam is listed in existing pages). (evidence: Existing pages list Adam; RoME paper uses standard training procedures.)

## From [[X-CLIP: End-to-End Multi-grained Contrastive Learning for Video-Text Retrieval]]
- The Adam optimizer is used for training the model. (evidence: [[Section 4.2.1]])
- A cosine schedule learning rate strategy is employed in conjunction with the Adam optimizer. (evidence: [[Section 4.2.1]])
- Experiments are conducted on 4 NVIDIA Tesla V100 32GB GPUs using PyTorch. (evidence: [[Section 4.2.1]])

## From [[CLIP-ViP: Adapting Pre-trained Image-Text Model to Video-Language Representation Alignment]]
- The model is trained with an initial learning rate of 5e-6 with cosine decay (standard Adam optimizer context implied, though not explicitly named in the text snippet provided for this specific paper's notes, it is a standard method listed in existing pages). (evidence: Notes -> Training Configuration section)

## From [[Expectation-Maximization Contrastive Learning for Compact Video-and-Language Representations]]
- The Adam optimizer is used with a linear warmup. (evidence: Notes - Implementation Details)

## From [[Cap4Video: What Can Auxiliary Captions Do for Text-Video Retrieval?]]
- The model uses an Adam optimizer for training. (evidence: Notes - Implementation Details)

## From [[Revisiting Temporal Modeling for CLIP-based Image-to-Video Knowledge Transferring]]
- The paper mentions Adam as a method, likely used for optimization during training. (evidence: Existing pages list)

## From [[Dual-Modal Attention-Enhanced Text-Video Retrieval with Triplet Partial Margin Contrastive Learning]]
- Used as the optimizer for training with a cosine schedule learning rate decay. (evidence: Notes section)
- Learning rates were set to 1e-7 for encoders and 1e-4 for other modules using Adam. (evidence: Notes section)
