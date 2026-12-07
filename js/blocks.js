/* "Building blocks" film: a 31-second looping motion graphic drawn on a canvas.
   Blocks start as loose parts, isorobot arrives, and they assemble into one engine. */
(function () {
  'use strict';
  var root = document.getElementById('blocksFilm');
  if (!root) return;
  var cv = root.querySelector('canvas'), ctx = cv.getContext('2d');
  var caps = Array.prototype.slice.call(root.querySelectorAll('.film-cap'));
  var bar = root.querySelector('.film-bar i'), btn = root.querySelector('.film-btn');
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var DUR = 31, t = reduce ? 30 : 0, last = 0, playing = !reduce, visible = false, raf = 0;
  var W = 0, H = 0, dpr = 1;

  // Scene start times. Each scene describes every cell of a 5 x 5 grid.
  var S = [0, 3.5, 7.4, 12, 16.2, 21, 25, 29];
  var LOOSE = { '0,0': 1, '1,0': 1, '0,1': 1 };
  var NAMED = { '-1,1': 'Strategy', '-1,-1': 'Governance', '1,-1': 'Risk' };
  function ring(i, j) { return Math.max(Math.abs(i), Math.abs(j)); }
  // returns [height, alpha, spread] for a cell in a scene
  function state(s, i, j) {
    var k = i + ',' + j, r = ring(i, j);
    if (s === 0) return [LOOSE[k] ? 1 : 0, LOOSE[k] ? 1 : 0, 1];
    if (s === 1) return [LOOSE[k] ? 1 : 0, LOOSE[k] ? 1 : 0, 2.1];
    if (s === 2) return [0.1, 1, 1];
    if (s === 3) return [NAMED[k] ? 1.25 : 0.1, 1, 1];
    if (s === 4 || s === 5) return [0.45 + (2 - r) * 0.55, 1, 1];
    return [0.6 + (2 - r) * 0.95, 1, 1];
  }
  function ease(x) { x = x < 0 ? 0 : x > 1 ? 1 : x; return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }
  function scene(time) { var s = 0; for (var n = 0; n < S.length; n++) if (time >= S[n]) s = n; return s; }

  function size() {
    var r = cv.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = r.width; H = r.height;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    draw();
  }

  function face(pts, fill, a) {
    ctx.globalAlpha = a; ctx.fillStyle = fill; ctx.beginPath();
    ctx.moveTo(pts[0], pts[1]);
    for (var n = 2; n < pts.length; n += 2) ctx.lineTo(pts[n], pts[n + 1]);
    ctx.closePath(); ctx.fill();
    ctx.strokeStyle = 'rgba(143,224,248,.28)'; ctx.lineWidth = 1; ctx.stroke();
  }

  function draw() {
    if (!W) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    var s = scene(t), prev = s ? s - 1 : 0, local = t - S[s];
    var u = Math.min(W / 11.5, H / 7.2);          // one tile is 2u wide, 1u tall
    var cx = W / 2, cy = H * 0.5;
    var cells = [], i, j;
    for (i = -2; i <= 2; i++) for (j = -2; j <= 2; j++) cells.push([i, j]);
    cells.sort(function (a, b) { return (a[0] + a[1]) - (b[0] + b[1]); });

    var topC = null, labels = [];
    cells.forEach(function (c) {
      var i = c[0], j = c[1], r = ring(i, j);
      var a0 = state(prev, i, j), a1 = state(s, i, j);
      var p = ease((local - r * 0.14 - ((i + j + 4) * 0.03)) / 0.95);
      var h = a0[0] + (a1[0] - a0[0]) * p, al = a0[1] + (a1[1] - a0[1]) * p, sp = a0[2] + (a1[2] - a0[2]) * p;
      if (al < 0.02) return;
      var bob = 0, glow = 0;
      if (s <= 1) bob = Math.sin(t * 1.7 + i * 2 + j * 3) * 0.16 * (s === 1 ? 1.6 : 1);
      if (s === 2) bob = Math.sin(t * 1.7 + i * 2 + j * 3) * 0.16 * (1 - p);
      if (s === 5) glow = Math.max(0, Math.sin(local * 2.6 - r * 1.3)) * 0.9;   // pulses travel outward
      if (s >= 6) glow = 0.25 + 0.2 * Math.sin(t * 2 + r);
      var x = cx + (i - j) * u * sp, y = cy + (i + j) * u * 0.5 * sp + u * 1.1 - bob * u;
      var hh = h * u * 1.05, top = y - hh;
      var lum = 46 + glow * 22;
      face([x - u, y, x, y + u * .5, x, y + u * .5 - hh, x - u, y - hh], 'hsl(196,86%,' + (lum - 17) + '%)', al);
      face([x + u, y, x, y + u * .5, x, y + u * .5 - hh, x + u, y - hh], 'hsl(199,90%,' + (lum - 26) + '%)', al);
      face([x, top - u * .5, x + u, top, x, top + u * .5, x - u, top], 'hsl(194,84%,' + lum + '%)', al);
      if (i === 0 && j === 0) topC = [x, top];
      if (s === 3 && NAMED[i + ',' + j]) labels.push([NAMED[i + ',' + j], x, top - u * .75, p * Math.min(1, (S[4] - t) / .5)]);
    });

    // isorobot: the sphere that arrives in scene 3 and sits on the centre of the engine
    if (s >= 2 && topC) {
      var k = ease(s === 2 ? local / 0.9 : 1), rad = u * 0.52 * k;
      var sx = topC[0], sy = topC[1] - rad - u * 0.12 + Math.sin(t * 2) * u * 0.07 - (1 - k) * u * 2;
      ctx.globalAlpha = k;
      var halo = ctx.createRadialGradient(sx, sy, rad * .4, sx, sy, rad * 3.2);
      halo.addColorStop(0, 'rgba(7,147,195,.55)'); halo.addColorStop(1, 'rgba(7,147,195,0)');
      ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(sx, sy, rad * 3.2, 0, 7); ctx.fill();
      var g = ctx.createRadialGradient(sx - rad * .35, sy - rad * .4, rad * .1, sx, sy, rad);
      g.addColorStop(0, '#c9f1ff'); g.addColorStop(.35, '#19a9d9'); g.addColorStop(1, '#045f85');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(sx, sy, rad, 0, 7); ctx.fill();
    }
    // scene 2: a scanning ring reads the scattered parts
    if (s === 1) {
      var q = (local % 1.8) / 1.8;
      ctx.globalAlpha = (1 - q) * .8; ctx.strokeStyle = '#8fe0f8'; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.ellipse(cx, cy + u, u * 5 * q, u * 2.5 * q, 0, 0, 7); ctx.stroke();
    }
    labels.forEach(function (l) {
      if (l[3] <= 0) return;
      ctx.globalAlpha = l[3]; ctx.font = '700 ' + Math.max(11, u * .34) + 'px "Plus Jakarta Sans", sans-serif';
      ctx.textAlign = 'center'; ctx.fillStyle = '#fff'; ctx.fillText(l[0], l[1], l[2]);
    });
    ctx.globalAlpha = 1;

    caps.forEach(function (c) { c.classList.toggle('on', t >= +c.dataset.from && t <= +c.dataset.to); });
    if (bar) bar.style.width = (t / DUR * 100).toFixed(2) + '%';
  }

  function tick(now) {
    raf = 0;
    if (!playing || !visible) return;
    if (last) t += Math.min((now - last) / 1000, 0.1);
    last = now;
    if (t >= DUR) t = 0;
    draw();
    raf = requestAnimationFrame(tick);
  }
  function run() { last = 0; if (!raf && playing && visible) raf = requestAnimationFrame(tick); }
  function label() {
    btn.setAttribute('aria-label', playing ? 'Pause' : 'Play');
    btn.classList.toggle('paused', !playing);
  }
  btn.addEventListener('click', function () { playing = !playing; label(); run(); });
  label();

  if ('ResizeObserver' in window) new ResizeObserver(size).observe(cv); else window.addEventListener('resize', size);
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (en) { visible = en[0].isIntersecting; run(); }, { threshold: 0.15 }).observe(root);
  } else { visible = true; }
  size(); run();
})();
