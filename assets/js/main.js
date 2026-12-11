/* TEXO portfolio — v8 세로 에디토리얼 (바닐라, 의존성 없음)
   html.motion = 데스크톱(≥769) + 모션 허용 + 인쇄 아님. 그 밖은 정적 세로 흐름.
   스크롤 갱신은 rAF 한 번, transform · opacity만 씀. 감속 모드(mqReduce)면 모션 전부 끔 */
(function () {
  'use strict';

  var root = document.documentElement;
  var mqWide = window.matchMedia('(min-width: 769px)');
  var mqReduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  var isPrint = /[?&]print\b/.test(location.search);
  root.classList.add('js');

  function $(id) { return document.getElementById(id); }
  function all(sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smoother(t) { return t * t * t * (t * (t * 6 - 15) + 10); }
  function easeOut(t) { return 1 - Math.pow(1 - t, 3); }

  // 인쇄용: 모든 이미지 즉시 로드 + 인쇄용 jpg
  if (isPrint) {
    root.classList.add('is-print');
    all('img[src]').forEach(function (img) {
      img.loading = 'eager';
      img.removeAttribute('srcset');
      img.src = img.getAttribute('src').replace('assets/img/', 'assets/img/print/').replace('hero-bg-1600', 'hero-bg-1000').replace(/\.webp$/, '.jpg');
    });
  }

  var motion = false;
  function setMode() {
    motion = mqWide.matches && !mqReduce.matches && !isPrint;
    root.classList.toggle('motion', motion);
    if (!motion) heroReset();
    onScroll();
  }

  /* ---------------------------------------------------------- 0 내비 (21st 27428) + 단계 레일 (21st 45464) */
  var nav = $('nav'), navN = $('nav-n'), navS = $('nav-s'), navProg = $('nav-prog'), navMenu = $('nav-menu');
  var navMn = $('nav-mn'), navMs = $('nav-ms');
  var srail = $('srail');
  var stepLinks = all('a[data-step]');
  var stepSecs = all('main [data-step]');
  var STEPS = [];
  stepLinks.forEach(function (a) { var s = a.getAttribute('data-step'); if (STEPS.indexOf(s) < 0) STEPS.push(s); });
  var curStep = '';
  function setStep(st) {
    if (st === curStep) return;
    curStep = st;
    var k = STEPS.indexOf(st);
    stepLinks.forEach(function (a) { if (a.getAttribute('data-step') === st) a.setAttribute('aria-current', 'step'); else a.removeAttribute('aria-current'); });
    var n = k >= 0 ? ('0' + (k + 1)) : '', s = k >= 0 ? st : '';
    if (navN) navN.textContent = n;
    if (navS) navS.textContent = s;
    if (navMn) navMn.textContent = n;
    if (navMs) navMs.textContent = s || '과정';
  }
  var lastY = window.scrollY, compact = false;
  function navUpdate(y, vh, max) {
    if (!nav) return;
    nav.classList.toggle('is-floating', y > 8);
    var dy = y - lastY;
    if (y < vh * 0.6) compact = false;
    else if (dy > 4) compact = true;
    else if (dy < -4) compact = false;
    if (!mqWide.matches) compact = false;
    nav.classList.toggle('is-compact', compact);
    if (compact && nav.classList.contains('is-open')) menu(false);
    lastY = y;
    if (navProg) navProg.style.transform = 'scaleX(' + clamp(y / Math.max(1, max), 0, 1).toFixed(4) + ')';
    // 현재 단계: 34% 지점 마커 (21st 27428 · 45464 scrollspy)
    var mark = vh * 0.34, st = '';
    for (var i = 0; i < stepSecs.length; i++) {
      var r = stepSecs[i].getBoundingClientRect();
      if (r.top <= mark) st = stepSecs[i].getAttribute('data-step'); else break;
    }
    setStep(st);
    // 레일: 히어로 위 · 푸터(인디고) 위에서는 숨김
    if (srail) {
      var ft = $('ending'), hero = $('top');
      var heroOn = hero && hero.getBoundingClientRect().bottom > vh * 0.5;
      var ftOn = ft && ft.getBoundingClientRect().top < vh * 0.6;
      srail.classList.toggle('is-off', !!(heroOn || ftOn));
    }
  }
  function menu(on) {
    if (!nav || !navMenu) return;
    nav.classList.toggle('is-open', on);
    navMenu.setAttribute('aria-expanded', on ? 'true' : 'false');
  }
  if (navMenu) {
    navMenu.addEventListener('click', function () { menu(!nav.classList.contains('is-open')); });
    all('#nav-steps a').forEach(function (a) { a.addEventListener('click', function () { menu(false); }); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && nav.classList.contains('is-open')) { menu(false); navMenu.focus(); } });
  }

  /* ---------------------------------------------------------- 등장 (IntersectionObserver, 한 번) */
  var io = null;
  if ('IntersectionObserver' in window) {
    io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -12% 0px', threshold: 0.01 });
    all('[data-rv], .cl').forEach(function (el) { io.observe(el); });
  } else all('[data-rv], .cl').forEach(function (el) { el.classList.add('is-in'); });

  /* ---------------------------------------------------------- Ch1 · Ch2 스크롤 항목 (21st 18041): 화면 가운데 띠에 든 항목만 진하게 */
  var sxItems = all('.sx-it');
  if ('IntersectionObserver' in window) {
    var sxIo = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        e.target.classList.toggle('is-act', e.isIntersecting);
        if (e.isIntersecting) e.target.classList.add('was-act');
      });
    }, { rootMargin: '-38% 0px -38% 0px', threshold: 0 });
    sxItems.forEach(function (el) { sxIo.observe(el); });
  }
  // 각 열의 첫 항목은 처음부터 진하게(위쪽 빈칸 방지)
  all('.sx-r').forEach(function (r) { var f = r.querySelector('.sx-it'); if (f) f.classList.add('is-act', 'was-act'); });

  /* ---------------------------------------------------------- 1 히어로 v8.2: 고정된 동안 워드마크가 위로 빠지며 흐려짐 → 다음 장면(사진 + WEAVE · CUT · MARK) */
  var hero = $('top');
  var hWord = hero && hero.querySelector('.hero-word');
  var heroNote = hero && hero.querySelector('.hero-note'), heroTop = hero && hero.querySelector('.hero-top');
  var heroPin = hero && hero.querySelector('.hero-pin');
  function heroReset() {
    [hWord, heroNote, heroTop].forEach(function (el) { if (el) { el.style.transform = ''; el.style.opacity = ''; } });
  }
  var heroP = -1;
  function heroUpdate() {
    if (!motion || !hero || !heroPin) return;
    var run = hero.offsetHeight - heroPin.offsetHeight;
    var p = clamp(-hero.getBoundingClientRect().top / Math.max(1, run), 0, 1);
    if (Math.abs(p - heroP) < 0.0005) return;
    heroP = p;
    var t = smoother(p), vh = window.innerHeight;
    if (hWord) { hWord.style.transform = 'translate3d(0,' + (-t * vh * 0.32).toFixed(1) + 'px,0)'; hWord.style.opacity = clamp(1 - t * 1.25, 0, 1).toFixed(3); }
    var f = clamp(1 - t * 2, 0, 1).toFixed(3);
    if (heroNote) { heroNote.style.opacity = f; heroNote.style.transform = 'translate3d(0,' + (-t * vh * 0.12).toFixed(1) + 'px,0)'; }
    if (heroTop) { heroTop.style.opacity = clamp(1 - t * 4, 0, 1).toFixed(3); heroTop.style.transform = 'translate3d(0,' + (-t * vh * 0.6).toFixed(1) + 'px,0)'; }   // 위 선·메타가 올라가는 글자와 겹치지 않게 먼저 빠짐
    if (MESH) MESH.dim(t);
  }

  /* ---------------------------------------------------------- 메시 그라디언트 (21st 33527 Mesh Gradient 구조를 바닐라 WebGL로)
     색 4개(인디고 · 블루 · 에크루 · 짙은 인디고)를 천천히 도는 중심점에 두고 거리 가중으로 섞는다. 좌표는 사인 왜곡 + 소용돌이(swirl).
     흰 글자 대비 AA를 위해 밝기 상한(0.17)을 둔다. 화면 밖이면 rAF 정지, 감속 · 인쇄 · WebGL 없음이면 SVG 정지 그림(mesh-fb) */
  var MESH = (function () {
    var cv = $('mesh-gl');
    if (!cv || isPrint) return null;
    var gl = cv.getContext('webgl', { antialias: false, alpha: false, premultipliedAlpha: false, preserveDrawingBuffer: false });
    if (!gl) return null;
    var VS = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
    var FS = [
      'precision mediump float;',
      'uniform vec2 R;uniform float T;uniform float D;',
      'const vec3 C0=vec3(.122,.184,.290);',   // #1F2F4A
      'const vec3 C1=vec3(.239,.353,.996);',   // #3D5AFE
      'const vec3 C2=vec3(.929,.894,.827);',   // #EDE4D3
      'const vec3 C3=vec3(.180,.290,.478);',   // #2E4A7A
      'vec2 pt(float k,float t){return vec2(.5+.38*sin(t*(.21+.05*k)+k*1.9),.5+.34*cos(t*(.17+.04*k)+k*2.7));}',
      'void main(){',
      ' vec2 uv=gl_FragCoord.xy/R;float a=R.x/R.y;uv.y=1.-uv.y;',
      ' float t=T;',
      ' vec2 q=uv;',
      ' for(int i=1;i<5;i++){float fi=float(i);q.x+=.06/fi*sin(fi*2.3*q.y+t*.4+fi);q.y+=.06/fi*cos(fi*2.1*q.x+t*.33);}',   // 왜곡
      ' vec2 c=q-.5;float r=length(c);float ang=.9*(1.-smoothstep(0.,.7,r))*sin(t*.12);',            // 소용돌이
      ' c=mat2(cos(ang),-sin(ang),sin(ang),cos(ang))*c;q=c+.5;q.x*=a;',
      ' vec3 col=vec3(0.);float ws=0.;',
      ' vec2 p0=pt(0.,t);p0.x*=a;vec2 p1=pt(1.,t);p1.x*=a;vec2 p2=pt(2.,t);p2.x*=a;vec2 p3=pt(3.,t);p3.x*=a;',
      ' float w0=1./pow(distance(q,p0)+.05,3.);float w1=1./pow(distance(q,p1)+.05,3.)*1.6;',
      ' float w2=1./pow(distance(q,p2)+.05,3.)*.9;float w3=1./pow(distance(q,p3)+.05,3.)*.8;',
      ' col=(C0*w0+C1*w1+C2*w2+C3*w3)/(w0+w1+w2+w3);',
      ' float L=dot(pow(col,vec3(2.2)),vec3(.2126,.7152,.0722));col*=pow(min(1.,.17/max(L,.0001)),1./2.2);',   // 흰 글자 AA: 상대 휘도 상한 .17(대비 4.8:1 이상)
      ' col=mix(col,C0,D*.55);',
      ' col+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.;',   // 디더링(띠 방지)
      ' gl_FragColor=vec4(col,1.);}'
    ].join('\n');
    function sh(type, src) { var o = gl.createShader(type); gl.shaderSource(o, src); gl.compileShader(o); return gl.getShaderParameter(o, gl.COMPILE_STATUS) ? o : null; }
    var vs = sh(gl.VERTEX_SHADER, VS), fs = sh(gl.FRAGMENT_SHADER, FS);
    if (!vs || !fs) return null;
    var pr = gl.createProgram(); gl.attachShader(pr, vs); gl.attachShader(pr, fs); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null;
    gl.useProgram(pr);
    var buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    var loc = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    var uR = gl.getUniformLocation(pr, 'R'), uT = gl.getUniformLocation(pr, 'T'), uD = gl.getUniformLocation(pr, 'D');
    var raf = 0, vis = true, t0 = performance.now(), dimV = 0, SEED = 7.0, SCALE = 0.5;   // 반 해상도로 그려 늘림(부드러운 면이라 티 안 남, GPU 부담 1/4)
    function size() {
      var w = Math.max(2, Math.round(cv.clientWidth * SCALE)), h = Math.max(2, Math.round(cv.clientHeight * SCALE));
      if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; gl.viewport(0, 0, w, h); }
    }
    function draw(now) {
      size();
      var tt = mqReduce.matches ? SEED : SEED + (now - t0) / 1000 * 0.35;   // 아주 천천히
      gl.uniform2f(uR, cv.width, cv.height); gl.uniform1f(uT, tt); gl.uniform1f(uD, dimV);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    function loop(now) { raf = 0; if (!vis) return; draw(now); if (!mqReduce.matches) raf = requestAnimationFrame(loop); }
    function wake() { if (!raf && vis) raf = requestAnimationFrame(loop); }
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { vis = es[0].isIntersecting; if (vis) wake(); }).observe(cv);
    window.addEventListener('resize', wake, { passive: true });
    if (mqReduce.addEventListener) mqReduce.addEventListener('change', wake);
    draw(t0); root.classList.add('has-mesh'); wake();
    return { dim: function (d) { dimV = d; if (mqReduce.matches) wake(); } };
  })();

  /* ---------------------------------------------------------- 막 표지: 사진이 1.12 → 1 로 내려앉음 */
  var acts = all('.act-bg');
  function actUpdate(vh) {
    if (!motion) return;
    acts.forEach(function (img) {
      var r = img.parentNode.getBoundingClientRect();
      if (r.bottom < 0 || r.top > vh) return;
      var p = clamp((vh - r.top) / (vh + r.height * 0.5), 0, 1);
      img.style.transform = 'scale(' + (1.12 - 0.12 * easeOut(p)).toFixed(4) + ')';
    });
  }

  /* ---------------------------------------------------------- 스크롤 루프 */
  var ticking = false;
  function update() {
    ticking = false;
    var y = window.scrollY, vh = window.innerHeight, max = document.documentElement.scrollHeight - vh;
    navUpdate(y, vh, max);
    heroUpdate();
    actUpdate(vh);
  }
  function onScroll() { if (!ticking) { ticking = true; window.requestAnimationFrame(update); } }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', function () { heroP = -1; if (!motion) acts.forEach(function (i) { i.style.transform = ''; }); onScroll(); }, { passive: true });

  /* ---------------------------------------------------------- 하프톤 워드마크 (21st 37628 구조를 바닐라로)
     글자가 덮은 비율로 망점 크기(√coverage · gap · 0.56). 커서가 점을 밀고(스프링), 밀린 거리만큼 색이 바뀜. 클릭은 충격파.
     터치 · 감속 · 인쇄면 정지 망점. 화면 밖이면 그리지 않음 */
  var INKS = {
    indigo: { base: [31, 47, 74], warm: [61, 90, 254] },     // 인디고 → 블루 (RAW WHITE 위)
    paper: { base: [250, 248, 244], warm: [237, 228, 211], hot: true },   // v8.2 히어로: RAW WHITE → 에크루(메시 위)
    ecru: { base: [95, 127, 168], warm: [237, 228, 211] }    // --ind3 → 에크루 (푸터, 인디고 위)
  };
  function Halftone(cv) {
    if (!cv.getContext) return null;
    var host = cv.parentNode, ctx = cv.getContext('2d'), word = cv.getAttribute('data-word'), ink = INKS[cv.getAttribute('data-ink')] || INKS.indigo;
    var crop = cv.hasAttribute('data-crop');
    var D = null, n = 0, W = 0, H = 0, dpr = 1, gap = 6, R = 100, px = -1e5, py = -1e5, raf = 0, vis = true, ok = false, rings = [];
    var BK = 8, FILL = [];
    for (var b = 0; b <= BK; b++) { var k = b / BK; FILL.push('rgb(' + [0, 1, 2].map(function (j) { return Math.round(ink.base[j] + (ink.warm[j] - ink.base[j]) * k); }).join(',') + ')'); }
    function live() { return motion && finePointer.matches; }
    function layout() {
      W = cv.offsetWidth; H = cv.offsetHeight;
      if (!W || !H) return false;
      dpr = isPrint ? 2 : Math.min(2, window.devicePixelRatio || 1);
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      var t = host.querySelector('.hw-t'), cs = getComputedStyle(host), fs = parseFloat(cs.fontSize);
      var m = document.createElement('canvas'); m.width = W; m.height = H;
      var mc = m.getContext('2d', { willReadFrequently: true });
      mc.font = cs.fontWeight + ' ' + fs + 'px ' + cs.fontFamily;
      if ('letterSpacing' in mc && cs.letterSpacing !== 'normal') mc.letterSpacing = cs.letterSpacing;
      var met = mc.measureText(word), asc = met.actualBoundingBoxAscent || fs * 0.67;
      // 글자 상자(.hw-t) 기준: 캔버스는 사방 24px 더 크다. 대문자 윗선 = 상자 위, 기준선 = 상자 위 + 대문자 높이
      var tr = t.getBoundingClientRect(), cr = cv.getBoundingClientRect();
      var ox = tr.left - cr.left, oy = tr.top - cr.top;
      var lh = tr.height;
      mc.fillStyle = '#000'; mc.textBaseline = 'alphabetic';
      mc.fillText(word, ox, oy + (lh + asc) / 2);
      var img = mc.getImageData(0, 0, W, H).data;
      gap = Math.max(4, Math.min(11, fs / 26));
      R = Math.max(80, fs * 0.7);
      var cols = Math.ceil(W / gap), rows = Math.ceil(H / gap), tmp = [];
      for (var gy = 0; gy < rows; gy++) for (var gx = 0; gx < cols; gx++) {
        var sum = 0;
        for (var sy = 0; sy < 3; sy++) for (var sx = 0; sx < 3; sx++) {
          var x = Math.min(W - 1, Math.floor(gx * gap + (sx + 0.5) * gap / 3)), y = Math.min(H - 1, Math.floor(gy * gap + (sy + 0.5) * gap / 3));
          sum += img[(y * W + x) * 4 + 3];
        }
        var cov = sum / (9 * 255);
        if (cov < 0.06) continue;
        var hx = gx * gap + gap / 2, hy = gy * gap + gap / 2;
        tmp.push(hx, hy, Math.sqrt(cov) * gap * 0.56, hx, hy, 0, 0);   // home x, y · r · x, y · vx, vy
      }
      D = new Float32Array(tmp); n = tmp.length / 7;
      return true;
    }
    function draw(now) {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      var on = live(), moving = false, R2 = R * R, j, b2;
      var bucket = [];
      for (b2 = 0; b2 <= BK; b2++) bucket.push([]);
      rings = rings.filter(function (r) { return now - r.t < 900; });
      for (var i = 0; i < n; i++) {
        j = i * 7;
        var x = D[j + 3], y = D[j + 4], vx = D[j + 5], vy = D[j + 6];
        if (on) {
          var dx = x - px, dy = y - py, d2 = dx * dx + dy * dy;
          if (d2 < R2 && d2 > 0.01) { var d = Math.sqrt(d2), f = (1 - d / R) * 2.6; vx += dx / d * f; vy += dy / d * f; }
          for (var q = 0; q < rings.length; q++) {
            var rg = rings[q], rad = (now - rg.t) * 0.9, ex = x - rg.x, ey = y - rg.y, ed = Math.sqrt(ex * ex + ey * ey);
            if (ed > 0.01 && Math.abs(ed - rad) < 26) { var fr = (1 - Math.abs(ed - rad) / 26) * 3 * (1 - (now - rg.t) / 900); vx += ex / ed * fr; vy += ey / ed * fr; }
          }
          vx = (vx + (D[j] - x) * 0.05) * 0.84; vy = (vy + (D[j + 1] - y) * 0.05) * 0.84;
          x += vx; y += vy;
          if (Math.abs(vx) + Math.abs(vy) > 0.01 || Math.abs(x - D[j]) + Math.abs(y - D[j + 1]) > 0.05) moving = true; else { x = D[j]; y = D[j + 1]; vx = 0; vy = 0; }
        } else { x = D[j]; y = D[j + 1]; vx = 0; vy = 0; }
        D[j + 3] = x; D[j + 4] = y; D[j + 5] = vx; D[j + 6] = vy;
        var disp = Math.sqrt((x - D[j]) * (x - D[j]) + (y - D[j + 1]) * (y - D[j + 1]));
        bucket[Math.min(BK, Math.round(disp / 28 * BK))].push(i);
      }
      for (b2 = 0; b2 <= BK; b2++) {
        var L = bucket[b2]; if (!L.length) continue;
        ctx.fillStyle = FILL[b2];
        ctx.beginPath();
        for (var q2 = 0; q2 < L.length; q2++) {
          j = L[q2] * 7;
          var r = D[j + 2];
          ctx.moveTo(D[j + 3] + r, D[j + 4]);
          ctx.arc(D[j + 3], D[j + 4], r, 0, 6.2832);
        }
        ctx.fill();
      }
      return moving || rings.length > 0;
    }
    function loop(now) { raf = 0; if (!vis || !ok) return; if (draw(now)) raf = window.requestAnimationFrame(loop); }
    function wake() { if (!raf && vis && ok) raf = window.requestAnimationFrame(loop); }
    function build() {
      if (!layout()) return;
      ok = true; draw(performance.now());
    }
    var zone = host.closest('.hero-pin, .ft') || host;
    zone.addEventListener('pointermove', function (e) {
      if (!ok || e.pointerType !== 'mouse' || !live()) return;
      var r = cv.getBoundingClientRect();
      px = e.clientX - r.left; py = e.clientY - r.top;
      wake();
    }, { passive: true });
    zone.addEventListener('pointerleave', function () { px = -1e5; py = -1e5; wake(); });
    zone.addEventListener('click', function (e) {
      if (!ok || !live()) return;
      var r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
      if (x < 0 || y < 0 || x > W || y > H) return;
      rings.push({ x: x, y: y, t: performance.now() }); wake();
    });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { vis = es[0].isIntersecting; if (vis) wake(); }).observe(cv);
    return { build: build, rebuild: function () { if (ok) { layout(); draw(performance.now()); } } };
  }
  var HTS = [];
  if (!isPrint) {
    var startDots = function () {
      root.classList.add('has-dots');
      HTS = all('canvas.ht').map(Halftone).filter(Boolean);
      HTS.forEach(function (h) { h.build(); });
    };
    if (document.fonts && document.fonts.load) document.fonts.load('700 100px Syncopate').then(startDots, startDots); else startDots();
    var rz = 0;
    window.addEventListener('resize', function () { clearTimeout(rz); rz = setTimeout(function () { HTS.forEach(function (h) { h.rebuild(); }); }, 150); }, { passive: true });
  }

  /* ---------------------------------------------------------- Ch4 밑단: hover · focus · 탭으로 접기 */
  var hem = $('hem');
  if (hem) {
    var fold = 0, hemHover = false, hemTap = false;
    var setFold = function (v) {
      if (v === fold) return;
      fold = v;
      hem.classList.add('is-anim');
      hem.style.setProperty('--fold', String(v));
      hem.setAttribute('aria-pressed', v ? 'true' : 'false');
    };
    var hemSync = function () { setFold(hemHover || hemTap ? 1 : 0); };
    hem.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') { hemHover = true; hemSync(); } });
    hem.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') { hemHover = false; hemSync(); } });
    hem.addEventListener('click', function () { hemTap = !hemTap; if (!hemTap) hemHover = false; hemSync(); });
    hem.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); hemTap = !hemTap; hemSync(); } });
  }

  /* ---------------------------------------------------------- Ch5 · Ch6 룩북 (21st 44528): 썸네일 → 무대 교체 */
  all('.lk').forEach(function (lk) {
    var ts = all('.lk-t', lk), ms = all('.lk-m', lk), cur = lk.querySelector('.lk-cur'), name = lk.querySelector('.lk-name');
    function show(k) {
      ts.forEach(function (t, i) { t.setAttribute('aria-pressed', i === k ? 'true' : 'false'); });
      ms.forEach(function (m, i) { m.classList.toggle('is-on', i === k); });
      if (cur) cur.textContent = '0' + (k + 1);
      if (name) { var tl = ts[k].querySelector('.lk-tl'); name.textContent = tl ? tl.lastChild.textContent.trim() : ''; }
      lk.querySelector('.lk-main').classList.toggle('is-zoomable', !!ts[k].getAttribute('data-full'));
    }
    ts.forEach(function (t, i) {
      t.addEventListener('click', function () { show(i); });
      t.addEventListener('keydown', function (e) {
        if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp' && e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
        e.preventDefault();
        var k = (i + (e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : -1) + ts.length) % ts.length;
        show(k); ts[k].focus();
      });
    });
    lk.querySelector('.lk-main').addEventListener('click', function () {
      var t = ts.filter(function (x) { return x.getAttribute('aria-pressed') === 'true'; })[0];
      if (t && t.getAttribute('data-full')) lbOpen(lbKey(t), t);
    });
    show(0);
  });

  /* ---------------------------------------------------------- Ch9 앞 · 뒤 비교 (21st 1466): 드래그 · 마우스 따라가기 · 키보드(range) */
  var cmp = $('cmp'), cmpIn = $('cmp-in');
  if (cmp && cmpIn) {
    var setC = function (v) { v = clamp(v, 0, 100); cmp.style.setProperty('--c', v.toFixed(1) + '%'); cmpIn.value = Math.round(v); };
    cmpIn.addEventListener('input', function () { cmp.style.setProperty('--c', cmpIn.value + '%'); });
    var dragging = false;
    var fromX = function (e) { var r = cmp.getBoundingClientRect(); return (e.clientX - r.left) / r.width * 100; };
    cmp.addEventListener('pointerdown', function (e) { dragging = true; try { cmp.setPointerCapture(e.pointerId); } catch (_) {} setC(fromX(e)); });
    cmp.addEventListener('pointermove', function (e) { if (dragging || (e.pointerType === 'mouse' && finePointer.matches)) setC(fromX(e)); });
    cmp.addEventListener('pointerup', function () { dragging = false; });
    cmp.addEventListener('pointercancel', function () { dragging = false; });
  }

  /* ---------------------------------------------------------- 라이트박스: 썸네일(.rail-b · 룩북 장표)과 작업지시서(.sheet-b) 전체를 한 줄로 */
  var lb = $('lb');
  var lbImg = $('lb-img'), lbCap = $('lb-cap'), lbN = $('lb-n'), lbStage = $('lb-stage');
  var boards = [], lbAt = 0, lbFrom = null;
  function lbKey(b) {
    var f = b.getAttribute('data-full'), k = -1;
    for (var i = 0; i < boards.length; i++) if (boards[i].full === f) k = i;
    if (k < 0) { k = boards.length; boards.push({ full: f, label: b.getAttribute('data-label'), w: +b.getAttribute('data-w'), h: +b.getAttribute('data-h') }); }
    return k;
  }
  all('.rail-b, .sheet-b, .lk-t[data-full]').forEach(function (b) {
    var k = lbKey(b);
    if (!b.classList.contains('lk-t')) b.addEventListener('click', function () { lbOpen(k, b); });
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
    $('lb-close').focus();
  }
  if (lb) {
    $('lb-prev').addEventListener('click', function () { lbShow(lbAt - 1); });
    $('lb-next').addEventListener('click', function () { lbShow(lbAt + 1); });
    $('lb-close').addEventListener('click', function () { lb.close(); });
    lb.addEventListener('close', function () { root.classList.remove('lb-open'); lbImg.removeAttribute('src'); if (lbFrom) lbFrom.focus({ preventScroll: true }); });
    lb.addEventListener('click', function (e) { if (e.target === lb) lb.close(); });
    lbImg.addEventListener('click', function (e) {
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

  /* ---------------------------------------------------------- 작업지시서 돋보기(2.2배) */
  var sheet = $('sheet'), loupe = $('loupe');
  if (sheet && loupe) {
    var sImg = sheet.querySelector('img'), Z = 2.2;
    sheet.addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse') return;
      var r = sImg.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
      if (x < 0 || y < 0 || x > r.width || y > r.height) { loupe.classList.remove('is-on'); return; }
      if (!loupe.style.backgroundImage) loupe.style.backgroundImage = 'url("' + sheet.querySelector('.sheet-b').getAttribute('data-full') + '")';
      var L = loupe.offsetWidth, sr = sheet.getBoundingClientRect();
      loupe.style.backgroundSize = (r.width * Z).toFixed(0) + 'px ' + (r.height * Z).toFixed(0) + 'px';
      loupe.style.backgroundPosition = (L / 2 - x * Z).toFixed(1) + 'px ' + (L / 2 - y * Z).toFixed(1) + 'px';
      loupe.style.transform = 'translate3d(' + (e.clientX - sr.left - L / 2).toFixed(1) + 'px,' + (e.clientY - sr.top - L / 2).toFixed(1) + 'px,0)';
      loupe.classList.add('is-on');
    });
    sheet.addEventListener('pointerleave', function () { loupe.classList.remove('is-on'); });
  }

  /* ---------------------------------------------------------- 라인 연결: Ch7 칸을 누르면 같은 라인 품목이 08.2 사다리에서 강조 */
  var luBtns = all('.lu-c');
  var ldRows = all('.ld-r[data-code]');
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
  }
  luBtns.forEach(function (b) { b.addEventListener('click', function () { lineSet(b); }); });

  /* ---------------------------------------------------------- MD 시뮬레이터 (계산식은 sync_content.py sim_calc와 같음) */
  var simEl = $('sim');
  if (simEl) {
    var lines = JSON.parse(simEl.getAttribute('data-sim'));
    var ins = all('.sim-in', simEl);
    var fmt = function (v, d) { return v.toFixed(d).replace(/\B(?=(\d{3})+(?!\d))/g, ','); };
    var simRun = function () {
      var v = {};
      ins.forEach(function (i) { v[i.getAttribute('data-k')] = +i.value; $('sim-v-' + i.getAttribute('data-k')).textContent = i.value + '%'; });
      var tag = 0, pcs = 0, cost = 0;
      lines.forEach(function (l) { tag += l[0] * l[1]; pcs += l[0]; cost += l[0] * l[2]; });
      var full = tag * v.st / 100, sale = tag * Math.max(0, v.sell - v.st) / 100 * (1 - v.disc / 100);
      var carry = pcs * (1 - v.sell / 100), cogs = cost * v.sell / 100, rev = full + sale;
      var out = { tag: (tag / 1e8).toFixed(2), full: (full / 1e8).toFixed(2), sale: (sale / 1e8).toFixed(2), carry: fmt(Math.round(carry), 0), gm: (rev ? (rev - cogs) / rev * 100 : 0).toFixed(1) };
      Object.keys(out).forEach(function (k) { var o = $('sim-o-' + k); if (o && o.textContent !== out[k]) o.textContent = out[k]; });
    };
    ins.forEach(function (i) { i.addEventListener('input', simRun); });
    if (!isPrint) simRun();
  }

  /* ---------------------------------------------------------- 08.3 라인시트: 폴더 열림 → 레일 · 구분 필터 · 행거 흔들림 · 선택 · 코트 앞/뒤 비교 */
  var PS = null;
  var LS = (function () {
    var el = $('ch-8-3');
    if (!el) return null;
    var tabs = all('.ls-tab', el);
    var lis = all('.ls-h', el);
    var btns = lis.map(function (li) { return li.querySelector('.ls-hb'); });
    var card = $('ls-card'), go = $('ls-go');
    var out = { g: $('ls-dg'), n: $('ls-dn'), p: $('ls-dp'), c: $('ls-dc'), m: $('ls-dm') };
    var stage = el.querySelector('.ls-stage');
    var N2 = lis.length, th = new Float32Array(N2), om = new Float32Array(N2), lift = new Float32Array(N2), sel = -1, raf = 0, last = 0, opened = false, hold = false;
    var W0 = 2 * Math.PI * 0.9, ZT = 0.12, lastX = null, lastT = 0;
    function still() { return !motion; }
    btns.forEach(function (b, i) { b.style.transitionDelay = (520 + i * 40) + 'ms'; });
    function paint(i) {
      var l = lift[i], t = 'translate3d(0,' + (-14 * l).toFixed(2) + 'px,0) rotate(' + th[i].toFixed(3) + 'deg)';
      btns[i].style.transform = (Math.abs(th[i]) < 0.001 && l < 0.001) ? '' : t;
    }
    function step(now) {
      raf = 0;
      var dt = last ? Math.min(0.05, (now - last) / 1000) : 0.016; last = now;
      var busy = false;
      for (var i = 0; i < N2; i++) {
        var tg = i === sel ? 1 : 0;
        if (i === sel) { th[i] *= 0.8; om[i] *= 0.6; }
        var a = -W0 * W0 * th[i] - 2 * ZT * W0 * om[i];
        om[i] += a * dt; th[i] += om[i] * dt;
        lift[i] += (tg - lift[i]) * (1 - Math.pow(0.001, dt));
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
        var vx = (x - lastX) / Math.max(8, now - lastT) * 1000;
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
        var cmpI = lis[i].querySelector('.ls-cmp-in');
        if (cmpI) { cmpI.tabIndex = 0; cmpI.value = 50; lis[i].style.setProperty('--c', '50%'); }
      }
      if (still() || instant) snapAll(); else kick();
    }
    btns.forEach(function (b, i) { b.addEventListener('click', function () { select(i); }); });
    all('.ls-cmp-in', el).forEach(function (inp) {
      inp.addEventListener('input', function () { inp.closest('.ls-h').style.setProperty('--c', inp.value + '%'); });
    });
    go.addEventListener('click', function () { var r = go.getAttribute('href').replace('#ps-r-', ''); if (PS) PS.open(r); });
    function open() {
      if (opened || hold) return;
      opened = true;
      el.classList.add('is-open');
      if (still()) return;
      setTimeout(function () {
        for (var i = 0; i < N2; i++) om[i] += (i % 2 ? -1 : 1) * (14 + (i * 7) % 11);
        kick();
      }, 650);
    }
    function close(keep) { opened = false; hold = !!keep; el.classList.remove('is-open'); }
    if ('IntersectionObserver' in window) {
      var lsIo = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { open(); if (opened) lsIo.disconnect(); } }, { threshold: 0.35 });
      lsIo.observe(stage);
    } else open();
    return { el: el, open: open, close: close, filter: filter, select: function (ref, instant) { for (var i = 0; i < N2; i++) if (lis[i].getAttribute('data-ref') === ref) { if (sel !== i) select(i, instant); return; } }, snap: snapAll };
  })();

  /* ---------------------------------------------------------- 08.4 가격 표: 탭 2 · 머리 정렬 · 행 펼침 */
  PS = (function () {
    var el = $('ch-8-4');
    if (!el) return null;
    var tabs = all('.ps-tab', el);
    var pans = tabs.map(function (t) { return $(t.getAttribute('aria-controls')); });
    function tab(k, focus) {
      if (isPrint) return;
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
    var tables = all('.ps-tb', el);
    function pairs(tb) { return all('tr.ps-r', tb).map(function (r) { return [r, r.nextElementSibling]; }); }
    function expand(row, on) {
      var tb = row.closest('table'), d = row.nextElementSibling, b = row.querySelector('.ps-ex');
      if (on === undefined) on = !row.classList.contains('is-open');
      if (on) pairs(tb).forEach(function (p) { if (p[0] !== row && p[0].classList.contains('is-open')) expand(p[0], false); });
      row.classList.toggle('is-open', on); d.classList.toggle('is-open', on); b.setAttribute('aria-expanded', on ? 'true' : 'false');
    }
    tables.forEach(function (tb) {
      var body = tb.tBodies[0];
      pairs(tb).forEach(function (p) { p[0].addEventListener('click', function () { expand(p[0]); }); });
      all('.ps-sort', tb).forEach(function (sb) {
        sb.addEventListener('click', function () {
          var th0 = sb.parentNode, k = sb.getAttribute('data-k');
          var dir = th0.getAttribute('aria-sort') === 'descending' ? 'ascending' : 'descending';
          all('th[aria-sort]', tb).forEach(function (h) { h.setAttribute('aria-sort', 'none'); });
          th0.setAttribute('aria-sort', dir);
          var ps = pairs(tb).sort(function (a, b) { var x = +a[0].getAttribute('data-' + k), y = +b[0].getAttribute('data-' + k); return (dir === 'descending' ? y - x : x - y) || (+a[0].getAttribute('data-i') - +b[0].getAttribute('data-i')); });
          ps.forEach(function (p) { body.appendChild(p[0]); body.appendChild(p[1]); });
        });
      });
    });
    function open(ref, quiet) {
      var row = $('ps-r-' + ref);
      if (!row) return;
      tab(0); expand(row, true);
      if (quiet) return;
      row.classList.remove('is-hit'); void row.offsetWidth; row.classList.add('is-hit');
    }
    return { el: el, open: open, tab: tab, sort: function (k) { var b = el.querySelector('.ps-sort[data-k="' + k + '"]'); if (b) b.click(); } };
  })();
  window.__texoLS = LS; window.__texoPS = PS;   // 캡처용

  /* ---------------------------------------------------------- 시작 */
  if (mqWide.addEventListener) { mqWide.addEventListener('change', setMode); mqReduce.addEventListener('change', setMode); }
  else if (mqWide.addListener) { mqWide.addListener(setMode); mqReduce.addListener(setMode); }
  setMode();
  window.addEventListener('load', function () { heroP = -1; onScroll(); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { heroP = -1; onScroll(); });
  // 캡처 도구용: ?at=<id> 이면 그 섹션 위로 바로 이동
  var at = (location.search.match(/[?&]at=([\w-]+)/) || [])[1];
  if (at && $(at)) {
    var jump = function () { var el = $(at); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - (at === 'top' ? 0 : 56)); onScroll(); };
    window.addEventListener('load', function () { jump(); setTimeout(jump, 300); });
  }
})();
