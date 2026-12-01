# EXAONE + Tavily 전환

실제 분석은 프로젝트 루트의 `.env`에 키를 넣고 실행합니다.

    EXAONE_API_KEY=발급받은_엑사원_키
    TAVILY_API_KEY=발급받은_Tavily_키
    py server.py

선택 환경변수: EXAONE_MODEL (기본값 k-exaone_v2.5). 셸에 같은 변수가 있으면 셸 값이 우선합니다.
`.env`는 Git에서 제외합니다. 키를 커밋하거나 프론트 코드에 넣지 마세요.

기본 화면은 로컬 백그라운드 `/api/jobs` 조사 하네스를 사용합니다. 본문 입력은 URL 추출을 생략하고, URL 입력은 Tavily로 원문 추출을 먼저 시도합니다. 결과의 version: 1 형식과 브라우저 개인 기록은 유지합니다.
검색된 URL만 출처로 채택합니다. 인용 구절이 저장 문서에 실제 있는지 Python이 검사하고, 별도 EXAONE 호출이 주장·인용·입장 연결을 검토합니다. 사실 자체의 진위를 판정하지 않습니다.

API 응답을 대체한 단위 테스트: `py -m unittest test_server.py test_local_http.py test_job_store.py test_harness.py`. 실제 API로 연합뉴스 기사 1건을 분석했고 쟁점 2개와 관점 4개의 표시를 확인했습니다. 이 사례만으로 분석 정확도를 평가할 수는 없습니다.

공식 문서:
- https://docs.exaone.ai/ko/docs/k-exaone-2.5
- https://docs.tavily.com/documentation/api-reference/endpoint/search
- https://docs.tavily.com/documentation/api-reference/endpoint/extract

외부 요청 제한: EXAONE 계획 180초, 쟁점별 초안·검토 360초, Tavily 90초. 429는 최대 2회 재시도하며 Retry-After가 20초보다 크면 즉시 RATE_LIMITED로 안내합니다. 단계와 경과 시간만 로그에 기록하며 키·본문·API 응답은 기록하지 않습니다.

## 빠른 데모 분석

레거시 `POST /api/analyze`만 쓰는 빠른 데모 경로입니다. 기본 UI는 이 경로를 호출하지 않습니다.

## 조사 하네스

각 쟁점마다 같은 질문에 대한 실질적으로 다른 주장 두 개를 조사합니다. A/B는 검색 경로를 구분하는 내부 ID입니다. 최종 주장에는 찬성·반대 같은 분류명을 붙이지 않고, 발언자나 기관이 실제로 제시한 입장을 문장으로 정리합니다. 각 주장별로 뉴스 검색과 공식·1차 자료 검색을 수행합니다. 최대 2개 쟁점, 8회 고급 검색, 관점별 최대 3개 출처이며 선택 URL은 쟁점별 배치 본문 추출을 시도합니다.
인용과 출처 연결을 통과한 논리만 보여줍니다. 한쪽의 근거가 없으면 주장을 만들지 않고 자료 부족으로 표시합니다. SQLite 체크포인트는 재개 시 완료된 검색·추출을 재사용합니다. 출처 수는 서로 다른 URL 기준이며 같은 원자료를 재인용한 자료의 독립성이나 주장의 사실 여부를 보장하지 않습니다.

각 쟁점의 문맥 검토에서 두 의견이 같은 질문에 대해 실질적으로 다른지도 확인합니다. 구분이 확인되지 않으면 두 번째 의견은 표시하지 않고 안내합니다. LLM 검토는 오류 가능성이 있으므로 출처와 근거의 정확성을 보장하지 않습니다. 새 검토는 `v4_review` 체크포인트를 사용하며 이미 완료된 기록은 자동으로 바뀌지 않습니다. 사람의 원문 대조 기준은 [분석 결과 점검](docs/analysis-evaluation.md)을 참고하세요.
