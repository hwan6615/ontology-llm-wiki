# Ontology-LLM-Wiki

논문을 넣으면 사람 개입 없이 위키(md)와 온톨로지(RDF 그래프)가 만들어지고, 질문하면 둘을 함께 써서 근거와 함께 답하는 검색 시스템입니다. 도메인은 video retrieval 논문 33편이고, 모델은 로컬 9B(qwen3.5:9b) 하나로 돌립니다.

출발점은 Karpathy의 LLM Wiki 패턴(원문, 위키, 스키마 3계층)입니다. 이 프로젝트는 스키마 계층까지 시스템이 스스로 만들 때 무엇이 나아지고 어디서 무너지는지를 측정합니다.

## 무엇을 만들었나

```
논문 추가 -> 추출(모델 1회) -> 이름 묶기, 표 점검(코드) -> 지식 베이스(kb.json, graph.ttl) + 위키 페이지
질문 -> 질의 고르기(모델) -> SPARQL 질의, 위키 페이지 -> 답(모델) -> 근거 붙이기(코드)
```

- **근거는 코드가 붙이고 확인합니다.** 모델은 답에 행 번호만 쓰고, 논문 id와 표 번호는 코드가 질의 결과에서 가져와 붙입니다. 답의 수치와 방법 이름이 그 번호의 행에 없으면 코드가 답에 표시합니다.
- **같은 방법을 논문 사이에서 잇습니다.** 논문마다 SSB, SupportSet, Support-set Bottleneck처럼 다르게 적힌 이름을 표의 인용 번호와 참고문헌 제목으로 묶습니다. 모델을 쓰지 않아 묶은 이유를 보여 줄 수 있습니다.
- **원문에 없는 수치는 넣지 않습니다.** 모델이 읽은 R@1/5/10이 원문의 한 줄에 연달아 있는지 확인하고, 코드 표 읽기와 대조해 R@50을 R@10으로 읽은 것 같은 오독은 비우거나 경고를 붙입니다.
- **확인하기 쉬운 답을 만듭니다.** 더 높은 방법을 물으면 비교 기준값을 답에 붙이고, 인용이 없어 논문 자신의 ablation 변형일 수 있는 행은 목록에서 빼고 이름만 알립니다.
- **화면이 있습니다.** 답의 근거 번호를 누르면 원문 표에서 그 행을 칠해 보여 줍니다.

## 결과

### 검색 시스템과 일반 RAG, 사람 판정 (예비 결과)
관계, 비교, 설명 질문은 공개된 정답이 없어 평가 단계에서 사람이 판정했습니다. 두 조건의 답을 항목(방법 하나, 문장 하나)으로 나눠 합치고, 어느 조건의 답인지 가린 채 원문과 대조했습니다. 원문 표로 확정되는 관계 항목 일부는 코드가 판정했고, 그 표본은 사람이 다시 봐 모두 일치했습니다.

| 조건 | 판정 항목 | 정밀도 | 재현율 |
|---|---|---|---|
| 검색 시스템 (지식 베이스 + 위키) | 66 | 0.75 | **0.80** |
| 일반 RAG (원문 조각 검색) | 32 | 0.64 | 0.33 |

- 질문 10개(관계 4, 비교 4, 설명 2), 항목 105개입니다. 재현율은 두 조건이 말한 맞는 항목을 합친 것 중 각 조건이 찾은 비율입니다.
- 질문 단위로 다시 뽑아 낸 차이의 95% 구간은 재현율 0.25~0.70, 정밀도 -0.11~0.31입니다. 정답을 더 많이 찾는 것은 분명하고, 더 정확한지는 이 표본으로 말할 수 없습니다.
- 검색 시스템의 틀림은 비교 질문에 몰렸습니다. 그중 기준 방법의 결과가 없는데도 상위 행을 나열한 결함은 판정 뒤에 고쳤고, 이 수치에는 반영하지 않았습니다.

### 세 조건 비교, 수치 조회 470문제
Papers with Code의 공개 값으로 코드가 정답을 만들고 채점했습니다. 구축 20편을 넣은 뒤 증분 10편을 더 넣은 결과입니다.

| 조건 | 정확도 | 정답 행이 위키에 남은 비율 |
|---|---|---|
| 1. 일반 RAG | 37.4% | 해당 없음 |
| 2. LLM Wiki (스키마를 텍스트 규칙으로) | 46.8% | 41.6% |
| 3. LLM Wiki + 자동 온톨로지 | 46.0% | 70.5% |

