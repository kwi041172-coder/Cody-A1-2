✈️ **AI 국내 여행지 추천 및 맛집 가이드 - 스마트 트래블 플래너**

이 프로그램은 **Google Gemini AI**(최신 `google-genai` SDK)와 **Kakao Local API**를 결합하여, 사용자가 원하는 날짜에 딱 맞는 국내 여행지와 실제 맛집 정보를 자동으로 생성해주는 인텔리전트 여행 계획 도우미입니다.

---

📝 1. 프로그램 개요

목적: 특정 날짜의 계절감과 행사를 고려한 최적의 여행지 추천 및 실시간 맛집 정보 제공

주요 기능:

AI 추천: Gemini LLM을 활용해 날짜에 어울리는 도시, 추천 이유, 행사 정보 생성

실시간 데이터: 카카오 API를 통해 해당 도시의 실제 맛집 명칭과 주소 검색

자동 리포트: 분석된 데이터를 보기 쉬운 Markdown 리포트와 분석용 JSON 데이터로 자동 저장

🔑 **2. API 키 설정 방법**

프로그램 실행을 위해 두 가지 API 키가 필요합니다.

### 1️⃣ Google Gemini API 키 발급
1. [Google AI Studio](https://aistudio.google.com/apikey)에 접속
2. "Create API Key" 클릭
3. 생성된 API 키 복사

### 2️⃣ Kakao REST API 키 발급
1. [Kakao Developers](https://developers.kakao.com/)에 가입 및 로그인
2. 새 애플리케이션 등록 (`내 애플리케이션` → `앱 추가`)
3. `REST API 키` 복사 (발급 탭에서 확인 가능)

### 환경 변수 설정 (.env)
프로젝트 루트 폴더에 `.env` 파일을 생성하고 아래 형식을 복사하여 본인의 키를 입력하세요.

```env
LLM_API_KEY=your_gemini_api_key_here
KAKAO_API_KEY=your_kakao_rest_api_key_here
```

⚠️ **3. API 키 보안 주의사항 (필독)**

| 항목 | 설명 |
|------|------|
| 🔒 **공개 금지** | `.env` 파일에는 본인의 소중한 API 키가 포함되어 있습니다. **절대 GitHub, 블로그 등 공용 공간에 업로드하지 마세요.** |
| 🛡️ **Git 관리** | Git을 사용한다면 `.gitignore` 파일에 `.env`를 추가하여 실수로 업로드되는 것을 방지하세요. |
| 🚨 **키 유출 시** | 만약 키가 노출되었다면 **즉시** 해당 서비스 관리 페이지에서 키를 삭제하고 재발급받으세요. |

### .gitignore 예시
```gitignore
.env
.env.local
*.pyc
__pycache__/
.venv/
venv/
results/
```
🚀 **4. 실행 방법**

### 필수 라이브러리 설치
```bash
pip install requests python-dotenv google-genai
```

### 프로그램 실행
터미널에서 아래 명령어를 입력하세요. `-date` 옵션 뒤에 원하는 날짜를 입력합니다.

```bash
# 형식: python travel_planner.py -date "YYYY-MM-DD"
python travel_planner.py -date "2026-12-25"
```
📂 **5. 결과물 확인 방법**

프로그램이 성공적으로 실행되면 `results/` 폴더가 생성되며 다음 두 가지 파일이 저장됩니다.

| 파일명 | 설명 |
|--------|------|
| `YYYY-MM-DD_travel_plan.md` | AI가 작성한 예쁜 여행 계획서입니다. Markdown 뷰어로 보면 이모지와 함께 깔끔한 디자인으로 확인할 수 있습니다. |
| `YYYY-MM-DD_data.json` | AI 추천 내용, Kakao API에서 가져온 맛집 리스트, 에러 로그가 포함된 원본 데이터 파일입니다. |

**예시:**
```
results/
├── 2024-12-25_travel_plan.md  (✅ 예쁜 형식의 여행 계획서)
└── 2024-12-25_data.json       (✅ 구조화된 데이터 원본)
```
🛠️ **기술 스택 및 에러 처리**

| 항목 | 설명 |
|------|------|
| **Language** | Python 3.10+ |
| **LLM SDK** | `google-genai` (최신 Google Gemini API) |
| **Model Candidates** | `gemini-3.6-flash`, `gemini-2.5-flash`, `gemini-2.0-flash` |
| **Location API** | Kakao Local API v2 |

### 에러 처리 전략
- ✅ **API 키 누락**: 사용자 안내 후 프로그램 안전 종료
- ✅ **Kakao API 제한 (403)**: 도시별 대체 맛집 추천 목록 자동 제공
- ✅ **검색 결과 없음**: "현지 관광안내소 참고" 메시지로 우아하게 처리
- ✅ **AI 응답 오류**: 최대 1회 재시도 로직 포함
- ✅ **네트워크 오류**: 타임아웃 설정(20초) 및 명확한 에러 메시지
