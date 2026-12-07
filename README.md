https://juwangoh.github.io/texo-portfolio/

# TEXO — 짜고, 자르고, 새긴다

패션머천다이징및실습(2026-2학기) 데님 브랜드 TEXO 포트폴리오. 가로로 풀리는 원단 롤 스크롤 단일 페이지.

## 구조
- `index.html` — 모든 문구가 HTML에 들어 있음(JS 없이도 읽힘). `tools/sync_content.py`가 `content.json`에서 생성
- `content.json` — 문구·수치 단일 소스. 문구를 바꾸면 `python3 tools/sync_content.py` 실행
- `assets/css/style.css`, `assets/js/main.js` — 바닐라, 의존성 없음
- 폰트 — Pretendard는 jsDelivr dynamic-subset CSS, Syncopate·IBM Plex Mono는 Google Fonts `<link>` (자체 호스팅 없음)
- `assets/img/*.webp` — `python3 tools/build_assets.py`로 `src-assets/`에서 생성 (`assets/img/print/*.jpg`는 PDF 출력용)
- `portfolio.pdf` — 인쇄 스타일시트로 만든 대체본

## 로컬 확인
```
python3 -m http.server 8000
# http://localhost:8000/
```

## 검수
```
python3 tools/check.py          # 따옴표·serif·수치·alt·색·용량
```
레이아웃 점검: `tools/audit.html?w=1440&h=900&beat=3` (헤드리스 크롬 --dump-dom / --screenshot)

## PDF 다시 만들기
```
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer \
  --virtual-time-budget=15000 --print-to-pdf=portfolio.pdf "http://localhost:8000/index.html?print"
```

## 배포
`main`에 푸시하면 `.github/workflows/pages.yml`이 GitHub Pages로 배포한다(`src-assets/` 제외). 저장소 Settings → Pages → Source를 GitHub Actions로 설정.
