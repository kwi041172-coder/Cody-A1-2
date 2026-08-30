import argparse
import json
import os
import re
from datetime import datetime

import requests
from dotenv import load_dotenv
from google import genai

load_dotenv()
GENAI_API_KEY = os.getenv("LLM_API_KEY")
KAKAO_API_KEY = os.getenv("KAKAO_API_KEY")

if not GENAI_API_KEY or not KAKAO_API_KEY:
    print("에러: API 키가 설정되지 않았습니다. .env 파일을 확인하세요.")
    raise SystemExit(1)

client = genai.Client(api_key=GENAI_API_KEY)
MODEL_CANDIDATES = ["gemini-3.6-flash", "gemini-2.5-flash", "gemini-2.0-flash"]


def call_llm(prompt):
    last_error = None
    for model_name in MODEL_CANDIDATES:
        try:
            response = client.models.generate_content(model=model_name, contents=prompt)
            return getattr(response, "text", None) or str(response)
        except Exception as exc:
            last_error = exc
    raise last_error if last_error else RuntimeError("Gemini 호출 실패")


def extract_json(text):
    try:
        if text is None:
            return None

        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE | re.DOTALL)

        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            cleaned = match.group(0)

        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
        return None
    except Exception:
        return None


def validate_recommendation(data):
    if not isinstance(data, dict):
        return False

    required = {"recommended_city", "weather", "events", "reason"}
    if not required.issubset(data.keys()):
        return False

    if not isinstance(data["recommended_city"], str) or not data["recommended_city"].strip():
        return False
    if not isinstance(data["weather"], str) or not data["weather"].strip():
        return False
    if not isinstance(data["events"], list):
        return False
    if not isinstance(data["reason"], str) or not data["reason"].strip():
        return False

    return True


def get_llm_recommendation(date, retry=0):
    prompt = f"""
    사용자가 {date}에 한국 여행을 가려고 합니다.
    해당 시기에 가기 좋은 국내 도시 1곳을 추천하고 정보를 제공하세요.
    반드시 아래 JSON 형식으로만 응답하세요:
    {{
        "recommended_city": "도시이름",
        "weather": "날씨 요약",
        "events": ["행사1", "행사2"],
        "reason": "추천 이유(2-4문장)"
    }}
    """

    try:
        response_text = call_llm(prompt)
        data = extract_json(response_text)
        if not validate_recommendation(data):
            if retry < 1:
                return get_llm_recommendation(date, retry + 1)
            return {"error": "LLM 응답 형식이 올바르지 않습니다."}
        return data
    except Exception as exc:
        return {"error": str(exc)}


def get_popular_dishes(city):
    """API 실패 시 도시 기반 인기 음식 제안"""
    popular_by_city = {
        "강릉": [{"name": "강릉 초당순두부", "address": "강원도 강릉시", "category": "음식점 > 한식 > 두부"},
                 {"name": "안목해변 카페거리", "address": "강원도 강릉시 강문동", "category": "음식점 > 카페"}],
        "서울": [{"name": "명동 맛집거리", "address": "서울 중구 명동", "category": "음식점 > 한식"},
                {"name": "인사동 전통음식점", "address": "서울 종로구 인사동", "category": "음식점 > 한식"}],
        "부산": [{"name": "자갈치시장 회센터", "address": "부산 중구 자갈치", "category": "음식점 > 해산물"},
                {"name": "광복로 맛집거리", "address": "부산 중구 광복로", "category": "음식점 > 한식"}],
        "전주": [{"name": "전주 비빔밥 골목", "address": "전라북도 전주시", "category": "음식점 > 한식 > 비빔밥"},
                {"name": "한옥마을 전통 카페", "address": "전라북도 전주시 완산구", "category": "음식점 > 카페"}],
        "제주": [{"name": "제주 흑돼지 골목", "address": "제주도 제주시", "category": "음식점 > 한식 > 고기"},
               {"name": "서귀포 국밥골목", "address": "제주도 서귀포시", "category": "음식점 > 한식 > 국밥"}],
    }
    return popular_by_city.get(city, [])


