(function () {
  'use strict';
  var html = document.documentElement;
  var ROOT = html.getAttribute('data-root') || '';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var clamp = function (v) { return v < 0 ? 0 : v > 1 ? 1 : v; };
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Header + menus ---------- */
  var header = $('.site-header'), toggle = $('.nav-toggle');
  toggle.addEventListener('click', function () {
    var open = header.classList.toggle('open');
    toggle.setAttribute('aria-expanded', open);
    toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  });
  var closeMenus = function (except) {
    $$('.has-menu.open').forEach(function (m) {
      if (m !== except) { m.classList.remove('open'); $('.menu-btn', m).setAttribute('aria-expanded', false); }
    });
  };
  $$('.menu-btn').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var wrap = btn.parentNode;
      closeMenus(wrap);
      btn.setAttribute('aria-expanded', wrap.classList.toggle('open'));
    });
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.has-menu')) closeMenus(); });
  $$('.nav a').forEach(function (a) {
    a.addEventListener('click', function () { header.classList.remove('open'); toggle.setAttribute('aria-expanded', false); });
  });

  /* ---------- Clients marquee (home + about) ---------- */
  var NAMES = {
    33: 'Ministry of Finance, State of Qatar', 34: 'Dubai Culture', 35: 'Department of Energy, Abu Dhabi',
    36: 'Ministry of Communications and Information Technology, State of Qatar', 37: 'State Properties General Authority',
    38: 'Saudi Energy', 39: 'Neo Space Group', 40: 'Dubai Knowledge', 41: 'EQUATE'
  };
  var CLIENTS = [2, 36, 38, 34, 25, 17, 19, 35, 39, 23, 28, 40, 1, 3, 4, 5, 6, 7, 8, 9,
    10, 11, 12, 13, 14, 15, 16, 18, 20, 21, 22, 41, 26, 27, 29, 30, 31, 32, 33, 37];
  var tile = function (n) {
    return '<div class="logo-tile"><img src="' + ROOT + 'assets/images/clients/c' + n + '.png" alt="' +
      (NAMES[n] || 'isorobot client') + '" loading="lazy"></div>';
  };
  if ($('#marquee1')) {
    var half = Math.ceil(CLIENTS.length / 2);
    var row = function (list) { var h = list.map(tile).join(''); return h + h; }; // doubled for a seamless loop
    $('#marquee1').innerHTML = row(CLIENTS.slice(0, half));
    $('#marquee2').innerHTML = row(CLIENTS.slice(half));
  }
  var cGrid = $('#clientsGrid'), cToggle = $('#clientsToggle'), cModal = $('#clientsModal');
  function closeClients() {
    if (!cModal || cModal.hidden) return;
    cModal.hidden = true;
    document.body.style.overflow = '';
    cToggle.focus();
  }
  if (cGrid && cToggle && cModal) {
    cToggle.addEventListener('click', function () {
      if (!cGrid.innerHTML) cGrid.innerHTML = CLIENTS.map(function (n, i) { return tile(n).replace('class="logo-tile"', 'class="logo-tile" style="--i:' + i + '"'); }).join('');
      cModal.hidden = false;
      $('.clients-box', cModal).scrollTop = 0;
      document.body.style.overflow = 'hidden';
      $('.modal-close', cModal).focus();
    });
    cModal.addEventListener('click', function (e) { if (e.target.closest('[data-clients-close]')) closeClients(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeClients(); });
  }

  /* ---------- Video modal ---------- */
  var modal = $('#videoModal'), player = $('#modalFrame'), mTitle = $('#modalTitle'), lastFocus = null;
  function openVideo(btn) {
    lastFocus = btn;
    mTitle.textContent = btn.dataset.title || '';
    if (btn.dataset.video === 'yt') {
      player.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + encodeURIComponent(btn.dataset.src) +
        '?autoplay=1&rel=0" title="Video player" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>';
    } else {
      player.innerHTML = '<video controls autoplay playsinline><source type="video/mp4"></video>';
      $('source', player).src = btn.dataset.src;
      $('video', player).load();
    }
    modal.hidden = false;
    document.body.style.overflow = 'hidden';
    $('.modal-close', modal).focus();
  }
  function closeVideo() {
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    player.innerHTML = ''; // removing the player stops playback
    document.body.style.overflow = '';
    if (lastFocus) lastFocus.focus();
  }
  document.addEventListener('click', function (e) {
    var opener = e.target.closest('[data-video]');
    if (opener && modal) { e.preventDefault(); openVideo(opener); return; }
    if (e.target.closest('[data-close]')) closeVideo();
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { closeVideo(); closeMenus(); } });

  /* ---------- Team profile popup (About page) ---------- */
  var bio = $('#bioModal'), bioFrom = null;
  function closeBio() {
    if (!bio || bio.hidden) return;
    bio.hidden = true;
    document.body.style.overflow = '';
    if (bioFrom) bioFrom.focus();
  }
  if (bio) {
    document.addEventListener('click', function (e) {
      if (e.target.closest('[data-bio-close]')) { closeBio(); return; }
      var hit = e.target.closest('[data-bio], .member.has-bio .m-face');
      var card = hit && hit.closest('.member');
      if (!card) return;
      bioFrom = $('[data-bio]', card);
      $('.bio-face', bio).innerHTML = $('.m-face', card).innerHTML;
      $('#bioName').textContent = $('h3', card).textContent;
      $('.bio-role', bio).textContent = card.getAttribute('data-role');
      $('.bio-links', bio).innerHTML = $$('.m-links a', card).map(function (a) { return a.outerHTML; }).join('');
      $('.bio-text', bio).innerHTML = $('template', card).innerHTML;
      bio.hidden = false;
      $('.bio-box', bio).scrollTop = 0;
      document.body.style.overflow = 'hidden';
      $('.modal-close', bio).focus();
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeBio(); });
  }

  /* ---------- Risk heat maps (5 x 5, likelihood x impact) ---------- */
  var SCALE = ['#dff3fa', '#a9def1', '#55bbdf', '#0793C3', '#011E41'];
  $$('.heatmap').forEach(function (map) {
    var hot = (map.getAttribute('data-hot') || '').split(';'), out = '', n = 0;
    for (var r = 4; r >= 0; r--) {
      for (var c = 0; c < 5; c++) {
        var score = (r + 1) * (c + 1), band = score <= 4 ? 0 : score <= 9 ? 1 : score <= 14 ? 2 : score <= 19 ? 3 : 4;
        out += '<i style="--n:' + (n++) + ';background:' + SCALE[band] + '"' + (hot.indexOf(c + ',' + r) !== -1 ? ' class="hot"' : '') + '></i>';
      }
    }
    map.innerHTML = out;
  });

  /* ---------- Typed text (AI answers) ---------- */
  function typeOut(el) {
    var full = el.getAttribute('data-text'), speed = +el.getAttribute('data-speed') || 18, i = 0;
    el.classList.add('typing');
    (function step() {
      i = Math.min(full.length, i + 2);
      el.textContent = full.slice(0, i);
      if (i < full.length) setTimeout(step, speed); else el.classList.remove('typing');
    })();
  }
  $$('[data-type]').forEach(function (el) {
    el.setAttribute('data-text', el.textContent);
    if (!reduce) { el.style.minHeight = el.offsetHeight + 'px'; el.textContent = ''; }
  });

  /* ---------- Dynamic ERM walkthrough ---------- */
  $$('.derm').forEach(function (derm) {
    var steps = $$('.step', derm), panels = $$('.panel', derm), tabs = $$('.panel-tabs span', derm), cur = 0, timer = null, CYCLE = 6500, seen = false;
    var TAB = [[0], [3, 4], [5], [6, 7]];           // which product tabs each step lights up
    derm.style.setProperty('--cycle', CYCLE + 'ms');
    function go(n, auto) {
      cur = (n + steps.length) % steps.length;
      steps.forEach(function (s, k) { s.classList.toggle('is-active', k === cur); });
      panels.forEach(function (p, k) { p.classList.toggle('is-active', k === cur); });
      tabs.forEach(function (t, k) { t.classList.toggle('on', TAB[cur].indexOf(k) !== -1); });
      clearTimeout(timer);
      derm.classList.remove('playing');
      if (reduce || !seen) return;
      void derm.offsetWidth;
      derm.classList.add('playing');
      timer = setTimeout(function () { go(cur + 1, true); }, CYCLE);
    }
    steps.forEach(function (s, k) { s.addEventListener('click', function () { go(k); }); });
    go(0);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (en) {
        seen = en[0].isIntersecting;
        if (seen) go(cur); else { clearTimeout(timer); derm.classList.remove('playing'); }
      }, { threshold: .25 }).observe(derm);
    }
  });

  /* ---------- Solutions explorer: pick a solution, or let it cycle until you do ---------- */
  var sx = document.getElementById('sx');
  if (sx) {
    var sxTabs = $$('.sx-tab', sx), sxPanes = $$('.sx-pane', sx), sxI = 0, sxTimer = 0;
    var sxShow = function (i) {
      sxI = i;
      sxTabs.forEach(function (t, k) { t.classList.toggle('active', k === i); t.setAttribute('aria-selected', k === i); });
      sxPanes.forEach(function (p, k) { p.hidden = k !== i; });
    };
    var sxStop = function () { clearInterval(sxTimer); sxTimer = 0; sx.classList.remove('auto'); };
    sxTabs.forEach(function (t, k) {
      t.addEventListener('click', function () { sxStop(); sxShow(k); if (t.scrollIntoView && window.innerWidth <= 1020) t.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' }); });
    });
    sx.addEventListener('mouseenter', sxStop);
    sx.addEventListener('focusin', sxStop);
    if (!reduce && window.innerWidth > 1020) {
      sx.classList.add('auto');
      sxTimer = setInterval(function () { sxShow((sxI + 1) % sxTabs.length); }, 5000);
    }
  }

  /* ---------- FAQ tabs ---------- */
  $$('.tabs').forEach(function (bar) {
    var tabs = $$('.tab', bar);
    tabs.forEach(function (tab) {
      tab.addEventListener('click', function () {
        tabs.forEach(function (t) {
          var on = t === tab;
          t.classList.toggle('active', on);
          t.setAttribute('aria-selected', on);
          var pane = document.getElementById(t.dataset.tab);
          if (pane) pane.hidden = !on;
        });
      });
    });
  });

  /* ---------- Blog search ---------- */
  var search = $('#postSearch');
  if (search) {
    var posts = $$('#postGrid .post'), empty = $('#postEmpty'), pGrid = $('#postGrid');
    search.addEventListener('input', function () {
      var q = search.value.trim().toLowerCase(), shown = 0;
      pGrid.classList.toggle('filtered', !!q);
      posts.forEach(function (p) {
        var hit = !q || p.dataset.search.indexOf(q) !== -1;
        p.hidden = !hit;
        if (hit) { shown++; p.classList.add('in'); }
      });
      empty.hidden = shown > 0;
    });
  }

  /* ---------- Contact form (front end only — not yet connected to a backend) ---------- */
  var form = $('#contactForm');
  if (form) {
    var wanted = (new URLSearchParams(location.search).get('solution') || '').replace(/[^a-z\-]/g, '');
    var pick = wanted && form.querySelector('input[name="solution"][value="' + wanted + '"]');
    if (pick) pick.checked = true;
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var note = $('#formNote'), bad = null;
      $$('[required]', form).forEach(function (el) {
        var invalid = !el.checkValidity();
        el.classList.toggle('bad', invalid);
        if (invalid && !bad) bad = el;
      });
      note.hidden = false;
      if (bad) { note.textContent = 'Please fill in the required fields marked with *.'; bad.focus(); return; }
      note.textContent = 'This form is not connected to your enquiry system yet, so nothing was sent.';
    });
  }

  /* ---------- Reveal on scroll, counters, typed text ---------- */
  function count(el) {
    var target = +el.dataset.count;
    if (reduce || !target) { el.textContent = el.dataset.count; return; }
    var start = null;
    requestAnimationFrame(function step(t) {
      if (!start) start = t;
      var p = Math.min((t - start) / 1600, 1);
      el.textContent = Math.round(target * (1 - Math.pow(1 - p, 4))).toLocaleString('en');
      if (p < 1) requestAnimationFrame(step);
    });
  }
  $$('.reveal').forEach(function (el) {
    var sibs = Array.prototype.filter.call(el.parentNode.children, function (c) { return c.classList.contains('reveal'); });
    var i = sibs.indexOf(el);
    if (i > 0) el.style.setProperty('--d', Math.min(i, 8) * 70 + 'ms');
  });
  var watch = $$('.reveal, [data-count], [data-type]');
  var show = function (el) {
    if (el.classList.contains('reveal')) el.classList.add('in');
    if (el.hasAttribute('data-count')) count(el);
    if (el.hasAttribute('data-type') && !reduce) setTimeout(function () { typeOut(el); }, +el.getAttribute('data-delay') || 300);
  };
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { show(en.target); io.unobserve(en.target); } });
    }, { threshold: 0.15 });
    watch.forEach(function (el) { io.observe(el); });
  } else {
    watch.forEach(show);
  }

  /* ---------- Scroll: header state + milestone lines ---------- */
  var roads = $$('.road'), ticking = false;
  function onFrame() {
    ticking = false;
    var y = window.scrollY;
    header.classList.toggle('scrolled', y > 20);
    roads.forEach(function (road) {            // milestones: the line fills as the section passes the middle of the screen
      var b = road.getBoundingClientRect();
      road.style.setProperty('--p', reduce ? 1 : clamp((window.innerHeight * .62 - b.top) / b.height).toFixed(3));
    });
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onFrame); } }, { passive: true });
  onFrame();

  var year = $('#year');
  if (year) year.textContent = new Date().getFullYear();
})();
