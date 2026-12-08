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
  // v3.2 인트로 원단 롤
  var bolt = { roll: document.querySelector('.bolt-roll'), tex: document.querySelector('.bolt-tex'), strip: document.querySelector('.bolt-strip-in'), k: -1 };

  var N = panels.length;
  var mode = '';
  var M = { vw: 0, vh: 0, rollTop: 0, S: 1, A: [], B: [], narrow: [], finTop: 0, finS: 1, docMax: 1, chapterBeat: [] };
  var state = { active: -1, stamped: -1, lot: null, l: '', r: '', peek: -1, ticking: false, clip: [], depth: [], fold: -1, hemHover: false, hemTap: false, lensUsed: false, hint: null };

  // 인쇄용: 모든 이미지 즉시 로드
  if (isPrint) {
    document.querySelectorAll('img').forEach(function (img) {
      img.loading = 'eager';
      img.src = img.getAttribute('src').replace('assets/img/', 'assets/img/print/').replace(/\.webp$/, '.jpg');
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
    M.finTop = pageTop(finaleEl);
    M.finS = Math.max(1, finaleEl.offsetHeight - M.vh);
    M.docMax = Math.max(1, root.scrollHeight - M.vh);
    M.chapterBeat = [];
    panels.forEach(function (p, i) { if (p.hasAttribute('data-chapter')) M.chapterBeat.push(i); });
    // 셀비지 X 위치 = 각 챕터 정지 구간 중앙의 문서 진행도
    marks.forEach(function (m, k) {
      var i = M.chapterBeat[k];
      var y = M.rollTop + ((i + 0.5) / N) * M.S;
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
      return { x: lerp(M.B[i], M.A[i + 1], smoother(s2)), beat: i, s: s2, next: i + 1 };
    }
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
  function setBolt(r) {
    if (!bolt.roll) return;
    var k = Math.round(r * 1000);
    if (k === bolt.k) return;
    bolt.k = k;
    bolt.roll.style.transform = k ? 'scaleX(' + (1 - 0.45 * r).toFixed(4) + ')' : '';
    bolt.tex.style.transform = k ? 'translate(' + (-440 * r).toFixed(1) + 'px,0)' : '';
    bolt.strip.style.transform = 'translate3d(' + ((1 - r) * 100).toFixed(2) + '%,0,0)';
  }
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

    var u = clamp((y - M.rollTop) / M.S, 0, 1) * N;
    var t = trackX(u);
    setPeek(t.s === 0 && t.next === undefined && M.narrow[t.beat] && t.beat < N - 1 ? t.beat + 1 : -1);
    track.style.transform = 'translate3d(' + (-t.x).toFixed(2) + 'px,0,0)';
    for (var pi = 0; pi < N; pi++) {
      if (tiles[pi]) setClip(pi, smoother(clamp((u - pi + 0.2) / 0.4, 0, 1)));  // v3.2: 선형 → smootherstep(정지 시작에서 멈칫하지 않게)
      if (depthImg[pi].length) setDepth(pi, clamp(t.x - (M.A[pi] + M.B[pi]) / 2, -400, 400));
    }
    setBolt(smoother(clamp((u - 0.15) / 0.9, 0, 1)));  // 인트로 정지 뒤쪽(0.15~0.8)에서 풀리기 시작해 이동 구간 중간(1.05)에 끝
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
    lensHint.classList.toggle('on-dark', dark);
    var hint = !state.lensUsed && cur === M.chapterBeat[0] && t.s === 0 && !atEnd;
    if (hint !== state.hint) { state.hint = hint; lensHint.classList.toggle('is-show', hint); }

    if (stamped !== state.stamped) {
      state.stamped = stamped;
      marks.forEach(function (m, k) { m.classList.toggle('is-on', k < stamped); });
      hudN.textContent = (stamped < 10 ? '0' : '') + stamped;
    }
    state.active = cur;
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
        if (bolt.roll) { bolt.roll.style.transform = ''; bolt.tex.style.transform = ''; bolt.strip.style.transform = ''; bolt.k = -1; }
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
      list.push(i === 0 ? M.rollTop : M.rollTop + ((i + 0.5) / N) * M.S);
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
    if (mode !== 'roll' || e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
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
    if ((e.key === 'l' || e.key === 'L') && !e.altKey && !e.ctrlKey && !e.metaKey && mode === 'roll') {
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
})();
