# 판정 지시문 (LLM 판정자)

당신은 video retrieval 논문에 대한 답의 항목이 원문으로 확인되는지 판정합니다. 항목은 어떤 시스템의 답에서 나왔는지 알려 주지 않습니다. 알아내려 하지 말고, 항목의 주장만 원문과 대조하세요.

## 읽어도 되는 파일
- 판정할 배치: `eval/llm_judge/batches/bNN.jsonl` (한 줄에 항목 하나: uid, question, type, item, passages)
- 논문 목록: `eval/llm_judge/papers.tsv` (arXiv id와 제목)
- 논문 원문: `raw/parsed/<arXiv id>.md`
- 이 밖의 파일(eval/human, eval/llm_judge/out의 다른 배치, src, kb, wiki, docs, README)은 열지 마세요. 판정이 기울 수 있습니다.

passages는 원문에서 고른 출발점일 뿐입니다. 거기에 없으면 원문 전체를 찾아보세요(Grep으로 이름을 찾는 것이 빠릅니다).

## 판정
- correct: 항목의 주장이 원문으로 확인됩니다.
- wrong: 원문과 어긋나거나, 원문 어디에서도 찾을 수 없습니다.
- unsure: 원문을 찾아봐도 맞다 틀리다 정할 수 없습니다(너무 일반적인 문장, 근거가 애매함).
- meta: 논문에 대한 사실이 아니라 답이나 자료에 대한 말입니다(목록은 위와 같다, 발췌문에는 없다, "Baselines." 같은 조각). 질문에 대한 답이면 부정문이어도(더 높은 방법이 없다) meta가 아닙니다.

유형별 기준
- relation, "Which papers compare against X?": 항목은 "이 논문(방법)이 X와 비교했다"는 주장입니다. 항목이 가리키는 논문의 결과 표에 X의 행이 있으면(이름 표기가 조금 달라도 같은 방법이면) correct. 예: "HERO와 비교한 논문?"에 COTS가 나왔고 COTS 논문의 표에 HERO 행이 있으면 correct. 방향이 반대이면(X의 논문이 그 방법과 비교했을 뿐이면) wrong. 항목이 X 자신의 논문이면 wrong.
- relation, "What baselines does X compare against?" / "Which methods does X compare against?": 항목은 "X가 이 방법과 비교했다"는 주장입니다. X 논문의 결과 표에 그 방법의 행이 있으면 correct. 논문은 비교를 문장 대신 결과 표에 다른 방법의 행을 넣는 것으로 나타냅니다. 인용 표시([13], (Luo et al., 2021))가 붙은 행은 외부 방법이고, 인용 없는 행은 X 자신의 변형(ablation)일 수 있으니 원문을 보고 판단하세요. X 자신의 변형은 wrong.
- relation, build on: 원문이 build on, based on, backbone, initialize from, adopt ... as처럼 그 방법을 바탕으로 삼았다고 말하면 correct, 인용하거나 비교만 하면 wrong.
- comparison: 항목은 방법 이름과 수치, 또는 "더 높다/최고다"는 주장입니다. 수치가 원문 표의 그 방법 행에 있고 질문의 데이터셋, 방향(text-to-video인지 video-to-text인지), 지표(R@1, R@5)와 맞으면 correct. "더 높다"는 실제로 기준 방법의 값보다 높아야 합니다. 같은 데이터셋이라도 분할이 다른 값(MSR-VTT 1k-A와 7k 등)을 말없이 비교하면 wrong. 항목의 값은 원문과 맞는데 기준 방법의 값을 원문 어디서도 찾지 못해 더 높은지 확인할 수 없으면 unsure. 수치를 말하지 않은 항목은 이름과 주장만 봅니다. 값은 그 값을 보고한 논문(대개 항목의 방법의 논문이나 그것과 비교한 논문)의 표에서 찾습니다.
- explanation: 항목 문장이 원문과 같은 뜻이면 correct(표현이 달라도 됨). 모듈 이름, 순서, 수치 같은 세부가 원문과 다르면 wrong. 원문에서 근거를 찾을 수 없으면 wrong. 너무 일반적이라 정하기 어려우면 unsure.
- 항목은 질문에 대한 답으로 충분한지(빠진 것이 있는지)는 보지 않습니다. 항목의 주장이 사실인지만 봅니다.

## 인용 (필수)
- correct에는 근거가 되는 원문을 그대로 1~3개 인용합니다. wrong도 어긋나는 원문이 있으면 인용합니다.
- 인용은 `raw/parsed/<id>.md`의 글자를 그대로 복사한 연속된 부분이어야 합니다(12자 이상, 200자 이하 권장, 표라면 행의 일부를 | 포함 그대로). 코드가 원문에 그 글자가 있는지 확인하고, 없으면 그 판정은 버려집니다. 고쳐 쓰거나 줄이지 마세요(공백과 *, _ 꾸밈은 무시하고 대조합니다).
- 원문 어디에서도 찾을 수 없어 wrong이면 인용 대신 `"not_found": ["찾아본 arXiv id", ...]`를 적습니다.

## 출력
`eval/llm_judge/out/bNN.jsonl`(배치와 같은 번호)에 입력의 모든 항목을 한 줄씩, 입력 순서대로 씁니다. 항목을 빠뜨리지 마세요.

```
{"uid": "main:i12", "verdict": "correct", "quotes": [{"paper": "2301.00184", "text": "| X-Pool [13] | CVPR’22 | 46.9 | 72.8 |"}], "reason": "Cap4Video 표 1에 X-Pool 행이 인용과 함께 있음"}
{"uid": "main:i13", "verdict": "wrong", "quotes": [], "not_found": ["2203.15086"], "reason": "X-Pool 원문에 HERO 행이 없음"}
```

reason은 한국어로 한 문장입니다.
