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
  var unroll = document.getElementById('unroll');
  var urTex = unroll && unroll.querySelector('.ur-tex');
  var weaves = panels.map(function (p) { return p.querySelector('[data-weave]'); });
  function beatId(id) { var el = document.getElementById(id); return el ? panels.indexOf(el) : -1; }

  var N = panels.length;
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
    if (unroll) unroll.style.width = M.dmax + 'px';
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
  function trackX(u) {
    var i = Math.floor(u), f = u - i;
    if (i >= N) return { x: M.B[N - 1], beat: N - 1, s: 0 };
    if (i > 0 && f < 0.2) {
      var s1 = 0.5 + f / 0.4;
      return { x: lerp(M.B[i - 1], M.A[i], smoother(s1)), beat: i, s: s1 };
    }
    if (i < N - 1 && f > 0.8) {
      var s2 = (f - 0.8) / 0.4;
      if (i === LK.i45) return { x: M.B[i], beat: i, s: s2, next: i + 1 };   // v5 §5 Ch4 → Ch5: 화면이 덮이는 동안 트랙은 멈췄다가
      return { x: lerp(M.B[i], M.A[i + 1], smoother(s2)), beat: i, s: s2, next: i + 1 };
    }
    if (i > 0 && f < 0.2 && i - 1 === LK.i45) return { x: M.A[i], beat: i, s: 0.5 + f / 0.4 };  // 가운데(종이 면이 덮은 뒤)에서 Ch5로 건너뜀
    var lo = i > 0 ? 0.2 : 0, hi = i < N - 1 ? 0.8 : 1;
    return { x: lerp(M.A[i], M.B[i], clamp((f - lo) / (hi - lo), 0, 1)), beat: i, s: 0 };
  }

  /* v3 마스크 리빌: 타일이 진입 구간(앞 비트 퇴장 20% + 이 비트 진입 20%)에서 왼→오 inset 해제.
     사진 블리드가 잘리지 않게 위아래는 음수 inset */
  function setClip(i, r) {
    var el = tiles[i]; if (!el) return;
    var k = Math.round(r * 1000);
    if (state.clip[i] === k) return;
    state.clip[i] = k;
    el.style.clipPath = k >= 1000 ? '' : 'inset(-25% ' + ((1 - r) * 100).toFixed(2) + '% -25% 0)';
  }
  /* v3 깊이 레이어: 트랙 이동량 d(정지 중앙 기준)에 대해 사진 0.92배, 라벨 1.06배 속도. 최대 24px */
  function setDepth(i, d) {
    if (!depthImg[i].length) return;
    var k = Math.round(d);
    if (state.depth[i] === k) return;
    state.depth[i] = k;
    var a = clamp(0.08 * d, -24, 24), b = clamp(-0.06 * d, -24, 24);
    depthImg[i].forEach(function (el) { el.style.transform = k ? 'translate3d(' + a.toFixed(1) + 'px,0,0)' : ''; });
    depthLab[i].forEach(function (el) { el.style.transform = k ? 'translate3d(' + b.toFixed(1) + 'px,0,0)' : ''; });
  }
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
    if (p && !p.classList.contains('is-in')) p.classList.add('is-in');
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
  var LK = { i45: -1, i56: -1, iL9: -1, on: '' };
  var lk45 = document.getElementById('lk45');
  var lkx = document.getElementById('lkx');
  var L45 = lk45 ? { bd: lk45.querySelector('.lk-bd'), p: lk45.querySelector('.lk-p'), p1: lk45.querySelector('.lk-p1'), p2: lk45.querySelector('.lk-p2'),
    sh: lk45.querySelector('.lk-p2 em'), env: lk45.querySelector('.lk-env'), lid: lk45.querySelector('.lk-lid'), lidSh: lk45.querySelector('.lk-lid em') } : null;
  var LX = lkx ? { a: lkx.querySelector('.lkx-a'), b: lkx.querySelector('.lkx-b'), hidden: null, key: '' } : null;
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
    LK.i45 = -1; LK.i56 = -1; LK.iL9 = -1;
    if (mode !== 'roll') return;
    var b4 = beatId('ch-4'), b5 = beatId('ch-5'), b6 = beatId('ch-6'), bl = beatId('laser'), b9 = beatId('ch-9');
    var img4 = document.querySelector('#ch-4 .hem-stage img'), img5 = document.querySelector('#ch-5 .photo img'),
        img6 = document.querySelector('#ch-6 .photo img'), imgL = document.querySelector('#laser .lz-img img'), img9 = document.querySelector('#ch-9 .photo img');
    if (L45 && b4 >= 0 && b5 === b4 + 1 && img4 && img5 && img5.offsetWidth) {
      LK.i45 = b4;
      G.p4 = offIn(img4); G.i5 = offIn(img5);
      G.env = sub(G.i5, 0.764, 0.315, 0.96, 0.93);   // ch5-inside-out.webp 안 글라신 봉투
      L45.p.style.width = G.p4.w + 'px'; L45.p.style.height = G.p4.h + 'px';
    }
    if (LX && b6 === b5 + 1 && img5 && img6 && img6.offsetWidth) {
      LK.i56 = b5; G.sw = sub(offIn(img5), 0.343, 0.62, 0.418, 0.84); G.i6 = offIn(img6);   // 패키지 카드 위 스와치 사각형
    }
    if (LX && bl >= 0 && b9 === bl + 1 && imgL && img9 && img9.offsetWidth) {
      LK.iL9 = bl; G.iL = offIn(imgL); G.i9 = offIn(img9);
      G.box = (imgL.parentNode.getAttribute('data-box') || '0,0,1,1').split(',').map(Number);
    }
  }

  // 전환 진행도 s(0..1): 비트 i 정지 끝(i+0.8) → 비트 i+1 정지 시작(i+1.2)
  function transS(u, i) { return clamp((u - i - 0.8) / 0.4, 0, 1); }

  function fabric(u, t) {
    var vw = M.vw, vh = M.vh;
    // ---- 1-5 두루마리: 들어오는 패널의 앞쪽 가장자리에 말린 롤, 풀리며 지름이 0으로
    var pi = t.next !== undefined ? t.beat : (t.s ? t.beat - 1 : -1);
    var s = pi >= 0 ? transS(u, pi) : 0;
    var linked = pi === LK.i45 || pi === LK.i56 || pi === LK.iL9;
    if (unroll) {
      if (pi >= 0 && s > 0 && s < 1 && !linked) {
        var edge = panels[pi + 1].offsetLeft - t.x;
        var D = M.dmax * (1 - smoother(s));
        unroll.style.visibility = D > 2 ? 'visible' : 'hidden';
        unroll.style.transform = 'translate3d(' + edge.toFixed(1) + 'px,0,0) scaleX(' + (D / M.dmax).toFixed(4) + ')';
        urTex.style.transform = 'translate3d(' + ((edge * 0.35) % 12).toFixed(1) + 'px,0,0)';
      } else if (unroll.style.visibility !== 'hidden') unroll.style.visibility = 'hidden';
    }
    // ---- 1-6 짜임 마스크: 들어오는 전환의 뒤쪽 70%에서 경사(세로 띠) → 위사(가로 띠). 정지 시작에서 끝남
    for (var j = 0; j < N; j++) if (weaves[j]) weave(weaves[j], j > 0 ? clamp((transS(u, j - 1) - 0.3) / 0.7, 0, 1) : 1);
    // ---- §5 연결
    link45(pi === LK.i45 ? s : 0);
    if (pi >= 0 && pi === LK.i56) linkX('56', s, t.x); else if (pi >= 0 && pi === LK.iL9) linkX('L9', s, t.x); else linkX('', 0, 0);
  }

  function weave(el, p) {
    var k = Math.round(p * 500);
    if (el._wk === k) return;
    el._wk = k;
    if (k >= 500) { el.style.clipPath = ''; return; }
    var W = el.offsetWidth, H = el.offsetHeight, NW = 14, NH = clamp(Math.round(14 * H / W), 8, 16);
    var cw = W / NW, rh = H / NH, a = clamp(p / 0.6, 0, 1), b = clamp((p - 0.35) / 0.65, 0, 1), d = '';
    for (var i = 0; i < NW; i++) {   // 경사: 위에서 아래로, 왼쪽 띠부터
      var hh = H * smoother(clamp(a * 1.7 - (i / NW) * 0.7, 0, 1));
      if (hh > 0.5) d += 'M' + (i * cw + cw * 0.2).toFixed(1) + ' 0h' + (cw * 0.6).toFixed(1) + 'v' + hh.toFixed(1) + 'h' + (-cw * 0.6).toFixed(1) + 'Z';
    }
    for (var r = 0; r < NH; r++) {   // 위사: 북이 오가듯 짝수 줄은 왼쪽에서, 홀수 줄은 오른쪽에서
      var ww = W * smoother(clamp(b * 1.7 - (r / NH) * 0.7, 0, 1));
      if (ww < 0.5) continue;
      var x0 = r % 2 ? W - ww : 0;
      d += 'M' + x0.toFixed(1) + ' ' + (r * rh).toFixed(1) + 'h' + ww.toFixed(1) + 'v' + (rh + 0.5).toFixed(1) + 'h' + (-ww).toFixed(1) + 'Z';
    }
    el.style.clipPath = d ? 'path("' + d + '")' : 'inset(0 0 100% 0)';
  }

  /* Ch4 → Ch5: 0–.3 밑단으로 다가감(종이 면이 Ch4를 덮음) · .18–.34 바지 한 폭만 남김 · .32–.5 반으로 접힘
     · .42–.62 글라신 봉투로 들어가 Ch5 사진 속 봉투 자리로 · .5–.64 바닥이 닫힌 인디고 폴더로 · .64–1 덮개가 rotate3d로 열리며 Ch5 */
  function link45(s) {
    if (!L45) return;
    var on = s > 0 && s < 1 && LK.i45 >= 0;
    if (!on) { if (lk45.style.visibility !== 'hidden') lk45.style.visibility = 'hidden'; return; }
    lk45.style.visibility = 'visible';
    var vw = M.vw, vh = M.vh, P = at(G.p4, M.B[LK.i45]), E = at(G.env, M.A[LK.i45 + 1]);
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

  /* 공유 요소 연결: 앞 장의 작은 조각이 다음 장의 사진 자리로 옮겨 가며 커짐 (Ch5 스와치 → Ch6, 레이저 엉겅퀴 → Ch9 코트 전체) */
  function linkX(key, s, x) {
    if (!LX) return;
    var on = key && s > 0 && s < 1;
    if (!on) {
      if (LX.key) { lkx.style.visibility = 'hidden'; if (LX.hidden) LX.hidden.style.visibility = ''; LX.hidden = null; LX.key = ''; }
      return;
    }
    var i = key === '56' ? LK.i56 : LK.iL9, k = smoother(s), r0, r1, dst;
    if (LX.key !== key) {
      if (LX.hidden) LX.hidden.style.visibility = '';
      LX.key = key;
      dst = key === '56' ? document.querySelector('#ch-6 .photo img') : document.querySelector('#ch-9 .photo img');
      LX.hidden = dst; dst.style.visibility = 'hidden';
      var a = LX.a.style, b = LX.b.style;
      if (key === '56') {
        var src5 = document.querySelector('#ch-5 .photo img').currentSrc;
        a.backgroundImage = 'url("' + src5 + '")';
        a.width = (100 / 0.075).toFixed(2) + '%'; a.height = (100 / 0.22).toFixed(2) + '%';
        a.left = (-0.343 / 0.075 * 100).toFixed(2) + '%'; a.top = (-0.62 / 0.22 * 100).toFixed(2) + '%';
        b.backgroundImage = 'url("' + dst.currentSrc + '")'; b.display = '';
      } else {
        a.backgroundImage = 'url("' + dst.currentSrc + '")';
        a.width = a.height = '100%'; a.left = a.top = '0';
        b.display = 'none';
      }
    }
    var x0 = M.B[i], x1 = M.A[i + 1], box = G.box;
    if (key === '56') {
      r0 = at(G.sw, x0); r1 = at(G.i6, x1);
      var R = lerpR(r0, r1, k);
      LX.b.style.opacity = smoother(clamp((s - 0.3) / 0.45, 0, 1)).toFixed(3);
      lkx.style.clipPath = '';
      place(R, r1);
    } else {
      var src = at(G.iL, x0), bw = box[2] - box[0], bh = box[3] - box[1];
      r0 = { x: src.x - box[0] * src.w / bw, y: src.y - box[1] * src.h / bh, w: src.w / bw, h: src.h / bh };
      r1 = at(G.i9, x1);
      var Rc = lerpR(r0, r1, k), kc = 1 - smoother(clamp(s / 0.65, 0, 1));
      lkx.style.clipPath = 'inset(' + (box[1] * kc * 100).toFixed(2) + '% ' + ((1 - box[2]) * kc * 100).toFixed(2) + '% ' + ((1 - box[3]) * kc * 100).toFixed(2) + '% ' + (box[0] * kc * 100).toFixed(2) + '%)';
      place(Rc, r1);
    }
    lkx.style.visibility = 'visible';
  }
  function place(R, base) {   // 상자는 도착 크기로 두고 transform으로만 옮기고 줄임
    lkx.style.width = base.w + 'px'; lkx.style.height = base.h + 'px';
    lkx.style.transform = 'translate3d(' + R.x.toFixed(1) + 'px,' + R.y.toFixed(1) + 'px,0) scale(' + (R.w / base.w).toFixed(4) + ',' + (R.h / base.h).toFixed(4) + ')';
  }
  function fabricOff() {
    if (unroll) unroll.style.visibility = 'hidden';
    weaves.forEach(function (el) { if (el) { el.style.clipPath = ''; el._wk = -1; } });
    link45(0); linkX('', 0, 0);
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
    var u = uOf(y);
    var t = trackX(u);
    if (WS >= 0) setSheet(clamp((u - WS - 0.2) / 0.6, 0, 1));
    setPeek(t.s === 0 && t.next === undefined && M.narrow[t.beat] && t.beat < N - 1 ? t.beat + 1 : -1);
    track.style.transform = 'translate3d(' + (-t.x).toFixed(2) + 'px,0,0)';
    for (var pi = 0; pi < N; pi++) {
      if (tiles[pi]) setClip(pi, pi === LK.i45 + 1 ? 1 : smoother(clamp((u - pi + 0.2) / 0.4, 0, 1)));  // v3.2: 선형 → smootherstep(정지 시작에서 멈칫하지 않게)
      if (depthImg[pi].length) setDepth(pi, clamp(t.x - (M.A[pi] + M.B[pi]) / 2, -400, 400));
    }
    fabric(u, t);
    if (hem) {
      var hb = panels.indexOf(hem.closest('[data-beat]'));
      setFold(ease(clamp((u - hb - 0.22) / 0.26, 0, 1)));  // 정지 앞쪽 절반에서 접힘 완료 → 키보드 정지(정지 중앙)에서는 접힌 상태(X 보임)
    }

    // 현재 비트: 전환 중이면 절반 넘은 쪽
    var cur = t.next !== undefined ? (t.s >= 0.5 ? t.next : t.beat) : (t.s && t.s < 0.5 ? t.beat - 1 : t.beat);
    cur = clamp(cur, 0, N - 1);
    reveal(cur);
    if (t.next !== undefined && t.s > 0.3) reveal(t.next);
    if (cur >= N - 3) Finale.preload();               // Ch8부터 피날레 미리 로드
    // v5.1 앞뒤 두 비트 이미지를 미리 받음: 가로 트랙은 잘린(clip) 영역이라 지연 로드가 화면에 들어온 뒤에야 시작돼 전환 중 빈 타일이 보였다
    for (var pre = Math.max(0, cur - 1); pre <= Math.min(N - 1, cur + 2); pre++) {
      if (state['pre' + pre]) continue;
      state['pre' + pre] = true;
      panels[pre].querySelectorAll('img[loading="lazy"]').forEach(function (im) { im.loading = 'eager'; });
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
    // §8c 딥 링크: 정지 구간에 들어오면 주소의 #id를 그 비트로 (기록은 쌓지 않음)
    var hid = atEnd ? 'ending' : (y >= M.finTop - M.vh * 0.5 ? 'finale' : (t.s === 0 && t.next === undefined ? p.id : ''));
    if (hid && state.ready && hid !== state.hash) { state.hash = hid; if (('#' + hid) !== location.hash) history.replaceState(null, '', '#' + hid); }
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
      list.push(i === 0 ? M.rollTop : yOf(i + (i === WS ? 0.2 : 0.5)));   // 09.2는 지시서 맨 위(정지 시작)에서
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

  /* ---------------------------------------------------------- 시작 */
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', function () { measure(); onScroll(); }, { passive: true });
  if (mqWide.addEventListener) {
    mqWide.addEventListener('change', setMode);
    mqReduce.addEventListener('change', setMode);
  } else if (mqWide.addListener) {
    mqWide.addListener(setMode); mqReduce.addListener(setMode);
  }
  window.addEventListener('load', function () { measure(); update(); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { measure(); update(); });
  setMode();
  if (mode === 'roll') reveal(0); else panels[0].classList.add('is-in');
  // 딥 링크는 레이아웃(폰트)이 잡힌 뒤에 한 번만
  // 처음 열 때 #id: 폰트 · 이미지가 늦게 잡혀도 사용자가 움직이기 전까지는 다시 맞춤
  var moved = false;
  ['wheel', 'touchstart', 'keydown', 'pointerdown'].forEach(function (ev) { window.addEventListener(ev, function () { moved = true; }, { passive: true, once: true }); });
  function deep() { if (!isPrint && deepId && !moved) { measure(); goHash(false, deepId); update(); } }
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
