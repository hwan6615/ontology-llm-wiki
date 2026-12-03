# WebVid-2M

Type: dataset
Aliases: WebVid 2 Million, Webvid10M

## From [[Frozen in Time: A Joint Video and Image Encoder for End-to-End Retrieval]]
- The dataset consists of 2.5 million video-text pairs scraped from the web. (evidence: Notes section: 'WebVid-2M Dataset' paragraph)
- It contains manually generated captions and is noted to be an order of magnitude smaller than HowTo100M in terms of paired clip-captions. (evidence: Notes section: 'WebVid-2M Dataset' paragraph)
- The dataset has an average duration of 18 seconds per clip. (evidence: Notes section: 'Dataset Statistics' paragraph)

## From [[CLIP4Clip: An Empirical Study of CLIP for End to End Video Clip Retrieval]]
- The model is trained using WebVid-2M (denoted as part of 'CW' which denotes CC3M plus WebVid-2M). (evidence: Notes section, second bullet point)

## From [[Bridging Video-text Retrieval with Multiple Choice Questions]]
- The model is jointly pre-trained on WebVid-2M with 2.5M video-text pairs. (evidence: Notes)
- WebVid-2M is used as part of the training data for all reported results. (evidence: Multiple tables (e.g., Table 1))

## From [[VindLU: A Recipe for Effective Video-and-Language Pretraining]]
- The 5M pretraining corpus consists of WebVid-2M and CC3M. (evidence: Notes - Pretraining Data Composition)
- WebVid-10M (excluding the 2M from WebVid-2M) is added to form the 25M corpus. (evidence: Notes - Pretraining Data Composition)

## From [[VLAB: Enhancing Video Language Pre-training by Feature Adapting and Blending]]
- The models were trained on Webvid10M as part of the 26M data points. (evidence: Notes section (Training Data Composition))
- Default training involved 10 epochs on Webvid10M. (evidence: Notes section (Training Epochs))
