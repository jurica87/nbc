/* SWISH 20 presentation. Pure scoring and persistence live in swish20-core.js. */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const app = $('swish-app'), court = $('court'), canvas = $('game-canvas');
  const feedback = $('feedback'), overlay = $('round-overlay');
  if (!app || !court || !canvas) return;
  const Core = globalThis.SwishCore;
  const ctx = canvas.getContext('2d');
  if (!Core || !ctx) {
    feedback.textContent = 'Das Spiel konnte nicht geladen werden. Bitte die Seite neu laden.';
    court.disabled = true;
    return;
  }
  const now = () => performance.now();
  const game = Core.createGame({ now });
  let storage = null;
  try { storage = window.localStorage; } catch (_) { /* Session-only fallback. */ }
  const records = Core.createBestStore(storage);
  let best = records.read(), roundBest = best, state = game.snapshot();
  let width = 300, height = 300, raf = 0, shot = null, particles = [];
  let endedSaved = false, buzzerAnnounced = false, lastFeedback = 0;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const orange = '#f2722c', purple = '#b79bdc';
  const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
  $('best').textContent = String(best);
  if (!storage) $('save-note').textContent = 'Bestwert nur für diese Sitzung.';

  function resize() {
    const r = court.getBoundingClientRect();
    width = Math.max(1, r.width - 2); height = Math.max(1, r.height - 2);
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    draw(now());
  }
  if (typeof ResizeObserver === 'function') new ResizeObserver(resize).observe(court);
  window.addEventListener('resize', resize, { passive: true });

  function rounded(x, y, w, h, r) {
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, Math.max(0, w), Math.max(0, h), r);
    else ctx.rect(x, y, Math.max(0, w), Math.max(0, h));
  }
  function ball(x, y, radius, rotation, perfect) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(rotation);
    ctx.shadowColor = perfect ? '#fff1cb' : orange;
    ctx.shadowBlur = perfect ? 18 : 8;
    ctx.fillStyle = '#f89445'; ctx.beginPath(); ctx.arc(0, 0, radius, 0, Math.PI * 2); ctx.fill();
    ctx.shadowBlur = 0; ctx.strokeStyle = '#7d361b'; ctx.lineWidth = Math.max(1.3, radius * .09);
    ctx.beginPath(); ctx.arc(0, 0, radius - 1, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-radius, 0); ctx.lineTo(radius, 0); ctx.moveTo(0, -radius); ctx.lineTo(0, radius); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(0, 0, radius * .48, radius, 0, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }
  function burst(x, y, perfect, t) {
    if (reduced.matches) return;
    const count = perfect ? 20 : 12;
    for (let i = 0; i < count; i++) {
      const a = i / count * Math.PI * 2;
      const speed = 38 + (i % 5) * 13;
      particles.push({ x, y, vx: Math.cos(a) * speed, vy: Math.sin(a) * speed - 36, at: t, color: i % 3 === 0 ? purple : perfect ? '#ffebbd' : orange });
    }
  }
  function endRound() {
    if (endedSaved) return;
    endedSaved = true;
    const result = records.save(state.score);
    best = result.best;
    $('best').textContent = String(best);
    $('save-note').textContent = best > 0
      ? (result.stored ? 'Bestwert lokal gespeichert.' : 'Speichern blockiert: nur diese Sitzung.')
      : (storage ? 'Bestwert nach deinem ersten Treffer.' : 'Bestwert nur für diese Sitzung.');
    overlay.hidden = false; $('shot-prompt').hidden = true;
    const newRecord = state.score > roundBest;
    $('overlay-kicker').textContent = newRecord ? 'NEUER PERSÖNLICHER BESTWERT' : '20 SEKUNDEN. NÄCHSTE CHANCE.';
    $('overlay-title').textContent = state.score + ' PUNKTE';
    $('overlay-sub').textContent = state.hits + ' Treffer · Beste Serie: ' + state.bestStreak;
    $('play-label').textContent = 'NOCH EINMAL →';
    court.setAttribute('aria-label', 'Runde vorbei. ' + state.score + ' Punkte. Sofort noch einmal spielen.');
    feedback.textContent = newRecord ? 'Dein Rekord! Geht da noch einer?' : state.score ? 'Starker Lauf. Der nächste Rekord wartet.' : 'Der nächste sitzt. Noch eine Runde?';
  }
  function sync() {
    app.dataset.state = state.status;
    app.dataset.buzzer = String(state.buzzer && state.status === 'playing');
    court.dataset.state = state.status;
    court.dataset.cursor = String(state.cursor);
    court.dataset.target = String(state.target);
    court.dataset.halfWidth = String(state.halfWidth);
    court.dataset.ready = String(state.canShoot);
    $('score').textContent = String(state.score);
    $('clock').textContent = state.remainingMs <= 5000 && state.status !== 'ready' ? (state.remainingMs / 1000).toFixed(1) : String(Math.ceil(state.remainingMs / 1000));
    $('time-fill').style.transform = 'scaleX(' + clamp(state.remainingMs / Core.DURATION_MS, 0, 1) + ')';
    $('hit-count').textContent = state.hits + ' / ' + state.attempts;
    $('combo').textContent = '×' + state.multiplier;
    $('heat').textContent = state.buzzer ? 'BUZZER TIME · DOPPELTE PUNKTE' : state.streak >= 3 ? 'HOT HAND · SERIE ' + state.streak : 'ONE TAP BASKETBALL';
    if (state.status === 'playing' && state.buzzer && !buzzerAnnounced) {
      buzzerAnnounced = true; feedback.textContent = 'BUZZER TIME! Jetzt zählt jeder Treffer doppelt.';
    }
    if (state.status === 'ended') endRound();
  }
  function loop() {
    raf = 0;
    state = game.tick(); sync(); draw(now());
    if (state.status === 'playing' || shot && now() - shot.at < 650 || particles.length) schedule();
  }
  function schedule() { if (!raf && !document.hidden) raf = requestAnimationFrame(loop); }

  function play() {
    const t = now();
    if (state.status !== 'playing') {
      roundBest = best; endedSaved = false; buzzerAnnounced = false;
      shot = null; particles = []; lastFeedback = 0;
      state = game.start(); overlay.hidden = true; $('shot-prompt').hidden = false;
      court.setAttribute('aria-label', 'Werfen. Tippen oder Leertaste drücken, wenn der Ball in der Zone ist.');
      feedback.textContent = 'Triff die Zone. Drei Treffer laden deine Serie auf.';
      app.dataset.feedback = '';
      sync(); draw(t); schedule();
      court.focus({ preventScroll: true });
      return;
    }
    const result = game.shoot();
    state = result.state;
    if (!result.accepted) { sync(); schedule(); return; }
    shot = { ...result.shot, at: t, points: result.points, burst: false };
    lastFeedback = t;
    app.dataset.feedback = '';
    // Restart the short score pulse without timers that could affect the next round.
    void $('score').offsetWidth;
    app.dataset.feedback = result.perfect ? 'perfect' : result.hit ? 'hit' : 'miss';
    feedback.textContent = result.perfect ? 'SWISH! Perfekt. +' + result.points : result.hit ? 'SAUBER! +' + result.points : 'Daneben. Die nächste Chance kommt.';
    sync(); draw(t); schedule();
  }
  court.addEventListener('click', play);
  court.addEventListener('keydown', event => { if (event.repeat && (event.code === 'Space' || event.code === 'Enter')) event.preventDefault(); });
  function finishHidden() {
    if (state.status === 'playing') { state = game.finish(); sync(); }
    if (raf) cancelAnimationFrame(raf);
    raf = 0; particles = []; shot = null;
  }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) finishHidden(); else { state = game.tick(); sync(); draw(now()); }
  });
  window.addEventListener('pagehide', finishHidden);

  function draw(t) {
    const w = width, h = height, pad = Math.max(23, Math.min(44, w * .08));
    const x = n => pad + n * (w - pad * 2);
    const trackY = h - Math.max(31, Math.min(48, h * .12));
    const rimY = Math.max(42, Math.min(h * .29, trackY - 55));
    const flight = shot ? clamp((t - shot.at) / 350, 0, 1) : 1;
    const target = shot && flight < 1 ? shot.targetX : state.target;
    const hx = x(target);
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = '#181c27'; ctx.fillRect(0, 0, w, h);
    // Quiet court geometry. No image, icon library or external rendering engine.
    ctx.strokeStyle = '#ffffff08'; ctx.lineWidth = 1;
    for (let i = 0; i <= 8; i++) { ctx.beginPath(); ctx.moveTo(w * .5 + (i - 4) * w * .045, 0); ctx.lineTo((i - 1) * w / 6, h); ctx.stroke(); }
    for (let i = 1; i < 6; i++) { const y = h * Math.pow(i / 6, 1.65); ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }
    ctx.strokeStyle = '#ffffff0d'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.ellipse(w / 2, h * .75, w * .38, h * .29, 0, 0, Math.PI * 2); ctx.stroke();
    ctx.save(); ctx.fillStyle = '#ffffff05'; ctx.textAlign = 'center'; ctx.font = '700 ' + Math.min(w * .21, h * .4) + 'px SwishOswald, sans-serif'; ctx.fillText('NBC', w / 2, h * .7); ctx.restore();

    const zoneLeft = x(state.target - state.halfWidth), zoneWidth = state.halfWidth * 2 * (w - pad * 2);
    const aligned = state.status === 'playing' && Math.abs(state.cursor - state.target) <= state.halfWidth;
    ctx.fillStyle = aligned ? '#f2722c22' : '#f2722c0e';
    rounded(zoneLeft, rimY + 40, zoneWidth, Math.max(0, trackY - rimY - 28), 5); ctx.fill();
    ctx.strokeStyle = '#ffffff26'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pad, trackY); ctx.lineTo(w - pad, trackY); ctx.stroke();
    ctx.fillStyle = aligned ? '#f2722c' : '#f2722c88'; rounded(zoneLeft, trackY - 11, zoneWidth, 22, 6); ctx.fill();
    ctx.fillStyle = '#ffe4c5'; rounded(x(state.target - state.halfWidth * .24), trackY - 11, zoneWidth * .24, 22, 3); ctx.fill();
    // Backboard, rim and a net that gives a little on a made shot.
    ctx.fillStyle = '#242b3a'; ctx.strokeStyle = '#858da0'; ctx.lineWidth = 2;
    rounded(hx - 37, rimY - 43, 74, 47, 5); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = '#d6dbe2'; ctx.strokeRect(hx - 15, rimY - 24, 30, 21);
    const pulse = shot && shot.grade !== 'miss' && flight >= .85 && !reduced.matches ? Math.sin(clamp((t - shot.at - 295) / 300, 0, 1) * Math.PI) * 8 : 0;
    ctx.strokeStyle = '#d9dce6aa'; ctx.lineWidth = 1.3;
    for (let i = 0; i <= 4; i++) {
      const a = hx - 24 + i * 12, b = hx - 14 + i * 7;
      ctx.beginPath(); ctx.moveTo(a, rimY + 3); ctx.lineTo(b, rimY + 35 + pulse); ctx.stroke();
    }
    for (let i = 1; i <= 3; i++) { const p = i / 3; ctx.beginPath(); ctx.moveTo(hx - 24 + p * 10, rimY + 3 + p * (32 + pulse)); ctx.lineTo(hx + 24 - p * 10, rimY + 3 + p * (32 + pulse)); ctx.stroke(); }
    ctx.strokeStyle = orange; ctx.lineWidth = 5; ctx.beginPath(); ctx.ellipse(hx, rimY, 25, 5, 0, 0, Math.PI * 2); ctx.stroke();

    if (!shot || flight >= 1 && state.canShoot || state.status === 'ready') {
      const bx = x(state.cursor);
      if (aligned) { ctx.strokeStyle = '#ffdbb0'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(bx, trackY, 22, 0, Math.PI * 2); ctx.stroke(); }
      ball(bx, trackY, 15, state.elapsedMs * .003, aligned);
    }
    if (shot && flight < 1) {
      const endX = shot.grade === 'miss' ? x(shot.targetX) + Math.sign(shot.offset || 1) * Math.max(35, Math.min(100, Math.abs(shot.offset) * w)) : x(shot.targetX);
      const eased = 1 - Math.pow(1 - flight, 1.4);
      const bx = x(shot.fromX) + (endX - x(shot.fromX)) * eased;
      const by = trackY + (rimY + 19 - trackY) * eased - Math.sin(eased * Math.PI) * Math.min(75, h * .24);
      ball(bx, by, 15 - flight * 3, flight * 8, shot.grade === 'perfect');
    }
    if (shot && flight >= 1 && !shot.burst) {
      shot.burst = true;
      if (shot.grade !== 'miss') burst(x(shot.targetX), rimY + 8, shot.grade === 'perfect', t);
    }
    particles = particles.filter(p => t - p.at < 620);
    for (const p of particles) {
      const age = (t - p.at) / 1000;
      ctx.globalAlpha = Math.max(0, 1 - age / .62); ctx.fillStyle = p.color;
      ctx.fillRect(p.x + p.vx * age, p.y + p.vy * age + 110 * age * age, 3, 3);
    }
    ctx.globalAlpha = 1;
    if (state.status === 'playing') {
      $('shot-prompt').textContent = !state.canShoot ? '…' : aligned ? 'JETZT!' : 'WURF!';
      $('shot-prompt').style.opacity = state.canShoot ? '1' : '.45';
    }
    if (lastFeedback && t - lastFeedback > 500) app.dataset.feedback = '';
  }
  resize(); sync();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => draw(now()));
}());