- 논문 단위로 낸 조건 사이 차이의 95% 구간은 모두 0을 포함해 우열은 확정되지 않습니다.
- 조건 3은 표의 행을 더 많이 남겼지만, 행을 받고도 모른다고 답한 경우가 많아 점수로 이어지지 않았습니다.
- 조건 3은 처음 측정 뒤 필드 파서 버그(지표 일부가 사라짐)를 발견해, 파서만 고쳐 다시 잰 값입니다.
- 단일 값 조회에서는 온톨로지의 차이가 드러나지 않아, 관계와 비교 질문에서 쓸모가 있는지 보려고 위의 검색 시스템으로 방향을 바꿨습니다.

## 한계
- 사람 판정은 질문 10개를 판정자 한 명이 했고, 판정자가 개발자 본인입니다(조건 이름은 가렸습니다). 둘 다 놓친 정답은 재현율에 반영되지 않습니다.
- 모델은 로컬 9B 한 종류이고, 같은 모델이 추출과 답을 모두 합니다.
- 논문은 33편이고 한 도메인입니다. PDF에서 온 한 줄짜리 표는 코드로 읽지 못하고, 인용 없이 쓰인 이름은 논문 사이에서 잇지 못하는 경우가 있습니다.
- 답에 붙은 번호의 자료에 그 수치와 방법 이름이 있는지는 코드가 확인하지만, 비교가 성립하는지 같은 뜻의 오류는 확인하지 못합니다.

## 실행
모델은 [Ollama](https://ollama.com)로 로컬에서 돌립니다. RTX 3060 12GB에서 확인했습니다.
```
pip install -r requirements.txt
ollama pull qwen3.5:9b
ollama pull bge-m3
python src/select_papers.py      # 논문 목록 (처음 실행 때 평가 데이터 약 137MB를 받음)
python src/download_papers.py    # 원문 받기
python src/parse_papers.py       # 원문 변환 (arXiv HTML 우선)
python -m unittest discover tests
```

검색 시스템
```
python src/kb_build.py                       # 지식 베이스 만들기 (33편 약 30분)
python src/kb_build.py --build-only          # 저장된 추출 결과로 그래프만 다시 만들기 (모델 없음)
python src/kb_ask.py "Which papers compare against CLIP4Clip?"
python src/kb_ui.py                          # 화면, http://127.0.0.1:8765
```

사람 판정
```
python src/human_eval.py answer --set main   # 두 조건의 답
python src/human_eval.py items --set main    # 항목으로 나누고 합치기
python src/human_eval.py code --set main     # 원문 표로 확정되는 항목은 코드가 판정
python src/human_eval.py subset --every 3    # 판정할 질문을 번호 규칙으로 줄이기 (이번 판정은 30개 중 10개)
python src/human_eval.py serve --set main    # 판정 화면, http://127.0.0.1:8766
python src/human_eval.py report --set main
```

세 조건 비교
```
python src/build_questions.py    # 질문과 정답 (공개 값으로 코드가 만듦)
python src/measure.py            # 세 조건을 차례로 실행, 중단되면 같은 명령으로 이어서
python src/analyze.py
python src/errors.py
```

## 구조
- src/ : 파이프라인 코드. 검색 시스템은 kb_build.py, kb_ask.py, names.py, tables.py, kb_ui.py, 사람 판정은 human_eval.py, 세 조건 비교는 rag.py, wiki.py, onto.py, measure.py
- kb/ : 지식 베이스(kb.json, graph.ttl), 모델의 추출 결과, 점검에 걸려 제외한 결과와 관계
- wiki/ : 모델이 만든 위키 페이지
- eval/ : 논문 목록, 질문과 정답, 사람 판정 질문과 판정 결과(human/), 측정 산출물 보관(archive/)
- schema/ : 수작업 T-box와 SHACL shapes(참고안)
- docs/PLAN.md : 설계, 결정의 이유, 모든 결과와 고친 것의 기록
- raw/ : 원문 (커밋하지 않음)

## 데이터 출처
논문 선정과 평가 정답에는 Papers with Code 아카이브 [pwc-archive/evaluation-tables](https://huggingface.co/pwc-archive/evaluation-tables) (cc-by-sa-4.0)를 사용합니다. 논문 제목과 메타데이터는 arXiv에서 가져옵니다. 이 데이터에서 만든 eval/questions.jsonl은 같은 cc-by-sa-4.0을 따릅니다. 논문 원문은 레포에 넣지 않습니다.

## 라이선스
코드는 MIT 라이선스(LICENSE)입니다. Papers with Code 데이터에서 만든 파일은 cc-by-sa-4.0을 따릅니다.