def search_kakao_places(city):
    url = "https://dapi.kakao.com/v2/local/search/keyword.json"
    headers = {"Authorization": f"KakaoAK {KAKAO_API_KEY}"}
    params = {"query": f"{city} 맛집", "size": 5}

    try:
        response = requests.get(url, headers=headers, params=params, timeout=20)
        if response.status_code == 200:
            docs = response.json().get("documents", [])
            places = [{
                "name": item["place_name"],
                "address": item["address_name"],
                "category": item["category_name"],
                "url": item["place_url"],
                "x": item["x"],
                "y": item["y"],
            } for item in docs]
            return places, None if places else ([], "검색 결과가 없습니다.")
        elif response.status_code == 403:
            fallback = get_popular_dishes(city)
            if fallback:
                return fallback, "Kakao API 제한 (대체 추천 제공)"
            return [], f"HTTP {response.status_code}"
        return [], f"HTTP {response.status_code}"
    except Exception as exc:
        return [], str(exc)


def generate_final_report(recommend_data, restaurants, date):
    res_text = "\n".join(f"- **{r['name']}** ({r.get('category', '음식점')})\n  📍 {r['address']}" for r in restaurants) if restaurants else "- 📍 실시간 검색 결과가 없으나, 현지 관광안내소나 로컬 블로그에서 추천 맛집을 찾아볼 수 있습니다."

    prompt = f"""
    {date} 여행을 위한 한국 여행 계획서를 Markdown으로 작성해줘.
    화려하지 않지만 실용적이고 보기 좋은 형식으로 작성하세요.


    gi    📍 추천 지역: {recommend_data['recommended_city']}
    🌤️  날씨: {recommend_data['weather']}
    🎉 행사: {', '.join(recommend_data['events'])}
    💡 이유: {recommend_data['reason']}
    🍽️  맛집:
    {res_text}

    # {recommend_data['recommended_city']} 여행 계획서 ({date})

    ## 📌 여행지 소개
    {recommend_data['reason']}

    ## 🌤️  날씨 & 복장 안내
    {recommend_data['weather']}

    ## 🎪 추천 이벤트
    각 행사별로 1-2줄 설명 포함:
    """ + "\n".join(f"- {event}" for event in recommend_data['events']) + f"""

    ## 📅 추천 일정
    ### 🌅 오전 (08:00-12:00)
    (지역 특성에 맞는 오전 활동)

    ### ☀️  오후 (12:00-18:00)
    (지역 특성에 맞는 오후 활동)

    ### 🌙 저녁 (18:00-22:00)
    (행사나 야식 중심 활동)

    ## 🍽️  추천 음식
    {res_text}

    ## 💡 여행 팁
    - 교통: 대중교통 또는 택시 추천
    - 준비물: 계절에 맞는 준비물
    - 예산: 1일 예상 소비량

    ## 🎞️  마무리
    이 여행을 통해 {recommend_data['recommended_city']}의 매력을 충분히 느껴보세요!
    """
    return call_llm(prompt)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-date", required=True, help="여행 날짜 (YYYY-MM-DD)")
    args = parser.parse_args()

    try:
        datetime.strptime(args.date, "%Y-%m-%d")
    except ValueError:
        print("에러: 날짜 형식이 올바르지 않습니다. (YYYY-MM-DD)")
        return

    errors = []
    os.makedirs("results", exist_ok=True)

    print("[1/3] 1차 추천 생성 중(LLM)...")
    rec_data = get_llm_recommendation(args.date)
    if not rec_data or "error" in rec_data:
        print("에러: LLM 추천 생성 실패")
        return

    print(f"    - 추천 도시: {rec_data['recommended_city']}")

    print("[2/3] 맛집 검색 중(Kakao API)...")
    restaurants, err = search_kakao_places(rec_data["recommended_city"])
    if err:
        errors.append({"step": "place_search", "type": "API_ERROR", "message": err})
        print("    - 맛집 검색 오류 발생 (계속 진행)")

    print("[3/3] 최종 리포트 생성 중(LLM)...")
    report_md = generate_final_report(rec_data, restaurants, args.date)

    final_json = {
        "date": args.date,
        "recommendation": rec_data,
        "restaurants": restaurants,
        "errors": errors,
        "generated_at": datetime.now().isoformat(),
    }

    json_path = f"results/{args.date}_data.json"
    md_path = f"results/{args.date}_travel_plan.md"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(final_json, f, ensure_ascii=False, indent=2)

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(report_md)

    print("\n완료! 아래 파일을 확인하세요:")
    print(f"- 원본 데이터: {json_path}")
    print(f"- 여행 리포트: {md_path}")


if __name__ == "__main__":
    main()