#!/usr/bin/env python3
"""TEXO portfolio 검수 (PLAN 6·7장). 실행: python3 tools/check.py  → 실패 시 exit 1"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
CSS = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
JS = (ROOT / "assets/js/main.js").read_text(encoding="utf-8")
CONTENT = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))

PALETTE = {"#1F2F4A", "#2E4A7A", "#5F7FA8", "#A9BCD4", "#EDE4D3", "#B5795A", "#3D5AFE",
           "#FAF8F4", "#F2EEE7"}  # v2 2톤 화이트: RAW WHITE · ECRU TINT
fails, notes = [], []


def ok(cond, msg):
    (notes if cond else fails).append(("OK  " if cond else "FAIL") + "  " + msg)


class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.text = []
        self.attrs = []
        self.imgs = []
        self.urls = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "img":
            self.imgs.append(a)
        for k in ("alt", "aria-label", "title", "content"):
            if a.get(k) and not (tag == "meta" and a.get("name") == "viewport"):
                self.attrs.append(a[k])
        for k in ("src", "href"):
            if a.get(k):
                self.urls.append(a[k])

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1

    def handle_data(self, d):
        if not self.skip:
            self.text.append(d)


v = Visible()
v.feed(HTML)
body_text = "".join(v.text)
flat = re.sub(r"\s+", " ", body_text)
visible_all = body_text + "\n" + "\n".join(v.attrs)

# 1. 따옴표
sq = re.findall(r"['‘’]", visible_all)
ok(not sq, f"작은따옴표 0개 (찾음 {len(sq)})")
dq = re.findall(r"(?<![\d/])[\"“”]|[“”]", visible_all)  # v5: 생산지시서 시방의 인치 표기(1/4\" · 1\")는 따옴표가 아님
ok(not dq, f"큰따옴표 0개 (찾음 {len(dq)})")
css_content = re.findall(r"content:\s*([\"'])(.+?)\1", CSS)
ok(not css_content, f"CSS content로 넣은 글자 0개 (찾음 {len(css_content)})")

# 1-2. 헤드라인 물음표 0개 (v2 주장형 헤드라인, rules C4)
heads = [CONTENT["intro"]["question"]] + [c["question"] for c in CONTENT["chapters"] if not c.get("bridge")]
html_heads = [re.sub(r"<[^>]+>", "", h) for h in re.findall(r"<h[12][^>]*>(.*?)</h[12]>", HTML, re.S)]
qm = [h for h in heads + html_heads if re.search(r"[?？]", h)]
ok(not qm, f"헤드라인 물음표 0개 (content {len(heads)}개 + HTML h1/h2 {len(html_heads)}개, 찾음 {qm[:3]})")

# 1-3. 글자 크기 13px 미만 0개 (v4: 라벨 13px 이상, PLAN-v4 1절)
small = [m for m in re.findall(r"font-size:\s*(\d+(?:\.\d+)?)px", CSS) if float(m) < 13]
ok(not small, f"CSS 글자 크기 13px 미만 0개 (찾음 {small})")

# 1-4. v3 새 필드 렌더 (PLAN-v3 3절)
n_lens = sum(1 for c in CONTENT["chapters"] if c.get("lens"))
ok(n_lens == 9 and HTML.count('class="lens"') == n_lens, f"강의 렌즈 lens 9개 렌더 (content {n_lens}, HTML {HTML.count('class=' + chr(34) + 'lens' + chr(34))})")
n_md = len(CONTENT["ending"].get("md_system", {}).get("steps", []))
ok(n_md == 9 and HTML.count('class="mds-cell ') == n_md, f"MD SYSTEM 9칸 렌더 (content {n_md}, HTML {HTML.count('class=' + chr(34) + 'mds-cell ')})")
ok('id="lens-btn"' in HTML and 'aria-pressed' in HTML, "LENS 버튼(aria-pressed) 있음")
ok('id="hem"' in HTML and 'role="button"' in HTML, "Ch4 밑단 접기(role=button) 있음")

# 1-5. v4 새 키 렌더 (PLAN-v4 3절)
def chap(n):
    return next(c for c in CONTENT["chapters"] if c.get("n") == n)
env = chap(1).get("environment", {}).get("rows", [])
ok(len(env) == 6 and len(re.findall(r'class="env-r[ "]', HTML)) == len(env) and all(r["fact"] in flat and r["figure"] in flat for r in env),
   f"Ch1 외적 환경 6행 렌더 (content {len(env)}, HTML {len(re.findall(r'class=.env-r[ .]', HTML))})")
bi = chap(4).get("bi_parts", [])
ok(len(bi) == 6 and HTML.count('class="bi-k"') == 6, f"Ch4 BI 구성요소 6칸 렌더 (content {len(bi)}, HTML {HTML.count('class=' + chr(34) + 'bi-k' + chr(34))})")
lu = chap(7).get("lineup", [])
ok(len(lu) == 5 and HTML.count('class="lu-g num"') == 5 and len(re.findall(r'class="lu-c[ "]', HTML)) == 5, f"Ch7 라인업 5열(큰 숫자 4 + 전략 1, 버튼) 렌더 (content {len(lu)}, HTML {HTML.count('class=' + chr(34) + 'lu-g num' + chr(34))})")
pr = chap(8).get("price_range", {})
n_ld = len(re.findall(r'class="ld-r[ "]', HTML))
ok(len(pr.get("rows", [])) == 6 and n_ld == 6 and 'id="ch-8-2" data-beat' in HTML and all(r["item"] in flat for r in pr["rows"]),
   f"새 비트 08.2 가격 사다리 6행 렌더 (HTML {n_ld})")
ok(not CONTENT["meta"].get("category") or CONTENT["meta"]["category"] in flat, "AT A GLANCE 카테고리 한 줄")
ok(HTML.count('class="band band-top') >= 12 and HTML.count('class="band band-bot') >= 12 and HTML.count('class="tab"') >= 12,
   f"상·하단 메타 띠 + 블루 탭 (top {HTML.count('band-top')}, bot {HTML.count('band-bot')}, tab {HTML.count('class=' + chr(34) + 'tab' + chr(34))})")
ok(HTML.count('class="hand-c"') == 1, "손 흔적 SVG는 사이트 전체 1곳")
ok(HTML.count('<ol class="works">') == 1 and len(re.findall(r'<ol class="works">(.*?)</ol>', HTML)[0].split("<li>")) - 1 == 5, "엔딩 썸네일 줄 5장")

# 1-6. v5 (docs/PLAN-v5.md)
ok("김송미" not in HTML and "교수" not in flat, "교수 표기 0개")
ok('class="bolt' not in HTML and "setBolt" not in JS and ".bolt" not in CSS, "인트로 볼트 삭제(HTML · JS · CSS)")
ok(not CONTENT["intro"].get("question") and 'class="intro-q"' not in HTML, "인트로 질문 빈 문자열 → 렌더 안 함")
bg = CONTENT["intro"].get("bg")
ok(bool(bg) and 'class="hero-img"' in HTML and bg["alt"] in visible_all and all((ROOT / f"assets/img/hero-bg-{w}.webp").exists() for w in (1000, 1600)),
   "인트로 배경 webp 1600/1000 + alt")
ok("src-assets/" not in re.sub(r"<!--.*?-->", "", HTML), "index.html이 src-assets/를 참조하지 않음")
br = next(c for c in CONTENT["chapters"] if c.get("bridge"))
order = [m.group(1) for m in re.finditer(r'<(?:article|section|header|aside)[^>]*\sid="([^"]+)"[^>]*data-beat', HTML)]
ok("laser" in order and order.index("laser") + 1 == order.index("ch-9") and all(r["k"] in flat and r["laser"] in flat for r in br["laser"]["compare"]),
   f"레이저 비트가 Ch9 바로 앞 + 비교 4행 (순서 {order})")
ok(order[-2:] == ["targets", "sim"] and all(r["texo"] in flat and r["why"] in flat for r in CONTENT["md_targets"]["rows"]), "MD 목표치 6행 + 시뮬레이터가 엔딩 앞")
c9 = chap(9)
ok(all(x in flat for x in c9["selection"]["rows"]) and c9["selection"]["cost"] in flat, "Ch9 왜 이 코트인가 3줄 + cost")
ok(all(x in flat for x in c9["spec_notes"]), "Ch9 생산지시서 시방 7줄이 HTML 글자")
all_boards = [b for c in CONTENT["chapters"] for b in (c.get("boards") or []) + ((c.get("price_range") or {}).get("boards") or [])]
stems = [Path(b).stem for b in all_boards]
ok(len(set(stems)) == 17 and all(f'data-full="assets/img/boards/{s}.webp"' in HTML and (ROOT / f"assets/img/boards/{s}.webp").exists() and (ROOT / f"assets/img/boards/{s}-t.webp").exists() for s in stems)
   and all(CONTENT["board_labels"][s] in visible_all for s in stems),
   f"원본 장표 17장 썸네일 + 라이트박스 원본 (찾음 {len(set(stems))})")
ok('<dialog class="lb" id="lb"' in HTML and "showModal" in JS and "lbShow(lbAt - 1)" in JS and "lbShow(lbAt + 1)" in JS, "라이트박스 dialog (Esc는 dialog 기본, 이전/다음)")
nacts = len(CONTENT.get("acts", []))
ok(nacts == 3 and HTML.count('class="panel act"') == nacts and all((ROOT / a["img"]).exists() for a in CONTENT["acts"]),
   f"막 표지 {nacts}장(v6 4막 구조: 02 브랜드 기획 · 03 상품 기획 · 04 생산, 블루 면은 막 표지만)")
ok('id="unroll"' not in HTML and "unroll" not in JS and ".unroll" not in CSS and "lkx" not in JS, "v6 셀비지 두루마리 · 보조 연결 삭제")
ok('id="sim"' in HTML and HTML.count('class="sim-in" type="range"') == 3 and all(f'id="sim-o-{k}"' in HTML for k in ("tag", "full", "sale", "carry", "gm")), "MD 시뮬레이터 슬라이더 3 · 출력 5")
ok(len(re.findall(r'data-beat[^>]*', HTML)) == len([m for m in re.finditer(r'<(?:article|section|header|aside)[^>]*\sid="[^"]+"[^>]*data-beat', HTML)]), "모든 비트에 #id (딥 링크)")
ok('id="lk45"' in HTML and "clipPath = 'path(" not in JS, "Ch4→Ch5 연결 레이어(v6: 짜임 clip-path 삭제)")
ok(CONTENT["ending"].get("pdf_note", "x") in flat, "엔딩 PDF 정지 캡처 한 줄")
# ---- v7 (docs/PLAN-v7.md §2 · §3 · §8 · §9)
ls_ = CONTENT.get("line_sheet", {}); sts = ls_.get("styles", [])
ok(order.index("ch-8-2") + 1 == order.index("ch-8-3") and order.index("ch-8-3") + 1 == order.index("ch-8-4") and order.index("ch-8-4") + 1 == order.index("act-4")
   and 'data-sub="8.3"' in HTML and 'data-sub="8.4"' in HTML, "v7 08.3 라인시트 · 08.4 가격 표가 08.2 뒤 · 04 생산 막 앞")
grp = {g: len(re.findall(r'<li class="ls-h[^"]*" data-g="' + re.escape(g) + '"', HTML)) for g in ("BASIC", "N/BASIC", "TREND", "ACC", "전략")}
ok(len(sts) == 15 and len(re.findall(r'<li class="ls-h[ "]', HTML)) == 15 and grp == {"BASIC": 4, "N/BASIC": 5, "TREND": 3, "ACC": 2, "전략": 1},
   f"v7 행거 15벌 · 구분 4/5/3/2/1 (찾음 {grp})")
ok(HTML.count('class="ls-tab"') == 6 and HTML.count('id="ls-folder"') == 1 and ls_["folder"] in flat, "v7 구분 필터 탭 6 + 인디고 폴더")
ok(len(re.findall(r'<tr class="ps-r" id="ps-r-', HTML)) == 15 and len(re.findall(r'<tr class="ps-r" id="ps-c', HTML)) == 6
   and len(re.findall(r'class="ps-sort" type="button" data-k="(?:cost|price|mu)"', HTML)) == 3, "v7 가격 표 15행 + 경쟁사 6행, 정렬 머리 3(원가 · 판매가 · 마크업률)")
ok("X 레이저 스트레이트" in flat and "블랙 스트레이트 ·" not in flat and "247,600" in flat and "699,000" in flat and not any("블랙" in s_["name"] for s_ in sts),
   "v7 블랙 스트레이트 → X 레이저 스트레이트, 코트 원가 247,600 · 판매가 699,000")
ref_ok = [s_["ref"] for s_ in sts if not s_.get("img") and not (ROOT / f"assets/img/refs/{s_['ref']}-t.webp").exists() and f'data-ref="{s_["ref"]}"' in HTML and 'ls-ph' not in HTML]
ok(not ref_ok, f"v7 레퍼런스 사진 webp 또는 도식 플레이스홀더 (빠짐 {ref_ok})")
ok('id="wm-dots"' in HTML and "wm-dots" in JS and "IntersectionObserver" in JS, "v7 인트로 하프톤 워드마크 캔버스(화면 밖 정지)")
ok("출처" not in re.sub(r'<section[^>]*id="ch-8-4".*?</section>', "", re.search(r'<section[^>]*id="ch-8-3".*?</section>', HTML, re.S).group(0), flags=re.S), "v7 라인시트 화면에 사진 출처 없음")

# 2. serif
serif_hits = []
for name, src in (("css", CSS), ("html", HTML), ("js", JS)):
    for m in re.finditer(r"(?i)(?<!sans-)serif", src):
        serif_hits.append(f"{name}:{src[max(0, m.start()-20):m.end()]!r}")
ok(not serif_hits, f"serif 0개 {serif_hits[:3]}")

# 3. 수치 (brief 6-3)
NUMS = ["48.4", "44.5", "66%", "39%", "47%", "87%", "10억", "25 STYLES", "7,520", "6.11억", "15 STYLES",
        "4,060", "₩699,000", "247,600", "64.6%", "−53", "−68%", "15~47%", "50", "PCS", "4%"]
missing = [n for n in NUMS if n not in flat]
ok(not missing, f"핵심 수치 {len(NUMS)}개 표기 (누락 {missing})")

# 4. content.json 문구가 그대로 들어갔는지
def strings(o, path=""):
    if isinstance(o, dict):
        for k, val in o.items():
            if k.startswith("_") or k in ("src", "type", "data", "ratio", "groups", "rows", "x", "y", "self",
                                         "n", "kind", "bridge", "total", "fw", "pdf", "points", "axes",
                                         # v5 구조 키(경로 · 좌표 · 코드 · 계산값): 글자로 렌더하지 않음. board_labels는 아래 alt 검사
                                         "boards", "from", "box", "img", "before", "codes", "lines", "board_labels",
                                         "hl", "bi_hl", "lineup_hl", "key", "k", "inputs", "outputs",
                                         # v7 라인시트 구조 키(사진 id · 행거 모양 · 뒷판 경로)
                                         "ref", "kind", "back"):
                continue
            yield from strings(val, f"{path}.{k}")
    elif isinstance(o, list):
        for i, val in enumerate(o):
            yield from strings(val, f"{path}[{i}]")
    elif isinstance(o, str):
        yield path, o

# v3 지시서(docs/PLAN-v3.md) 필드: v2 단계에서는 아직 렌더하지 않음. v3 구현 때 이 목록을 비우고 렌더 검사를 켠다
V3_PENDING = ()  # v3 렌더 완료(2026-12-08): lens · md_system
pending = [path for path, _ in strings(CONTENT) if any(f".{k}" in path for k in V3_PENDING)]
if pending:
    notes.append(f"NOTE  v3 대기 필드 {len(pending)}개는 문구 검사에서 뺌 ({', '.join(V3_PENDING)}) — PLAN-v3에서 렌더")
need = []
for path, s in strings(CONTENT):
    if path in pending:
        continue
    plain = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    plain = re.sub(r"\s+", " ", plain)
    if path.endswith(".alt"):
        if plain not in visible_all:
            need.append(path)
    elif plain not in flat:
        need.append(path)
ok(not need, f"content.json 문구 원문 그대로 ({len(need)}개 불일치: {need[:5]})")
strong_src = sum(len(re.findall(r"\*\*(.+?)\*\*", s)) for _, s in strings(CONTENT))
strong_html = len(re.findall(r"<strong>", HTML))
ok(strong_src == strong_html, f"강조 **x** → <strong> {strong_src}/{strong_html}")

# 5. img alt
no_alt = [i.get("src") for i in v.imgs if not (i.get("alt") or "").strip() and i.get("aria-hidden") != "true"]  # v5 막 표지 배경은 장식(aria-hidden, alt="")
ok(not no_alt, f"모든 img alt 있음 ({len(v.imgs)}개, 없음 {no_alt})")
lazy_missing = [i.get("src") for i in v.imgs if i.get("loading") != "lazy" and i.get("fetchpriority") != "high"]  # v5 인트로 배경만 즉시
ok(not lazy_missing, f"이미지 lazy 로드 ({lazy_missing})")

# 6. 상대경로 (Pages 하위 경로)
abs_urls = [u for u in v.urls if u.startswith("/") and not u.startswith("//")]
ok(not abs_urls, f"루트 절대경로 0개 {abs_urls}")
css_abs = re.findall(r"url\(\s*[\"']?/(?!/)", CSS)
ok(not css_abs, "CSS url() 상대경로")
for u in v.urls:
    if u.startswith(("http", "#", "mailto")):
        continue
    if not (ROOT / u.split("?")[0]).exists():
        fails.append(f"FAIL  링크 대상 없음: {u}")

# 7. 디자인 규칙
ok(not re.search(r"gradient\(", CSS), "그라디언트 0개")
ok(not re.search(r"box-shadow|text-shadow|drop-shadow", CSS), "그림자 0개")
hexes = {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}\b", CSS)}
ok(hexes <= PALETTE, f"CSS 색은 BI 팔레트만 (밖: {sorted(hexes - PALETTE)})")
rgb = re.findall(r"rgba?\(", CSS)
ok(not rgb, "rgb()/rgba() 색 0개")

# 8. 용량
def kb(p):
    return p.stat().st_size / 1024

deploy = [p for p in ROOT.rglob("*") if p.is_file()
          and not any(part in ("src-assets", "tools", "docs", ".git", ".github") for part in p.relative_to(ROOT).parts)
          and p.name not in (".gitignore", ".DS_Store")]
total = sum(kb(p) for p in deploy)
site_total = sum(kb(p) for p in deploy if p.name != "portfolio.pdf" and "print" not in p.parts)
imgs = sum(kb(p) for p in (ROOT / "assets/img").glob("*.webp"))
fonts = sum(kb(p) for p in (ROOT / "assets/fonts").glob("*")) if (ROOT / "assets/fonts").exists() else 0
ok(fonts <= 60, f"자체 호스팅 폰트 woff2 60KB 이하 (assets/fonts {fonts:.0f}KB)")
ok("pretendardvariable-dynamic-subset" in HTML and "cdn.jsdelivr.net" in HTML,
   "Pretendard는 jsDelivr dynamic-subset <link>로 로드")
ok("fonts.googleapis" not in HTML and CSS.count("@font-face") == 1, "Syncopate 자체 호스팅 @font-face 1개, Google Fonts 링크 없음")
plex = [n for n, src in (("html", HTML), ("css", CSS), ("js", JS)) if re.search(r"(?i)plex|monospace", src)]
plex += [p.name for p in (ROOT / "assets/fonts").glob("*Plex*")]
ok(not plex, f"IBM Plex Mono 완전 제거 (남음 {plex})")
syn = re.findall(r"font-family:\s*var\(--wm\)", CSS) + re.findall(r'font-family="Syncopate', HTML)
ok(len(syn) == 2, f"Syncopate는 TEXO 로고 2곳만(워드마크 · 어원 SVG, v5 볼트 삭제, 찾음 {len(syn)})")
core = kb(ROOT / "index.html") + kb(ROOT / "assets/css/style.css") + kb(ROOT / "assets/js/main.js")
eager_imgs = sum(kb(ROOT / i["src"]) for i in v.imgs if i.get("loading") != "lazy")
GOOGLE_EST = 0  # 폰트는 자체 호스팅(Syncopate) + Pretendard CDN
# Pretendard dynamic-subset: CSS + 이 페이지 글자가 걸리는 woff2 조각만 받음.
# 2026-12-08 헤드리스 크롬 Resource Timing 실측값은 docs/progress.md 참고. 아래는 여유를 둔 추정치
PRETENDARD_CDN_EST = 520  # 실측 510KB (CSS 8.5 + woff2 조각 19개 502)
first = core + fonts + eager_imgs + GOOGLE_EST + PRETENDARD_CDN_EST
print("== 용량 (KB)")
print(f"  html+css+js        {core:8.0f}")
print(f"  Pretendard CDN 추정 {PRETENDARD_CDN_EST:8.0f}  (자체 호스팅 {fonts:.0f})")
print(f"  webp images (all)  {imgs:8.0f}  (첫 화면 즉시 로드 {eager_imgs:.0f})")
print(f"  Google Fonts 추정   {GOOGLE_EST:8.0f}")
print(f"  첫 로드 추정        {first:8.0f}  (예산 2048)")
print(f"  사이트 전체         {site_total:8.0f}  (예산 10240, PDF·인쇄용 JPG 제외)")
print(f"  배포 폴더 전체      {total:8.0f}  (PDF {kb(ROOT/'portfolio.pdf') if (ROOT/'portfolio.pdf').exists() else 0:.0f} 포함)")
ok(site_total <= 10240, "사이트 전체 10MB 이하")
if first <= 2048:
    notes.append("OK    첫 로드 2MB 이하")
else:
    fails.append(f"FAIL  첫 로드 {first:.0f}KB > 2048KB")

print("== 규칙")
for line in notes + fails:
    print("  " + line)
print(f"== 결과: {'PASS' if not fails else 'FAIL ' + str(len(fails))}")
sys.exit(1 if fails else 0)
