# 골드 주석 지침 (초안 v0.1, 2026-11-28)

CapDec, DeCap 파일럿용 초안입니다. 파일럿에서 애매했던 부분을 반영해 확정한 뒤 나머지 골드 8편에 적용합니다.

## 원칙
- 골드는 사람이 원문을 보고 직접 적습니다. LLM으로 값을 만들거나 채우지 않습니다.
- 파이프라인이나 LLM의 추출 결과를 보기 전에 주석합니다.
- 논문에 적힌 내용만 적습니다. 배경지식으로 추측하지 않고, 확인하지 못한 칸은 비워 둡니다.

## 대상 원문
| paper | arXiv 버전 | 파일 (커밋하지 않음) |
|---|---|---|
| CapDec | 2211.00575v1 | raw/2211.00575v1/2211.00575v1.pdf |
| DeCap | 2303.03032v1 | raw/2303.03032v1/2303.03032v1.pdf |

## 파일
| 파일 | 한 줄의 단위 |
|---|---|
| tables.csv | 논문의 표 하나 |
| results.csv | 수치 하나 (표의 칸 하나) |
| entities.csv | 엔티티 하나 |
| pilot_notes.md | 파일럿 기록 |

CSV는 UTF-8로 저장합니다. Excel에서는 CSV UTF-8 형식을 선택합니다.

## 순서
1. 논문의 모든 표를 tables.csv에 적고 주석 대상인지 표시합니다.
2. 대상 표의 수치를 results.csv에 적습니다.
3. results.csv에 나온 방법, 데이터셋, 지표를 entities.csv에 정리합니다.
4. 걸린 시간과 애매했던 점을 pilot_notes.md에 남깁니다.

## 주석 범위
- 포함: 다른 방법과 비교하는 본 결과 표와 cross-domain 표입니다. 해당 표의 모든 행과 모든 지표를 적습니다.
- 제외: ablation 표입니다. 하이퍼파라미터나 구성요소를 바꿔 보는 표가 여기에 해당합니다.
- 판단이 어려운 표(다른 과제, 사람 평가 등)는 in_scope를 ?로 두고 이유를 적은 뒤 파일럿에서 정합니다.
- 평가는 in_scope가 Y인 표만 대상으로 합니다.

## tables.csv
| 열 | 내용 |
|---|---|
| paper | papers.csv의 short_name |
| table | 표 번호 |
| page | PDF 파일 기준 쪽 번호 (1부터) |
| in_scope | Y / N / ? |
| reason | 판단 이유 |

## results.csv
| 열 | 내용 |
|---|---|
| paper | papers.csv의 short_name |
| table | 표 번호 |
| page | PDF 파일 기준 쪽 번호 |
| method_as_written | 표에 적힌 방법 이름 그대로 (인용 번호는 제외) |
| method_id | entities.csv의 id |
| paradigm | text-only / training-free / supervised. 논문에서 확인되지 않으면 비웁니다 |
| train_data | 학습에 쓴 데이터셋 id. 학습 데이터가 없으면 none, 확인하지 못했으면 비웁니다 |
| eval_dataset | 평가 데이터셋 id |
| split | 평가 split 이름. 논문 표기를 따릅니다 |
| metric | 지표 id |
| value | 표에 인쇄된 값 그대로. 반올림하거나 단위를 바꾸지 않습니다 |
| source | proposed (이 논문이 제안한 방법) / reproduced (저자가 직접 다시 실험) / cited (다른 논문의 값을 인용) / unknown |
| variant | 아래 규칙 참고 |
| note | 원문의 설정 표현, 애매한 점 |

### 규칙
- setting은 한 칸에 적지 않고 paradigm, train_data, eval_dataset, split으로 나눠 적습니다.
- in-domain / cross-domain은 적지 않습니다. train_data와 eval_dataset을 비교해 계산합니다. 예를 들어 표에 A→B로 적혀 있으면 train_data는 A, eval_dataset은 B입니다.
- 데이터셋 자체의 split 이름에 in-domain 같은 표현이 있으면 split에 적습니다.
- zero-shot은 paradigm 값으로 쓰지 않습니다. 논문이 그렇게 부르면 note에 원문 표현을 남깁니다.
- variant는 method_id, train_data, eval_dataset, split, metric이 모두 같은데 값이 둘 이상일 때 둘을 구분하는 내용(backbone, 검색 메모리 등)을 적습니다.
- 빈 칸이나 -로 표시된 값은 줄을 만들지 않습니다.
- 같은 값이 여러 표에 나오면 표마다 적습니다.
- 굵은 글씨, 밑줄 같은 강조 표시는 무시합니다.

## entities.csv
| 열 | 내용 |
|---|---|
| type | Method / Dataset / Metric |
| id | 소문자와 하이픈으로 된 고유 이름 (예: method-x) |
| label | 대표 이름 |
| aliases | 논문에 나온 다른 표기. 세미콜론(;)으로 구분합니다 |
| papers | 이 엔티티가 나온 논문. 세미콜론으로 구분합니다 |
| note | 병합이나 분리를 판단한 이유 |

### 규칙
- 표기만 다르고 같은 대상이면 하나의 id를 쓰고 aliases에 추가합니다.
- 구성이 달라 논문이 별도 행으로 비교하는 경우에는 같은 방법의 variant인지, 다른 방법인지 정하고 note에 이유를 적습니다.
- 데이터셋의 split은 별도 엔티티로 만들지 않습니다.
- DeCap에서 CapDec에 이미 나온 대상이 보이면 새 id를 만들지 않고 aliases와 papers를 갱신합니다.
- 두 논문이 같은 대상의 같은 설정에 다른 값을 보고하면 고치지 않고 각각 적은 뒤 pilot_notes.md에 남깁니다.
