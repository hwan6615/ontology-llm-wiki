# MSR-VTT

Type: Dataset
Aliases: (none)

## From [[A Straightforward Framework For Video Retrieval Using CLIP]]
- The framework evaluates on MSR-VTT, using test set splits 'Full' (all 2,990 videos) and '1k-A' (1,000 videos). (evidence: Section: Notes, Datasets)
- For datasets with multiple sentences per video (Full MSR-VTT), the minimum rank among all associated sentences to a given video query is used for metrics. (evidence: Section: Notes, Metrics)
- Performance on MSR-VTT Full is affected by sentences describing audio content, unlike MSVD which lacks audio tracks. (evidence: Section: Notes, Audio Limitation)

## From [[MDMMT-2: Multidomain Multimodal Transformer for Video Retrieval, One More Step Towards Generalization]]
- Evaluated using a 'full clean' split which removes videos with duplicates in the test part. (evidence: Section 3.3, Table 12)
- Achieved R@1 of 46.5±0.8 on the full(7k) split with text-to-video retrieval direction. (evidence: Table 11)
