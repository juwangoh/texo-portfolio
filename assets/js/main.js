/* TEXO portfolio — 원단 롤 스크롤 (바닐라, 의존성 없음)
   - 데스크톱 + 모션 허용: html.is-roll, 세로 스크롤 진행도 → track translateX
   - 비트마다 진입 20% / 정지 60% / 퇴장 20%
   - v2 패널 폭 3종(0.7/1.0/1.3): 1.3 패널은 정지 구간 동안 남는 폭(0.3)만큼 선형으로 계속 흐름,
     0.7 패널은 왼쪽 기준선에 맞춰 정지(오른쪽에 다음 패널 면이 보임)
   - 갱신은 rAF 한 번, transform·opacity만 씀 */
(function () {
  'use strict';

  var root = document.documentElement;
  var mqWide = window.matchMedia('(min-width: 769px)');
  var mqReduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var isPrint = /[?&]print\b/.test(location.search);

  var roll = document.getElementById('roll');
  var track = document.getElementById('track');
  var panels = Array.prototype.slice.call(track.querySelectorAll('[data-beat]'));
  var finaleEl = document.getElementById('finale');
  var endingEl = document.getElementById('ending');
  var hud = document.getElementById('hud');
  var hudLot = document.getElementById('hud-lot');
  var hudN = document.getElementById('hud-n');
  var svProg = document.getElementById('sv-prog');
  var procItems = Array.prototype.slice.call(document.querySelectorAll('#hud-proc li'));
  var lensBtn = document.getElementById('lens-btn');
  var lensHint = document.getElementById('lens-hint');
  var hem = document.getElementById('hem');
  // v3: 마스크 리빌·깊이 레이어 대상 (v4: .ch = 챕터 + 08.2 같은 하위 비트. X 카운터는 data-chapter만)
  var tiles = panels.map(function (p) { return p.classList.contains('ch') ? p.querySelector('.vis') : null; });
  var depthImg = panels.map(function (p) { return p.classList.contains('ch') ? Array.prototype.slice.call(p.querySelectorAll('.photo > img, .photo > .photo-link > img, .photo > .hem-stage')) : []; });  // Ch4는 사진과 접기 레이어를 함께 옮김
  var depthLab = panels.map(function (p) { return p.classList.contains('ch') ? Array.prototype.slice.call(p.querySelectorAll('.photo figcaption, .photo .ratio')) : []; });
  var marks = Array.prototype.slice.call(document.querySelectorAll('.sv-x'));
  var stage = document.getElementById('stage');
  // v5 두루마리 · 짜임 마스크 · 연결(§5)
  function beatId(id) { var el = document.getElementById(id); return el ? panels.indexOf(el) : -1; }

  var N = panels.length;
  /* v6 매끄러운 이동(docs/study-4-apple-scroll.md):
     - EDGE: 비트 앞뒤 이동 구간 비율. 0.2 → 0.3 (화면 한 폭을 0.4비트(48vh)에 옮기던 것을 0.6비트(72vh)로. 측정: 휠 한 칸에 트랙이 한 프레임 671~1167px 점프)
     - LERP: 트랙 위치를 스크롤 목표로 프레임마다 12%씩 따라감(관성). 0.5px 안이면 멈춤. 탭이 숨었거나 큰 점프(1.5비트 넘게)면 바로 맞춤 */
  var EDGE = 0.3, LERP = 0.12;
  // v5.1 비트 길이(data-len, 기본 1): 스크롤 y ↔ 진행도 u(0..N). 긴 비트는 같은 u 구간에 더 많은 스크롤을 쓴다
  var LEN = panels.map(function (p) { return +(p.getAttribute('data-len') || 1); }), CUM = [0];
  LEN.forEach(function (l, i) { CUM.push(CUM[i] + l); });
  var TOT = CUM[N];
  function uOf(y) {
    var q = clamp((y - M.rollTop) / M.S, 0, 1) * TOT, i = 0;
    while (i < N - 1 && q >= CUM[i + 1]) i++;
    return Math.min(N, i + (q - CUM[i]) / LEN[i]);
  }
  function yOf(u) {
    var i = Math.min(Math.floor(u), N - 1), f = u - i;
    return M.rollTop + (CUM[i] + f * LEN[i]) / TOT * M.S;
  }
  window.__texoY = function (i, f) { return yOf(i + f); };   // tools/audit.html이 비트 위치를 같은 식으로 잡게
  // v5.1 딥 링크: 브라우저 기본 앵커 점프(가로 트랙 안까지 스크롤)를 막고, 레이아웃이 잡힌 뒤 정지 중앙으로
  var deepId = decodeURIComponent(location.hash.slice(1));
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  var WS = beatIdx('ch-9-2'), sheetWin = document.getElementById('sheet-win'), sheetBtn = sheetWin && sheetWin.querySelector('.sheet-b'), sheetPg = document.getElementById('sheet-pg');
  function beatIdx(id) { var el = document.getElementById(id); return el ? panels.indexOf(el) : -1; }
  var mode = '';
  var M = { vw: 0, vh: 0, rollTop: 0, S: 1, A: [], B: [], narrow: [], finTop: 0, finS: 1, docMax: 1, chapterBeat: [] };
  var state = { active: -1, stamped: -1, lot: null, l: '', r: '', peek: -1, ticking: false, clip: [], depth: [], fold: -1, hemHover: false, hemTap: false, lensUsed: false, hint: null };

  // 인쇄용: 모든 이미지 즉시 로드
  if (isPrint) {
    document.querySelectorAll('img[src]').forEach(function (img) {
      img.loading = 'eager';
      img.removeAttribute('srcset');
      img.src = img.getAttribute('src').replace('assets/img/', 'assets/img/print/').replace('hero-bg-1600', 'hero-bg-1000').replace(/\.webp$/, '.jpg');
    });
  }

  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function ease(t) { return t * t * (3 - 2 * t); }               // smoothstep
  // v3.2 smootherstep: 양 끝에서 속도·가속도가 모두 0(C2). 정지 구간과 이동 구간의 이음매에서 덜컥이지 않는다
  function smoother(t) { return t * t * t * (t * (t * 6 - 15) + 10); }
  function easeOut(t) { return 1 - Math.pow(1 - t, 3); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function pageTop(el) { var y = 0; while (el) { y += el.offsetTop; el = el.offsetParent; } return y; }

  /* ---------------------------------------------------------- Finale 모듈 */
  var Finale = {
    mode: 'crossfade', // 'crossfade' | 'sequence'
    el: finaleEl,
    zoom: finaleEl.querySelector('.fin-zoom'),
    front: finaleEl.querySelector('.fin-front'),
    back: finaleEl.querySelector('.fin-back'),
    cap: finaleEl.querySelector('.fin-cap'),
    loaded: false,
    // sequence 모드용 인터페이스 (A안: canvas 프레임). 프레임이 준비되면 구현.
    sequence: {
      frames: [],      // ['assets/seq/frame_000.webp', ...]
      canvas: null,
      load: function () {},
      draw: function (/* t 0..1 */) {}
    },
    preload: function () {
      if (this.loaded) return;
      this.loaded = true;
      [this.front, this.back].forEach(function (img) { img.loading = 'eager'; });
      document.querySelectorAll('.works img').forEach(function (img) { img.loading = 'eager'; });  // v4 엔딩 썸네일 줄
      if (this.mode === 'sequence') this.sequence.load();
    },
    render: function (f) {
      // 0–25% 인디고 면이 다가옴 scale 1 → 1.15 (화면을 덮음), 25–40% 면이 걷히며 코트로 (45R 확대 전환)
      var z = ease(clamp(f / 0.25, 0, 1));
      var o = 1 - ease(clamp((f - 0.25) / 0.15, 0, 1));
      this.zoom.style.transform = 'scale(' + (1 + 0.15 * z).toFixed(4) + ')';
      this.zoom.style.opacity = o.toFixed(3);
      var a = 1 - o;   // 0 = 인디고가 덮음, 1 = 걷힘
      this.dark = 1 + 0.15 * z >= 1.13 && o > 0.4;  // 화면 가장자리(HUD 자리)까지 인디고가 덮었는지
      if (this.mode === 'sequence') { this.sequence.draw(clamp((f - 0.3) / 0.7, 0, 1)); return a; }
      // v3.1: 코트는 반투명 구간 없이 보인다. 인디고 면이 화면을 다 덮은 순간(22%) 그 뒤에서 앞판을 불투명하게 켜 두고,
      // 면이 걷히면 곧바로 또렷하다(전에는 앞판 opacity가 30–55% 동안 0→1이라 종이색이 비쳐 회색 막처럼 보였음).
      // 25–45% 앞판 0.96→1, 55–85% 뒤판이 불투명한 앞판 위로 올라오고, 앞판은 뒤판이 거의 덮은 뒤(70%~)에 빠진다
      var fi = easeOut(clamp((f - 0.25) / 0.2, 0, 1));
      var x = ease(clamp((f - 0.55) / 0.3, 0, 1));
      this.front.style.opacity = f < 0.22 ? '0' : (1 - ease(clamp((x - 0.7) / 0.3, 0, 1))).toFixed(3);
      this.front.style.transform = 'scale(' + (0.96 + 0.04 * fi).toFixed(4) + ')';
      this.back.style.opacity = x.toFixed(3);
      this.back.style.transform = 'scale(' + (1 - 0.02 * (1 - x)).toFixed(4) + ')';
      // 85–100% 캡션
      var c = easeOut(clamp((f - 0.85) / 0.12, 0, 1));
      this.cap.style.opacity = c.toFixed(3);
      this.cap.style.transform = 'translate3d(0,' + ((1 - c) * 12).toFixed(1) + 'px,0)';
      return a;
    },
    reset: function () {
      [this.zoom, this.front, this.back, this.cap].forEach(function (el) {
        el.style.transform = ''; el.style.opacity = '';
      });
    }
  };

  /* ---------------------------------------------------------- 측정 */
  function measure() {
    M.vw = root.clientWidth;
    M.vh = window.innerHeight;
    root.style.setProperty('--pw', M.vw + 'px');
    if (mode !== 'roll') { root.style.removeProperty('--pw'); }
    M.rollTop = pageTop(roll);
    M.S = Math.max(1, roll.offsetHeight - M.vh);
    var trackW = track.scrollWidth;
    var maxX = Math.max(0, trackW - M.vw);
    // 정지 구간 시작 A, 끝 B (넓은 패널만 A < B)
    M.A = []; M.B = []; M.narrow = [];
    panels.forEach(function (p) {
      var w = p.offsetWidth, x0 = p.offsetLeft;
      var extra = Math.max(0, w - M.vw);
      M.A.push(clamp(x0, 0, maxX));
      M.B.push(clamp(x0 + extra, 0, maxX));
      M.narrow.push(w < M.vw - 1);
    });
    M.dmax = clamp(M.vw * 0.09, 80, 150);
    measureLinks();
    M.finTop = pageTop(finaleEl);
    M.finS = Math.max(1, finaleEl.offsetHeight - M.vh);
    M.docMax = Math.max(1, root.scrollHeight - M.vh);
    M.chapterBeat = [];
    panels.forEach(function (p, i) { if (p.hasAttribute('data-chapter')) M.chapterBeat.push(i); });
    // 셀비지 X 위치 = 각 챕터 정지 구간 중앙의 문서 진행도
    marks.forEach(function (m, k) {
      var i = M.chapterBeat[k];
      var y = yOf(i + 0.5);
      m.style.left = (clamp(y / M.docMax, 0, 1) * 100).toFixed(3) + '%';
    });
  }

  /* 진행도 u(0..N) → track x. 비트 i: [0,.2) 진입, [.2,.8] 정지(넓은 패널은 A→B 선형 이동), (.8,1] 퇴장
     v3.2: 이동 구간(앞 비트 퇴장 0.2 + 다음 비트 진입 0.2)은 smootherstep 한 곡선. 정지 경계에서 속도·가속도 0으로 이어 붙고(C2),
     가운데서 가장 빠르다. 키보드 정지 위치(정지 중앙 f=0.5, 인트로 u=0)는 정지 구간 안이라 x가 그대로다 */
  // v6: 연결 장면 비트(Ch4, 사이 막 표지)는 덮인 동안 트랙을 멈췄다가 가운데에서 다음 비트로 건너뜀
  function frozen(i) { return i >= 0 && (i === LK.i45 || i === LK.ic); }
  function trackX(u) {
    var i = Math.floor(u), f = u - i;
    if (i >= N) return { x: M.B[N - 1], beat: N - 1, s: 0 };
    if (i > 0 && f < EDGE && frozen(i - 1)) return { x: M.A[i], beat: i, s: 0.5 + f / (2 * EDGE) };
    if (i > 0 && f < EDGE) {
      var s1 = 0.5 + f / (2 * EDGE);
      return { x: lerp(M.B[i - 1], M.A[i], smoother(s1)), beat: i, s: s1 };
    }
    if (i < N - 1 && f > 1 - EDGE) {
      var s2 = (f - (1 - EDGE)) / (2 * EDGE);
      if (frozen(i)) return { x: M.B[i], beat: i, s: s2, next: i + 1 };
      return { x: lerp(M.B[i], M.A[i + 1], smoother(s2)), beat: i, s: s2, next: i + 1 };
    }
    var lo = i > 0 ? EDGE : 0, hi = i < N - 1 ? 1 - EDGE : 1;
    return { x: lerp(M.A[i], M.B[i], clamp((f - lo) / (hi - lo), 0, 1)), beat: i, s: 0 };
  }

  /* v6: v3 마스크 리빌(setClip) · 깊이 시차(setDepth)는 삭제. 스크럽은 Ch4 → Ch5와 09.2 읽기만 */
  /* v3.1 Ch4 밑단 접기: 정지 구간 진행도 0→1 = 펴진 밑단이 커프 아래 가장자리를 축으로 0→180deg 접힘(--fold).
     hover·focus·탭이면 반대 상태로 토글 */
  function setFold(p) {
    if (!hem) return;
    var on = state.hemHover !== state.hemTap;  // hover(마우스·포커스)와 탭 중 하나만 켜졌을 때 반대 상태
    var v = on ? (p >= 0.5 ? 0 : 1) : p;
    if (mode !== 'roll') v = 1;
    var k = Math.round(v * 1000);
    if (k === state.fold) return;
    state.fold = k;
    hem.style.setProperty('--fold', (k / 1000).toFixed(3));
    hem.setAttribute('aria-pressed', k >= 500 ? 'true' : 'false');
  }
  /* v3.2 인트로 원단 롤 (45R): r 0 = 감긴 볼트 → 1 = 풀림. 트윌이 왼쪽으로 흐르고(회전), 볼트 폭 1→0.55,
     바닥 띠가 볼트 밑에서 왼쪽 패널 끝까지 밀려 나와 화면 아래 셀비지 줄로 이어진다. transform만 */
  function hemToggle(kind, val) {
    hem.classList.add('is-anim');
    if (kind === 'hover') state.hemHover = val; else state.hemTap = val;
    state.fold = -1;
    update();
    clearTimeout(hemToggle.t);
    hemToggle.t = setTimeout(function () { hem.classList.remove('is-anim'); }, 750);
  }
  function lensSet(on) {
    root.classList.toggle('lens', on);
    lensBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
    state.lensUsed = true;
    measure(); update();
  }

  /* 좁은 패널 정지 중: 오른쪽에 걸친 다음 패널은 면 색만 보이게 */
  function setPeek(k) {
    if (k === state.peek) return;
    if (state.peek >= 0 && panels[state.peek]) panels[state.peek].classList.remove('is-peek');
    if (k >= 0 && panels[k]) panels[k].classList.add('is-peek');
    state.peek = k;
  }

  function reveal(i) {
    var p = panels[i];
    if (p && !p.classList.contains('is-in')) {
      p.classList.add('is-in');
      if (mode === 'roll' && hem && p.contains(hem)) playOnce(900, function (k) { state.foldT = k; state.fold = -1; setFold(k); });
    }
    // 다음 두 패널 이미지 미리 로드
    for (var k = i + 1; k <= i + 2 && k < N; k++) {
      panels[k].querySelectorAll('img[loading="lazy"]').forEach(function (img) { img.loading = 'eager'; });
    }
  }

  function setTone(l, r) {
    if (l !== state.l) { hud.setAttribute('data-l', l); state.l = l; }
    if (r !== state.r) { hud.setAttribute('data-r', r); state.r = r; }
  }
  function setLot(t) {
    if (t !== state.lot) { hudLot.textContent = t; state.lot = t; }
  }
  // 7단계 과정 HUD: 현재 단계 표시 (portfolio-rules A4)
  function setStep(st) {
    if (st === state.step) return;
    state.step = st;
    procItems.forEach(function (li) { li.classList.toggle('is-cur', li.getAttribute('data-step') === st); });
  }
  function lotFor(i) {
    for (var k = i; k >= 0; k--) { var t = panels[k].getAttribute('data-lot'); if (t) return t; }
    return '';
  }

  /* ============================================================ v5 원단 모먼트 · 연결 (docs/PLAN-v5.md 1-5 · 1-6 · §5)
     모두 스크롤 진행도의 함수(되감기 가능), 전환 구간(정지와 정지 사이)에서만 그린다. 정지 중에는 아무것도 없음.
     롤 모드에서만 돈다(reduced-motion · 인쇄 · 세로는 flow 모드라 꺼짐). transform · opacity · clip-path만 바꾼다 */
  var LK = { i45: -1, ic: -1, i5: -1, on: '' };   // v6: 스크럽 연결은 Ch4 → Ch5 하나만(5→6 스와치 · 레이저→9는 삭제)
  var lk45 = document.getElementById('lk45');
  var L45 = lk45 ? { bd: lk45.querySelector('.lk-bd'), p: lk45.querySelector('.lk-p'), p1: lk45.querySelector('.lk-p1'), p2: lk45.querySelector('.lk-p2'),
    sh: lk45.querySelector('.lk-p2 em'), env: lk45.querySelector('.lk-env'), lid: lk45.querySelector('.lk-lid'), lidSh: lk45.querySelector('.lk-lid em') } : null;
  var G = {};   // 측정한 좌표 (트랙 좌표계: 화면 x = 값 - 트랙 x)

  // 트랙(스테이지) 안 좌표. transform은 무시(offset 기준)
  function offIn(el) {
    var x = 0, y = 0, e = el;
    while (e && e !== stage) { x += e.offsetLeft; y += e.offsetTop; e = e.offsetParent; }
    return { x: x, y: y, w: el.offsetWidth, h: el.offsetHeight };
  }
  function sub(r, fx0, fy0, fx1, fy1) { return { x: r.x + r.w * fx0, y: r.y + r.h * fy0, w: r.w * (fx1 - fx0), h: r.h * (fy1 - fy0) }; }
  function at(r, x) { return { x: r.x - x, y: r.y, w: r.w, h: r.h }; }
  function lerpR(a, b, k) { return { x: lerp(a.x, b.x, k), y: lerp(a.y, b.y, k), w: lerp(a.w, b.w, k), h: lerp(a.h, b.h, k) }; }

  function measureLinks() {
    LK.i45 = -1; LK.ic = -1; LK.i5 = -1;
    if (mode !== 'roll') return;
    var b4 = beatId('ch-4'), b5 = beatId('ch-5');
    var img4 = document.querySelector('#ch-4 .hem-stage img'), img5 = document.querySelector('#ch-5 .photo img');
    [img4, img5].forEach(function (im) { if (im && im.loading === 'lazy') im.loading = 'eager'; });   // 장면 이미지는 처음부터 받음(크기 0이면 장면이 꺼짐)
    // v6: Ch4와 Ch5 사이에 막 표지(03 상품 기획)가 있으면 장면을 둘로 나눔: 밑단 → 봉투 → 폴더가 닫힘 / 막 표지 / 닫힌 폴더가 열리며 Ch5
    var gap = b5 - b4, mid = gap === 2 && panels[b4 + 1].classList.contains('act');
    if (L45 && b4 >= 0 && (gap === 1 || mid) && img4 && img5 && img5.offsetWidth) {
      LK.i45 = b4; LK.ic = mid ? b4 + 1 : -1; LK.i5 = b5;
      G.p4 = offIn(img4); G.i5 = offIn(img5);
      G.env = sub(G.i5, 0.764, 0.315, 0.96, 0.93);   // ch5-inside-out.webp 안 글라신 봉투
      L45.p.style.width = G.p4.w + 'px'; L45.p.style.height = G.p4.h + 'px';
    }
  }

  // 전환 진행도 s(0..1): 비트 i 정지 끝(i+1−EDGE) → 비트 i+1 정지 시작(i+1+EDGE)
  function transS(u, i) { return clamp((u - i - (1 - EDGE)) / (2 * EDGE), 0, 1); }

  /* v6: 스크롤에 묶인(스크럽) 장면은 Ch4 → Ch5 하나만. 셀비지 롤 삭제, 짜임은 시간 기반(playOnce) */
  function fabric(u, t) {
    var pi = t.next !== undefined ? t.beat : (t.s ? t.beat - 1 : -1);
    var s = pi >= 0 ? transS(u, pi) : 0, K = 0.64;   // K: 폴더 덮개가 닫힌 순간(장면을 나누는 지점)
    if (pi < 0 || LK.i45 < 0) link45(0);
    else if (LK.ic < 0) link45(pi === LK.i45 ? s : 0);
    else if (pi === LK.i45) link45(s < 0.82 ? K * s / 0.82 : K, s < 0.82 ? 1 : 1 - (s - 0.82) / 0.18);        // 앞 장면 → 막 표지로 녹아듦
    else if (pi === LK.ic) link45(s < 0.18 ? K : K + (1 - K) * (s - 0.18) / 0.82, s < 0.18 ? s / 0.18 : 1);   // 닫힌 폴더가 다시 떠서 열림
    else link45(0);
  }
  // 시간 기반 한 번 재생(rAF, ease-out). 스크롤과 무관하게 dur ms 동안 fn(0..1)
  function playOnce(dur, fn) {
    var t0 = 0;
    function step(t) { if (!t0) t0 = t; var k = clamp((t - t0) / dur, 0, 1); fn(easeOut(k)); if (k < 1) window.requestAnimationFrame(step); }
    window.requestAnimationFrame(step);
  }

  /* v6: 짜임 마스크(clip-path path)는 삭제. 프레임마다 리페인트(측정: Ch3 → Ch4 페인트 195회, 216ms 프레임)라 transform · opacity 등장으로 대체 */


  /* Ch4 → Ch5: 0–.3 밑단으로 다가감(종이 면이 Ch4를 덮음) · .18–.34 바지 한 폭만 남김 · .32–.5 반으로 접힘
     · .42–.62 글라신 봉투로 들어가 Ch5 사진 속 봉투 자리로 · .5–.64 바닥이 닫힌 인디고 폴더로 · .64–1 덮개가 rotate3d로 열리며 Ch5 */
  function link45(s, op) {
    if (!L45) return;
    var on = s > 0 && s < 1 && LK.i45 >= 0 && op !== 0;
    if (!on) { if (lk45.style.visibility !== 'hidden') lk45.style.visibility = 'hidden'; return; }
    lk45.style.visibility = 'visible';
    lk45.style.opacity = op === undefined ? '' : op.toFixed(3);
    var vw = M.vw, vh = M.vh, P = at(G.p4, M.B[LK.i45]), E = at(G.env, M.A[LK.i5]);
    var W = P.w, H = P.h, ch = H * 0.9, cw = Math.min(W * 0.4, ch * (E.w / E.h) / 2 * 1.08);
    var C = { x: W * 0.52, y: H * 0.5 };
    var Z1 = vh * 0.86 / ch;
    // v5.1 봉투는 화면 가운데에 크게(화면 높이 72%) 놓였다가, 덮개가 열릴 때 Ch5 사진 속 봉투 자리로 줄어든다
    var eh = vh * 0.72, ew = eh * E.w / E.h;
    if (ew > vw * 0.42) { ew = vw * 0.42; eh = ew * E.h / E.w; }
    var EB = { x: vw * 0.5 - ew / 2, y: vh * 0.5 - eh / 2, w: ew, h: eh };
    E = lerpR(EB, E, smoother(clamp((s - 0.7) / 0.24, 0, 1)));
    var Ei = { x: E.x + E.w * 0.09, y: E.y + E.h * 0.08, w: E.w * 0.82, h: E.h * 0.84 };
    var Z2 = Math.min(Ei.w / cw, Ei.h / (ch / 2));
    var s0 = { x: P.x, y: P.y, z: 1 },
        s1 = { x: vw / 2 - C.x * Z1, y: vh / 2 - C.y * Z1, z: Z1 },
        s2 = { x: Ei.x + Ei.w / 2 - C.x * Z2, y: Ei.y + Ei.h / 2 - (C.y - ch / 4) * Z2, z: Z2 };
    var k1 = smoother(clamp(s / 0.3, 0, 1)), k2 = smoother(clamp((s - 0.42) / 0.2, 0, 1));
    var a = { x: lerp(s0.x, s1.x, k1), y: lerp(s0.y, s1.y, k1), z: lerp(s0.z, s1.z, k1) };
    var c = { x: lerp(a.x, s2.x, k2), y: lerp(a.y, s2.y, k2), z: lerp(a.z, s2.z, k2) };
    L45.p.style.transform = 'translate3d(' + c.x.toFixed(1) + 'px,' + c.y.toFixed(1) + 'px,0) scale(' + c.z.toFixed(4) + ')';
    // 잘라 남길 바지 한 폭(crop)과 접는 선(가운데)
    var kc = smoother(clamp((s - 0.18) / 0.16, 0, 1));
    var T = lerp(0, C.y - ch / 2, kc), B = lerp(H, C.y + ch / 2, kc), Lx = lerp(0, C.x - cw / 2, kc), R = lerp(W, C.x + cw / 2, kc);
    var mid = (T + B) / 2, kf = smoother(clamp((s - 0.32) / 0.18, 0, 1));
    L45.p1.style.clipPath = 'inset(' + T.toFixed(1) + 'px ' + (W - R).toFixed(1) + 'px ' + (kf > 0 ? H - mid : H - B).toFixed(1) + 'px ' + Lx.toFixed(1) + 'px)';
    L45.p2.style.clipPath = 'inset(' + mid.toFixed(1) + 'px ' + (W - R).toFixed(1) + 'px ' + (H - B).toFixed(1) + 'px ' + Lx.toFixed(1) + 'px)';
    L45.p2.style.display = kf > 0 ? '' : 'none';
    L45.p2.style.transformOrigin = '50% ' + mid.toFixed(1) + 'px';
    L45.p2.style.transform = 'rotateX(' + (kf * 180).toFixed(2) + 'deg)';
    L45.sh.style.opacity = (Math.sin(kf * Math.PI) * 0.6 + kf * 0.25).toFixed(3);
    // 종이 면(Ch4를 덮음) → 닫힌 인디고 폴더(덮개) → 덮개가 열림
    L45.bd.style.opacity = (smoother(clamp((s - 0.02) / 0.2, 0, 1)) * (1 - clamp((s - 0.6) / 0.04, 0, 1))).toFixed(3);
    var kl = smoother(clamp((s - 0.5) / 0.14, 0, 1)), ko = smoother(clamp((s - 0.64) / 0.32, 0, 1));
    L45.lid.style.opacity = (kl * (1 - clamp((s - 0.93) / 0.07, 0, 1))).toFixed(3);
    L45.lid.style.transform = 'rotate3d(1,0,0,' + (-ko * 92).toFixed(2) + 'deg)';   // v5.1 위쪽 접선을 축으로 뒤로 젖혀 열림 → 아래부터 Ch5가 드러남
    L45.lidSh.style.opacity = (ko * 0.7).toFixed(3);
    // 글라신 봉투: 바지 위로 덮임. 덮개가 열리면 Ch5 사진 속 봉투로 이어지며 사라짐
    var ke = smoother(clamp((s - 0.36) / 0.1, 0, 1)), kx = 1 - smoother(clamp((s - 0.86) / 0.12, 0, 1));
    L45.env.style.transform = 'translate3d(' + E.x.toFixed(1) + 'px,' + E.y.toFixed(1) + 'px,0)';
    L45.env.style.width = E.w.toFixed(1) + 'px'; L45.env.style.height = E.h.toFixed(1) + 'px';
    L45.env.style.opacity = (ke * kx).toFixed(3);
    L45.p.style.opacity = kx.toFixed(3);
  }

  function fabricOff() {
    link45(0);
  }

  /* ---------------------------------------------------------- 프레임 갱신 */
  function update() {
    state.ticking = false;
    var y = window.scrollY || window.pageYOffset;
    var docP = clamp(y / M.docMax, 0, 1);

    if (mode !== 'roll') {
      svProg.style.transform = 'scaleY(' + docP.toFixed(4) + ')';
      // 세로 모드 등장: 화면 아래 12% 선을 넘은 패널 (IntersectionObserver 보조)
      for (var k = 0; k < N; k++) {
        var pk = panels[k];
        if (!pk.classList.contains('is-in') && pk.getBoundingClientRect().top < M.vh * 0.88) pk.classList.add('is-in');
      }
      return;
    }
    svProg.style.transform = 'scaleX(' + docP.toFixed(4) + ')';

    if (stage.scrollLeft) stage.scrollLeft = 0;   // 앵커 · 포커스 이동이 숨은 가로 스크롤을 만들면 되돌림
    var uT = uOf(y), now = performance.now(), dt = state.lastT ? Math.min(64, now - state.lastT) : 16.7;
    state.lastT = now;
    if (state.u === undefined || state.snap || document.hidden || Math.abs(uT - state.u) > 1.5) { state.u = uT; state.snap = false; }
    else state.u += (uT - state.u) * (1 - Math.pow(1 - LERP, dt / 16.667));
    var moving = Math.abs(uT - state.u) * M.vw >= 0.5;
    if (!moving) state.u = uT;
    var u = state.u;
    if (moving) { state.ticking = true; window.requestAnimationFrame(update); }
    setMoving(moving);
    var t = trackX(u);
    if (WS >= 0) setSheet(clamp((u - WS - EDGE) / (1 - 2 * EDGE), 0, 1));   // v6 두 번째 스크럽 장면: 지시서 읽기
    setPeek(t.s === 0 && t.next === undefined && M.narrow[t.beat] && t.beat < N - 1 ? t.beat + 1 : -1);
    track.style.transform = 'translate3d(' + (-t.x).toFixed(2) + 'px,0,0)';
    // v6: 타일 마스크 리빌 · 깊이 시차(스크럽)는 뺐다. 한 번에 하나만 움직이게(트랙 이동만)
    fabric(u, t);
    if (hem) setFold(state.foldT || 0);   // v6: 밑단 접기는 시간 기반(Ch4 등장 때 0.9s 한 번)

    // 현재 비트: 전환 중이면 절반 넘은 쪽
    var cur = t.next !== undefined ? (t.s >= 0.5 ? t.next : t.beat) : (t.s && t.s < 0.5 ? t.beat - 1 : t.beat);
    cur = clamp(cur, 0, N - 1);
    // v6 애플식 등장: 패널 왼쪽 끝이 화면 70% 선을 넘으면 is-in 한 번(이후 0.7s 시간 기반 재생). Ch4 → Ch5 장면 중에는 Ch5 글을 멈춰 둠
    for (var ri = Math.max(0, t.beat - 1); ri <= Math.min(N - 1, t.beat + 1); ri++) {
      if (panels[ri].classList.contains('is-in')) continue;
      if (LK.i45 >= 0 && (ri === LK.i5 || ri === LK.ic) && u < ri + EDGE * (ri === LK.ic ? 0.7 : 0.9)) continue;   // 장면이 덮는 동안은 등장 보류
      if (M.A[ri] - t.x < M.vw * 0.7) reveal(ri);
    }
    if (cur >= N - 3) Finale.preload();               // Ch8부터 피날레 미리 로드
    // v5.1 앞뒤 두 비트 이미지를 미리 받음: 가로 트랙은 잘린(clip) 영역이라 지연 로드가 화면에 들어온 뒤에야 시작돼 전환 중 빈 타일이 보였다
    for (var pre = Math.max(0, cur - 1); pre <= Math.min(N - 1, cur + 2); pre++) {
      if (state['pre' + pre]) continue;
      state['pre' + pre] = true;
      panels[pre].querySelectorAll('img').forEach(function (im) {   // v6: 이동 전에 decode()까지 끝내 둠
        if (im.loading === 'lazy') im.loading = 'eager';
        if (im.decode) im.decode().catch(function () {});
      });
    }
    if (sheetBtn && cur >= WS - 2 && !state.sheetPre) { state.sheetPre = true; sheetBtn.querySelector('img').loading = 'eager'; }  // 읽기 창 지시서 미리 로드

    var lot = lotFor(cur);
    var p = panels[cur];
    var tl = p.getAttribute('data-l'), tr = p.getAttribute('data-r');

    // X 찍기: 정지 구간에 들어간 챕터까지
    var stamped = 0;
    var entering = t.next === undefined && t.s > 0;
    M.chapterBeat.forEach(function (bi) { if (bi < t.beat || (bi === t.beat && !entering) || y > M.rollTop + M.S) stamped++; });

    // finale
    var fRaw = (y - M.finTop) / M.finS;
    var f = clamp(fRaw, 0, 1);
    var fold = Finale.render(f);
    if (y >= M.finTop - M.vh * 0.5) {
      lot = finaleEl.getAttribute('data-lot');
      if (y >= M.finTop) { tl = Finale.dark ? 'indigo' : 'paper'; tr = tl; }
    }
    var endTop = pageTop(endingEl);
    var atEnd = y + M.vh * 0.5 >= endTop;
    if (atEnd) { lot = ''; tl = 'indigo'; tr = 'indigo'; }
    hud.classList.toggle('is-end', atEnd);
    hud.classList.toggle('is-intro', cur === 0 && !atEnd && y < M.rollTop + M.S);  // 인트로는 자체 과정 목록이 있어 HUD 과정은 숨김
    setStep(y >= M.finTop - M.vh * 0.5 ? finaleEl.getAttribute('data-step') : (p.getAttribute('data-step') || ''));
    setLot(cur === 0 && y < M.rollTop + M.S ? '' : lot);
    setTone(tl, tr);
    // LENS 버튼·힌트: 오른쪽 면이 인디고면 밝은 글자. 힌트는 첫 챕터 정지 중, 렌즈를 한 번도 안 눌렀을 때만
    var dark = tl === 'indigo';  // v4: 타일이 헤드라인 아래에서 시작해 LENS 자리(위쪽)는 항상 바탕 면
    lensBtn.classList.toggle('on-dark', dark);
    lensBtn.classList.toggle('on-blue', tl === 'blue');  // v5 막 표지(블루 면)
    lensHint.classList.toggle('on-dark', dark);
    var hint = !state.lensUsed && cur === M.chapterBeat[0] && t.s === 0 && !atEnd;
    if (hint !== state.hint) { state.hint = hint; lensHint.classList.toggle('is-show', hint); }

    if (stamped !== state.stamped) {
      state.stamped = stamped;
      marks.forEach(function (m, k) { m.classList.toggle('is-on', k < stamped); });
      hudN.textContent = (stamped < 10 ? '0' : '') + stamped;
    }
    state.active = cur;
    if (LS && cur === LS.idx && t.s === 0 && t.next === undefined) LS.open();   // v7 08.3 정지에 들어오면 폴더가 열림
    // §8c 딥 링크: 정지 구간에 들어오면 주소의 #id를 그 비트로 (기록은 쌓지 않음)
    var hid = atEnd ? 'ending' : (y >= M.finTop - M.vh * 0.5 ? 'finale' : (t.s === 0 && t.next === undefined ? p.id : ''));
    if (hid && state.ready && hid !== state.hash) { state.hash = hid; if (('#' + hid) !== location.hash) history.replaceState(null, '', '#' + hid); }
  }

  // will-change는 움직이는 동안만(멈추고 0.3s 뒤 해제)
  function setMoving(on) {
    if (on) { clearTimeout(state.mvT); if (!state.mv) { state.mv = true; track.classList.add('is-moving'); } }
    else if (state.mv && !state.mvT) state.mvT = setTimeout(function () { state.mvT = 0; state.mv = false; track.classList.remove('is-moving'); }, 300);
  }
  function onScroll() {
    if (!state.ticking) { state.ticking = true; window.requestAnimationFrame(update); }
  }

  /* ---------------------------------------------------------- 모드 전환 */
  var io = null;
  function setMode() {
    var next = (mqWide.matches && !mqReduce.matches && !isPrint) ? 'roll' : 'flow';
    if (next !== mode) {
      mode = next;
      root.classList.toggle('is-roll', mode === 'roll');
      track.style.transform = '';
      if (mode !== 'roll') {
        Finale.reset(); svProg.style.transform = ''; setPeek(-1);
        tiles.forEach(function (el, i) { if (el) { el.style.clipPath = ''; state.clip[i] = 1000; } });
        depthImg.concat(depthLab).forEach(function (list) { list.forEach(function (el) { el.style.transform = ''; }); });
        state.depth = [];
        state.fold = -1; setFold(1);
        fabricOff();
        state.sheet = -1; if (sheetBtn) sheetBtn.style.transform = '';
      }
      setupObserver();
    }
    measure();
    state.snap = true;
    update();
  }

  function setupObserver() {
    if (io) { io.disconnect(); io = null; }
    if (mode === 'roll' || !('IntersectionObserver' in window)) {
      if (mode !== 'roll') panels.forEach(function (p) { p.classList.add('is-in'); });
      return;
    }
    io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -15% 0px', threshold: 0.05 });
    panels.forEach(function (p) { io.observe(p); });
  }

  /* ---------------------------------------------------------- 키보드 · 앵커 */
  function targets() {
    var list = [];
    for (var i = 0; i < N; i++) {
      list.push(i === 0 ? M.rollTop : yOf(i + (i === WS ? EDGE : 0.5)));   // 09.2는 지시서 맨 위(정지 시작)에서
    }
    list.push(M.finTop + M.finS * 0.45);
    list.push(M.finTop + M.finS);
    list.push(Math.min(pageTop(endingEl), M.docMax));
    return list;
  }
  function go(y) {
    window.scrollTo({ top: Math.round(y), behavior: mqReduce.matches ? 'auto' : 'smooth' });
  }
  function beatOf(el) { return panels.indexOf(el); }

  document.addEventListener('keydown', function (e) {
    if (mode !== 'roll' || e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || (lb && lb.open)) return;
    if (hem && e.target === hem && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); hemToggle('tap', !state.hemTap); return; }
    var tag = (e.target && e.target.tagName) || '';
    if (/INPUT|TEXTAREA|SELECT/.test(tag)) return;
    if (tag === 'BUTTON' && (e.key === ' ' || e.key === 'Enter')) return;  // LENS 버튼은 기본 동작
    if (tag === 'INPUT' || (e.target.closest && e.target.closest('[role="tablist"]'))) return;   // v7 시트 탭 · 비교 슬라이더
    var dir = 0;
    if (e.key === 'ArrowRight' || e.key === 'PageDown' || (e.key === ' ' && !e.shiftKey)) dir = 1;
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp' || (e.key === ' ' && e.shiftKey)) dir = -1;
    if (!dir) return;
    e.preventDefault();
    var y = window.scrollY, list = targets(), dest = null;
    if (dir > 0) { for (var i = 0; i < list.length; i++) if (list[i] > y + 4) { dest = list[i]; break; } }
    else { for (var j = list.length - 1; j >= 0; j--) if (list[j] < y - 4) { dest = list[j]; break; } }
    if (dest !== null) go(dest);
  });

  // 강의 렌즈: 버튼 + 키보드 L
  lensBtn.addEventListener('click', function () { lensSet(!root.classList.contains('lens')); });
  document.addEventListener('keydown', function (e) {
    if ((e.key === 'l' || e.key === 'L') && !e.altKey && !e.ctrlKey && !e.metaKey && mode === 'roll' && !(lb && lb.open)) {
      var tg = (e.target && e.target.tagName) || '';
      if (/INPUT|TEXTAREA|SELECT/.test(tg)) return;
      lensSet(!root.classList.contains('lens'));
    }
  });
  // Ch4 밑단: hover · focus · 탭(클릭)으로 토글
  if (hem) {
    hem.addEventListener('pointerenter', function (e) { if (mode === 'roll' && e.pointerType === 'mouse') hemToggle('hover', true); });
    hem.addEventListener('pointerleave', function (e) { if (mode === 'roll' && e.pointerType === 'mouse') hemToggle('hover', false); });
    hem.addEventListener('focus', function () { if (mode === 'roll') hemToggle('hover', true); });
    hem.addEventListener('blur', function () { if (mode === 'roll') { hemToggle('hover', false); hemToggle('tap', false); } });
    hem.addEventListener('click', function () { if (mode === 'roll') hemToggle('tap', !state.hemTap); });
  }

  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a || mode !== 'roll') return;
    var el = document.getElementById(a.getAttribute('href').slice(1));
    var i = beatOf(el);
    if (i < 0) return;
    e.preventDefault();
    go(targets()[i]);
  });

  // 포커스가 화면 밖 패널로 가면 그 비트로 이동 (Tab 이동)
  track.addEventListener('focusin', function (e) {
    if (mode !== 'roll') return;
    var p = e.target.closest('[data-beat]');
    var i = beatOf(p);
    if (i >= 0 && i !== state.active) { track.parentNode.scrollLeft = 0; go(targets()[i]); }
  });


  /* ============================================================ v5 웹에서만 되는 것 (§8)
     a) MD 시뮬레이터 · b) 라인 연결 강조 · c) 딥 링크 · d) 원본 장표 라이트박스 · 작업지시서 돋보기 */
  // ---- d) 라이트박스: 썸네일(.rail-b)과 작업지시서(.sheet-b) 전체를 한 줄로, 이전/다음 · Esc · 클릭 확대
  var lb = document.getElementById('lb');
  var lbImg = document.getElementById('lb-img'), lbCap = document.getElementById('lb-cap'), lbN = document.getElementById('lb-n'), lbStage = document.getElementById('lb-stage');
  var boards = [], lbAt = 0, lbFrom = null;
  Array.prototype.forEach.call(document.querySelectorAll('.rail-b, .sheet-b'), function (b) {
    var f = b.getAttribute('data-full'), k = -1;
    for (var i = 0; i < boards.length; i++) if (boards[i].full === f) k = i;
    if (k < 0) { k = boards.length; boards.push({ full: f, label: b.getAttribute('data-label'), w: +b.getAttribute('data-w'), h: +b.getAttribute('data-h') }); }
    b.addEventListener('click', function () { lbOpen(k, b); });
  });
  function lbShow(k) {
    lbAt = (k + boards.length) % boards.length;
    var d = boards[lbAt];
    lbStage.classList.remove('is-zoom');
    lbImg.src = d.full; lbImg.alt = d.label; lbImg.width = d.w; lbImg.height = d.h;
    lbCap.textContent = d.label;
    lbN.textContent = (lbAt + 1) + ' / ' + boards.length;
  }
  function lbOpen(k, from) {
    if (!lb || !lb.showModal) { window.open(boards[k].full, '_blank', 'noopener'); return; }
    lbFrom = from; lbShow(k);
    root.classList.add('lb-open');
    lb.showModal();
    document.getElementById('lb-close').focus();
  }
  if (lb) {
    document.getElementById('lb-prev').addEventListener('click', function () { lbShow(lbAt - 1); });
    document.getElementById('lb-next').addEventListener('click', function () { lbShow(lbAt + 1); });
    document.getElementById('lb-close').addEventListener('click', function () { lb.close(); });
    lb.addEventListener('close', function () { root.classList.remove('lb-open'); lbImg.removeAttribute('src'); if (lbFrom) lbFrom.focus({ preventScroll: true }); });
    lb.addEventListener('click', function (e) { if (e.target === lb) lb.close(); });
    lbImg.addEventListener('click', function (e) {   // 원본 크기로 확대 · 다시 누르면 맞춤. 누른 곳을 중심으로
      var r = lbImg.getBoundingClientRect(), fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height;
      var z = lbStage.classList.toggle('is-zoom');
      if (z) { lbStage.scrollLeft = fx * lbImg.offsetWidth - lbStage.clientWidth / 2; lbStage.scrollTop = fy * lbImg.offsetHeight - lbStage.clientHeight / 2; }
    });
    lb.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight') { e.preventDefault(); lbShow(lbAt + 1); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); lbShow(lbAt - 1); }
      e.stopPropagation();
    });
  }
  // ---- 작업지시서 돋보기(2.2배): 마우스를 올리면 그 자리를 크게. 키보드 · 터치는 클릭(Enter) → 라이트박스
  var sheet = document.getElementById('sheet'), loupe = document.getElementById('loupe');
  if (sheet && loupe) {
    var sImg = sheet.querySelector('img'), Z = 2.2;
    sheet.addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse') return;
      var r = sImg.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
      var wr0 = sheetWin.getBoundingClientRect();
      if (x < 0 || y < 0 || x > r.width || y > r.height || e.clientY < wr0.top || e.clientY > wr0.bottom) { loupe.classList.remove('is-on'); return; }
      if (!loupe.style.backgroundImage) loupe.style.backgroundImage = 'url("' + sheet.querySelector('.sheet-b').getAttribute('data-full') + '")';
      var L = loupe.offsetWidth;
      loupe.style.backgroundSize = (r.width * Z).toFixed(0) + 'px ' + (r.height * Z).toFixed(0) + 'px';
      loupe.style.backgroundPosition = (L / 2 - x * Z).toFixed(1) + 'px ' + (L / 2 - y * Z).toFixed(1) + 'px';
      var wr = sheetWin.getBoundingClientRect();
      loupe.style.transform = 'translate3d(' + (e.clientX - wr.left - L / 2).toFixed(1) + 'px,' + (e.clientY - wr.top - L / 2).toFixed(1) + 'px,0)';
      loupe.classList.add('is-on');
    });
    sheet.addEventListener('pointerleave', function () { loupe.classList.remove('is-on'); });
  }

  // ---- b) 라인 연결 강조: Ch7 열을 누르면 같은 라인의 품목이 08.2 사다리에서 강조. 스크롤해도 유지
  var luBtns = Array.prototype.slice.call(document.querySelectorAll('.lu-c'));
  var ldRows = Array.prototype.slice.call(document.querySelectorAll('.ld-r[data-code]'));
  function lineSet(btn) {
    var on = btn && btn.getAttribute('aria-pressed') !== 'true';
    var codes = on ? btn.getAttribute('data-codes').split(' ') : [];
    luBtns.forEach(function (b) {
      b.setAttribute('aria-pressed', on && b === btn ? 'true' : 'false');
      b.classList.toggle('is-dim', on && b !== btn);
    });
    ldRows.forEach(function (r) {
      var hit = codes.indexOf(r.getAttribute('data-code')) >= 0;
      r.classList.toggle('is-lit', on && hit);
      r.classList.toggle('is-dim', on && !hit);
    });
    root.classList.toggle('has-line', on);
  }
  luBtns.forEach(function (b) { b.addEventListener('click', function () { lineSet(b); }); });

  // ---- a) MD 시뮬레이터: 슬라이더 3개 → 출력 5개 (계산식은 sync_content.py sim_calc와 같음)
  var simEl = document.getElementById('sim');
  if (simEl) {
    var lines = JSON.parse(simEl.getAttribute('data-sim'));
    var ins = Array.prototype.slice.call(simEl.querySelectorAll('.sim-in'));
    var fmt = function (v, d) { return v.toFixed(d).replace(/\B(?=(\d{3})+(?!\d))/g, ','); };
    var simRun = function () {
      var v = {};
      ins.forEach(function (i) { v[i.getAttribute('data-k')] = +i.value; document.getElementById('sim-v-' + i.getAttribute('data-k')).textContent = i.value + '%'; });
      var tag = 0, pcs = 0, cost = 0;
      lines.forEach(function (l) { tag += l[0] * l[1]; pcs += l[0]; cost += l[0] * l[2]; });
      var full = tag * v.st / 100, sale = tag * Math.max(0, v.sell - v.st) / 100 * (1 - v.disc / 100);
      var carry = pcs * (1 - v.sell / 100), cogs = cost * v.sell / 100, rev = full + sale;
      var out = { tag: (tag / 1e8).toFixed(2), full: (full / 1e8).toFixed(2), sale: (sale / 1e8).toFixed(2), carry: fmt(Math.round(carry), 0), gm: (rev ? (rev - cogs) / rev * 100 : 0).toFixed(1) };
      Object.keys(out).forEach(function (k) { var o = document.getElementById('sim-o-' + k); if (o && o.textContent !== out[k]) o.textContent = out[k]; });
    };
    ins.forEach(function (i) { i.addEventListener('input', simRun); });
    if (!isPrint) simRun();
  }

  // ---- c) 딥 링크: 처음 열 때 #id가 있으면 그 비트의 정지 위치로, 이후 해시가 바뀌면 이동
  function goHash(smooth, id) {
    id = id || decodeURIComponent(location.hash.slice(1));
    if (!id || mode !== 'roll') return false;
    var el = document.getElementById(id), i = el ? beatOf(el.closest('[data-beat]') || el) : -1;
    var list = targets(), y = -1;
    if (i >= 0) y = list[i];
    else if (id === 'finale') y = list[N];
    else if (id === 'ending') y = list[N + 2];
    if (y < 0) return false;
    state.hash = id;
    stage.scrollLeft = 0;
    window.scrollTo({ top: Math.round(y), behavior: smooth ? 'smooth' : 'auto' });
    return true;
  }
  // 문서 안 #링크(HUD 과정 · 엔딩 지도)는 기본 앵커 점프 대신 정지 중앙으로
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a || mode !== 'roll' || e.defaultPrevented) return;
    var id = decodeURIComponent(a.getAttribute('href').slice(1));
    if (goHash(!mqReduce.matches, id)) { e.preventDefault(); history.replaceState(null, '', '#' + id); }
  });
  window.addEventListener('hashchange', function () { goHash(!mqReduce.matches); });

  /* ---------------------------------------------------------- v5.1 09.2 지시서 읽기: 정지 구간 동안 위→아래로 넘김 */
  function setSheet(p) {
    if (!sheetWin) return;
    var k = Math.round(p * 1000);
    if (k === state.sheet) return;
    state.sheet = k;
    var winH = sheetWin.clientHeight, imH = sheetBtn.offsetHeight, d = Math.max(0, imH - winH) * k / 1000;
    sheetBtn.style.transform = d ? 'translate3d(0,' + (-d).toFixed(1) + 'px,0)' : '';
    if (sheetPg) {
      var h = imH ? Math.min(1, winH / imH) : 1;
      sheetPg.style.height = (h * 100).toFixed(2) + '%';
      sheetPg.style.top = ((1 - h) * k / 10).toFixed(2) + '%';
    }
    if (loupe) loupe.classList.remove('is-on');
  }

  /* ============================================================ v7 (docs/PLAN-v7.md §2 · §3 · §4-3 · §8 · §9) */
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');

  /* ---- 인트로 하프톤 TEXO (21st Halftone Wordmark Footer 구조를 바닐라로)
     글자를 1배 마스크에 한 번 찍고, 칸마다 글자가 덮은 비율로 망점 크기를 정한다(면적 비례 → 크게 봐도 글자 가장자리 유지).
     커서 근처 점은 스프링으로 커졌다가(관성, 약간 넘침) 떨어지면 돌아옴. 다 멈추면 루프도 멈춤.
     터치 · 감속 모드 · 인쇄 · 롤이 아닌 모드는 정지 망점. 화면 밖이면 그리지 않음(IntersectionObserver) */
  var HT = (function () {
    var cv = document.getElementById('wm-dots');
    if (!cv || !cv.getContext) return null;
    var wm = cv.parentNode, intro = document.getElementById('top'), ctx = cv.getContext('2d');
    var D = null, n = 0, W = 0, H = 0, dpr = 1, gap = 6, R = 110, px = -1e5, py = -1e5, raf = 0, vis = true, ok = false;
    var PAD = 32, BK = 8;
    var INK = [169, 188, 212], WARM = [237, 228, 211];   // --ind4(인디고 망점) → --ecru(커질수록 생지색)
    var FILL = []; for (var b = 0; b <= BK; b++) { var k = b / BK; FILL.push('rgb(' + [0, 1, 2].map(function (j) { return Math.round(INK[j] + (WARM[j] - INK[j]) * k); }).join(',') + ')'); }
    function live() { return mode === 'roll' && !isPrint && !mqReduce.matches && finePointer.matches; }
    function layout() {
      W = cv.offsetWidth; H = cv.offsetHeight;
      if (!W || !H) return false;
      dpr = isPrint ? 3 : Math.min(2, window.devicePixelRatio || 1);
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      var cs = getComputedStyle(wm), fs = parseFloat(cs.fontSize), word = wm.getAttribute('aria-label') || 'TEXO';
      var m = document.createElement('canvas'); m.width = W; m.height = H;
      var mc = m.getContext('2d', { willReadFrequently: true });
      mc.font = cs.fontWeight + ' ' + fs + 'px ' + cs.fontFamily;
      if ('letterSpacing' in mc && cs.letterSpacing !== 'normal') mc.letterSpacing = cs.letterSpacing;
      var met = mc.measureText(word), asc = met.fontBoundingBoxAscent || fs * 0.9, des = met.fontBoundingBoxDescent || fs * 0.25;
      var lh = parseFloat(cs.lineHeight); if (!lh) lh = wm.clientHeight - (parseFloat(cs.paddingTop) || 0) - (parseFloat(cs.paddingBottom) || 0);
      mc.fillStyle = '#000'; mc.textBaseline = 'alphabetic';
      mc.fillText(word, PAD + (parseFloat(cs.paddingLeft) || 0), PAD + (parseFloat(cs.paddingTop) || 0) + (lh - (asc + des)) / 2 + asc);
      var img = mc.getImageData(0, 0, W, H).data;
      gap = Math.max(4, Math.min(9, fs / 20));
      R = Math.max(70, fs * 0.8);
      var cols = Math.ceil(W / gap), rows = Math.ceil(H / gap), tmp = [];
      for (var gy = 0; gy < rows; gy++) for (var gx = 0; gx < cols; gx++) {
        var sum = 0;
        for (var sy = 0; sy < 3; sy++) for (var sx = 0; sx < 3; sx++) {
          var x = Math.min(W - 1, Math.floor(gx * gap + (sx + 0.5) * gap / 3)), y = Math.min(H - 1, Math.floor(gy * gap + (sy + 0.5) * gap / 3));
          sum += img[(y * W + x) * 4 + 3];
        }
        var cov = sum / (9 * 255);
        if (cov < 0.06) continue;
        tmp.push(gx * gap + gap / 2, gy * gap + gap / 2, Math.sqrt(cov) * gap * 0.56, 1, 0);   // 중심 x, y · 기본 반지름 · 배율 s · 속도 v
      }
      D = new Float32Array(tmp); n = tmp.length / 5;
      return true;
    }
    function draw() {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      var on = live(), moving = false, R2 = R * R, j, b, k;
      var bucket = [];
      for (b = 0; b <= BK; b++) bucket.push([]);
      for (var i = 0; i < n; i++) {
        j = i * 5;
        var s = D[j + 3], v = D[j + 4], t = 1;
        if (on) {
          var dx = D[j] - px, dy = D[j + 1] - py, d2 = dx * dx + dy * dy;
          if (d2 < R2) { var f = 1 - Math.sqrt(d2) / R; t = 1 + 1.1 * f * f; }
          v = (v + (t - s) * 0.14) * 0.76;   // 스프링 + 감쇠: 살짝 넘쳤다가 자리 잡음
          s += v;
          if (Math.abs(v) > 0.002 || Math.abs(s - t) > 0.002) moving = true; else { s = t; v = 0; }
          D[j + 3] = s; D[j + 4] = v;
        } else { s = 1; D[j + 3] = 1; D[j + 4] = 0; }
        k = Math.max(0, Math.min(BK, Math.round((s - 1) / 1.1 * BK * 1.6)));
        bucket[k].push(i);
      }
      for (b = 0; b <= BK; b++) {
        var L = bucket[b]; if (!L.length) continue;
        ctx.fillStyle = FILL[b];
        ctx.beginPath();
        for (var q = 0; q < L.length; q++) {
          j = L[q] * 5;
          var r = D[j + 2] * D[j + 3];
          ctx.moveTo(D[j] + r, D[j + 1]);
          ctx.arc(D[j], D[j + 1], r, 0, 6.2832);
        }
        ctx.fill();
      }
      return moving || (on && px > -1e4);
    }
    function loop() { raf = 0; if (!vis || !ok) return; if (draw()) raf = window.requestAnimationFrame(loop); }
    function wake() { if (!raf && vis && ok) raf = window.requestAnimationFrame(loop); }
    function build() {
      root.classList.add('has-dots');   // 캔버스는 이 클래스가 있어야 크기가 생김
      if (!layout()) { root.classList.remove('has-dots'); return; }
      ok = true; draw();
    }
    function start() {
      var go = function () { build(); };
      if (document.fonts && document.fonts.load) document.fonts.load('700 100px Syncopate').then(go, go); else go();
    }
    intro.addEventListener('pointermove', function (e) {
      if (!ok || e.pointerType !== 'mouse' || !live()) return;
      var r = cv.getBoundingClientRect();
      px = (e.clientX - r.left) * W / r.width; py = (e.clientY - r.top) * H / r.height;
      wake();
    }, { passive: true });
    intro.addEventListener('pointerleave', function () { px = -1e5; py = -1e5; wake(); });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { vis = es[0].isIntersecting; if (vis) wake(); }).observe(cv);
    window.addEventListener('resize', function () { if (ok) { layout(); draw(); } }, { passive: true });
    start();
    return { rebuild: function () { if (ok) { layout(); draw(); } } };
  })();

  /* ---- 08.3 라인시트: 폴더 열림 → 레일 · 구분 필터 · 행거 흔들림(쓸기) · 선택(들어 올림 + 상세) · 코트 앞/뒤 비교
     흔들림: 진자 스프링(약 0.9Hz, 감쇠 12%). 커서가 행거 중심선을 지나가면 그 속도만큼 각속도를 준다. 모두 멈추면 루프 정지 */
  var LS = (function () {
    var el = document.getElementById('ch-8-3');
    if (!el) return null;
    var tabs = Array.prototype.slice.call(el.querySelectorAll('.ls-tab'));
    var lis = Array.prototype.slice.call(el.querySelectorAll('.ls-h'));
    var btns = lis.map(function (li) { return li.querySelector('.ls-hb'); });
    var card = document.getElementById('ls-card'), go = document.getElementById('ls-go');
    var out = { g: document.getElementById('ls-dg'), n: document.getElementById('ls-dn'), p: document.getElementById('ls-dp'), c: document.getElementById('ls-dc'), m: document.getElementById('ls-dm') };
    var stage = el.querySelector('.ls-stage');
    var N2 = lis.length, th = new Float32Array(N2), om = new Float32Array(N2), lift = new Float32Array(N2), sel = -1, raf = 0, last = 0, opened = false, hold = false;
    var W0 = 2 * Math.PI * 0.9, Z = 0.12, lastX = null, lastT = 0;
    function still() { return mqReduce.matches || isPrint; }
    btns.forEach(function (b, i) { b.style.transitionDelay = (520 + i * 40) + 'ms'; });
    function paint(i) {
      var l = lift[i], t = 'translate3d(0,' + (-14 * l).toFixed(2) + 'px,0) rotate(' + th[i].toFixed(3) + 'deg)';   // 들어 올림은 위로만(태그가 레일 띠 밖으로 나가지 않게)
      btns[i].style.transform = (Math.abs(th[i]) < 0.001 && l < 0.001) ? '' : t;
    }
    function step(now) {
      raf = 0;
      var dt = last ? Math.min(0.05, (now - last) / 1000) : 0.016; last = now;
      var busy = false;
      for (var i = 0; i < N2; i++) {
        var tg = i === sel ? 1 : 0;
        if (i === sel) { th[i] *= 0.8; om[i] *= 0.6; }
        var a = -W0 * W0 * th[i] - 2 * Z * W0 * om[i];
        om[i] += a * dt; th[i] += om[i] * dt;
        lift[i] += (tg - lift[i]) * (1 - Math.pow(0.001, dt));   // 약 0.3s에 들어 올림
        if (Math.abs(th[i]) < 0.03 && Math.abs(om[i]) < 0.2) { th[i] = 0; om[i] = 0; } else busy = true;
        if (Math.abs(lift[i] - tg) < 0.002) lift[i] = tg; else busy = true;
        paint(i);
      }
      if (busy) raf = window.requestAnimationFrame(step); else last = 0;
    }
    function kick() { if (!raf && !still()) { last = 0; raf = window.requestAnimationFrame(step); } }
    function snapAll() { for (var i = 0; i < N2; i++) { th[i] = 0; om[i] = 0; lift[i] = i === sel ? 1 : 0; paint(i); } }
    stage.addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse' || still()) return;
      var now = performance.now(), x = e.clientX;
      if (lastX !== null && now - lastT < 120) {
        var vx = (x - lastX) / Math.max(8, now - lastT) * 1000;   // px/s
        var lo = Math.min(lastX, x) - 6, hi = Math.max(lastX, x) + 6;
        for (var i = 0; i < N2; i++) {
          if (i === sel || lis[i].classList.contains('is-off')) continue;
          var r = btns[i].getBoundingClientRect(), cx = r.left + r.width / 2;
          if (cx >= lo && cx <= hi && e.clientY > r.top && e.clientY < r.bottom) { om[i] += Math.max(-70, Math.min(70, vx * 0.05)); }
        }
        kick();
      }
      lastX = x; lastT = now;
    }, { passive: true });
    stage.addEventListener('pointerleave', function () { lastX = null; });
    function filter(f) {
      tabs.forEach(function (t) { t.setAttribute('aria-pressed', t.getAttribute('data-f') === f ? 'true' : 'false'); });
      lis.forEach(function (li) { li.classList.toggle('is-off', f !== '*' && li.getAttribute('data-g') !== f); });
    }
    tabs.forEach(function (t) { t.addEventListener('click', function () { filter(t.getAttribute('data-f')); }); });
    function select(i, instant) {
      if (sel === i) i = -1;
      if (sel >= 0) { lis[sel].classList.remove('is-sel'); btns[sel].setAttribute('aria-pressed', 'false'); var ci = lis[sel].querySelector('.ls-cmp-in'); if (ci) ci.tabIndex = -1; }
      sel = i;
      card.classList.toggle('is-on', i >= 0);
      if (i >= 0) {
        var b = btns[i];
        lis[i].classList.add('is-sel'); b.setAttribute('aria-pressed', 'true');
        out.g.textContent = b.getAttribute('data-g'); out.n.textContent = b.getAttribute('data-name');
        out.p.textContent = b.getAttribute('data-price'); out.c.textContent = b.getAttribute('data-cost'); out.m.textContent = b.getAttribute('data-mu');
        go.setAttribute('href', '#ps-r-' + b.getAttribute('data-ref'));
        var cmp = lis[i].querySelector('.ls-cmp-in');
        if (cmp) { cmp.tabIndex = 0; cmp.value = 50; lis[i].style.setProperty('--c', '50%'); }
      }
      if (still() || instant) snapAll(); else kick();
    }
    btns.forEach(function (b, i) { b.addEventListener('click', function () { select(i); }); });
    Array.prototype.forEach.call(el.querySelectorAll('.ls-cmp-in'), function (inp) {
      inp.addEventListener('input', function () { inp.parentNode.style.setProperty('--c', inp.value + '%'); });
    });
    go.addEventListener('click', function () { var r = go.getAttribute('href').replace('#ps-r-', ''); if (PS) PS.open(r); });
    function open() {
      if (opened || hold) return;
      opened = true;
      el.classList.add('is-open');
      if (still()) return;
      setTimeout(function () {   // 덮개가 열린 뒤 행거가 하나씩 걸리며 흔들림
        for (var i = 0; i < N2; i++) om[i] += (i % 2 ? -1 : 1) * (14 + (i * 7) % 11);
        kick();
      }, 650);
    }
    function close(keep) { opened = false; hold = !!keep; el.classList.remove('is-open'); }
    return { el: el, idx: panels.indexOf(el), open: open, close: close, filter: filter, select: function (ref, instant) { for (var i = 0; i < N2; i++) if (lis[i].getAttribute('data-ref') === ref) { if (sel !== i) select(i, instant); return; } }, snap: snapAll };
  })();

  /* ---- 08.4 가격 표: 탭 2 · 머리 정렬(내림 ↔ 오름) · 행 펼침(원가 산식 + 메모, 한 번에 한 행) */
  var PS = (function () {
    var el = document.getElementById('ch-8-4');
    if (!el) return null;
    var tabs = Array.prototype.slice.call(el.querySelectorAll('.ps-tab'));
    var pans = tabs.map(function (t) { return document.getElementById(t.getAttribute('aria-controls')); });
    function tab(k, focus) {
      tabs.forEach(function (t, i) { t.setAttribute('aria-selected', i === k ? 'true' : 'false'); t.tabIndex = i === k ? 0 : -1; pans[i].classList.toggle('is-hide', i !== k); });
      if (focus) tabs[k].focus();
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { tab(i); });
      t.addEventListener('keydown', function (e) {
        if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
        e.preventDefault(); e.stopPropagation();
        tab((i + (e.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length, true);
      });
    });
    tab(0);
    var tables = Array.prototype.slice.call(el.querySelectorAll('.ps-tb'));
    function pairs(tb) { return Array.prototype.slice.call(tb.querySelectorAll('tr.ps-r')).map(function (r) { return [r, r.nextElementSibling]; }); }
    function expand(row, on) {
      var tb = row.closest('table'), d = row.nextElementSibling, b = row.querySelector('.ps-ex');
      if (on === undefined) on = !row.classList.contains('is-open');
      if (on) pairs(tb).forEach(function (p) { if (p[0] !== row && p[0].classList.contains('is-open')) expand(p[0], false); });
      row.classList.toggle('is-open', on); d.classList.toggle('is-open', on); b.setAttribute('aria-expanded', on ? 'true' : 'false');
    }
    tables.forEach(function (tb) {
      var body = tb.tBodies[0];
      pairs(tb).forEach(function (p) {
        p[0].addEventListener('click', function (e) { if (e.target.closest('.ps-ex') && e.detail === 0) { expand(p[0]); return; } expand(p[0]); });
      });
      Array.prototype.forEach.call(tb.querySelectorAll('.ps-sort'), function (sb) {
        sb.addEventListener('click', function () {
          var th0 = sb.parentNode, k = sb.getAttribute('data-k');
          var dir = th0.getAttribute('aria-sort') === 'descending' ? 'ascending' : 'descending';
          Array.prototype.forEach.call(tb.querySelectorAll('th[aria-sort]'), function (h) { h.setAttribute('aria-sort', 'none'); });
          th0.setAttribute('aria-sort', dir);
          var ps = pairs(tb).sort(function (a, b) { var x = +a[0].getAttribute('data-' + k), y = +b[0].getAttribute('data-' + k); return (dir === 'descending' ? y - x : x - y) || (+a[0].getAttribute('data-i') - +b[0].getAttribute('data-i')); });
          ps.forEach(function (p) { body.appendChild(p[0]); body.appendChild(p[1]); });
        });
      });
    });
    function open(ref, quiet) {
      var row = document.getElementById('ps-r-' + ref);
      if (!row) return;
      tab(0); expand(row, true);
      if (quiet) return;
      row.classList.remove('is-hit'); void row.offsetWidth; row.classList.add('is-hit');
    }
    return { el: el, open: open, tab: tab, sort: function (k) { var b = el.querySelector('.ps-sort[data-k="' + k + '"]'); if (b) b.click(); } };
  })();
  window.__texoLS = LS; window.__texoPS = PS;   // tools/audit.html 캡처용(폴더 닫힘 · 선택 · 펼침)


  /* ---------------------------------------------------------- 시작 */
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', function () { measure(); onScroll(); }, { passive: true });
  if (mqWide.addEventListener) {
    mqWide.addEventListener('change', setMode);
    mqReduce.addEventListener('change', setMode);
  } else if (mqWide.addListener) {
    mqWide.addListener(setMode); mqReduce.addListener(setMode);
  }
  window.addEventListener('load', function () { state.snap = true; measure(); update(); });   // v6: load(감사 도구 포함)는 관성 없이 바로 목표 위치
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { measure(); update(); });
  setMode();
  if (mode === 'roll') reveal(0); else panels[0].classList.add('is-in');
  // 딥 링크는 레이아웃(폰트)이 잡힌 뒤에 한 번만
  // 처음 열 때 #id: 폰트 · 이미지가 늦게 잡혀도 사용자가 움직이기 전까지는 다시 맞춤
  var moved = false;
  ['wheel', 'touchstart', 'keydown', 'pointerdown'].forEach(function (ev) { window.addEventListener(ev, function () { moved = true; }, { passive: true, once: true }); });
  function deep() { if (!isPrint && deepId && !moved) { measure(); goHash(false, deepId); state.snap = true; update(); } }
  window.addEventListener('load', function () {
    if (isPrint) return;
    if (state.ready || state.hashOnce) return;  // 처음 한 번만(이후 load 재발생에 다시 점프하지 않음)
    state.hashOnce = true;
    setTimeout(function () { deep(); state.ready = true; update(); }, 60);
    setTimeout(deep, 600); setTimeout(deep, 1500);
  });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { setTimeout(deep, 0); });
  // 지연 로드 이미지가 들어오면 연결 전환 좌표(Ch4 → Ch5 등)를 다시 잰다. 안 재면 크기 0으로 연결이 꺼지고 일반 롤이 돈다
  var remeasure = 0;
  track.addEventListener('load', function (e) {
    if (e.target.tagName !== 'IMG' || remeasure) return;
    remeasure = window.requestAnimationFrame(function () { remeasure = 0; measure(); update(); });
  }, true);
})();
