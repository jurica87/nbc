/* SWISH20: dependency-free timing engine. No DOM, network or persistent state. */
(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.SwishCore = api;
}(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  var DURATION_MS = 20000;

  // speed is normalized track units/second: min(1.1, .42 + .018*t + .025*hits).
  // Target half-width: max(.045, .115 - .0025*t - .003*hits), t in seconds.
  // snapshot() and tick() both sample the clock; ended snapshots stay frozen.
  // shot.offset is signed cursor-target; ignored shots return shot:null.
  function createGame(options) {
    options = options || {};
    var now = options.now || function () { return performance.now(); };
    var random = options.random || Math.random;
    var status = 'ready';
    var startedAt = 0;
    var elapsedMs = 0;
    var score = 0;
    var streak = 0;
    var bestStreak = 0;
    var hits = 0;
    var attempts = 0;
    var target = 0.5;
    var lastShotMs = -Infinity;
    // Only accepted shots move this anchor. Rendering/tick frequency cannot
    // introduce integration drift; hits change future velocity, never position.
    var anchorMs = 0;
    var anchorDistance = 0;

    function updateTime() {
      if (status !== 'playing') return;
      elapsedMs = Math.min(DURATION_MS, Math.max(elapsedMs, now() - startedAt));
      if (elapsedMs >= DURATION_MS) status = 'ended';
    }
    function speedAt(ms) {
      return Math.min(1.1, 0.42 + 0.018 * ms / 1000 + 0.025 * hits);
    }
    function distanceAt(ms) {
      var seconds = (ms - anchorMs) / 1000;
      var initialSpeed = speedAt(anchorMs);
      var acceleratingSeconds = Math.min(seconds, Math.max(0, (1.1 - initialSpeed) / 0.018));
      return anchorDistance + initialSpeed * acceleratingSeconds +
        0.009 * acceleratingSeconds * acceleratingSeconds +
        1.1 * (seconds - acceleratingSeconds);
    }
    function streakFactor() {
      return Math.max(1, Math.min(3, 1 + Math.floor((streak - 1) / 3)));
    }
    function snapshot() {
      updateTime();
      var phase = distanceAt(elapsedMs) % 1.68;
      var cursor = 0.08 + (phase <= 0.84 ? phase : 1.68 - phase);
      var remainingMs = DURATION_MS - elapsedMs;
      var buzzer = status === 'playing' && remainingMs > 0 && remainingMs <= 5000;
      return {
        status: status, score: score, bestStreak: bestStreak, streak: streak,
        hits: hits, attempts: attempts, remainingMs: remainingMs,
        elapsedMs: elapsedMs, cursor: cursor, target: target,
        halfWidth: Math.max(0.045, 0.115 - 0.0025 * elapsedMs / 1000 - 0.003 * hits),
        speed: speedAt(elapsedMs), multiplier: streakFactor() * (buzzer ? 2 : 1),
        buzzer: buzzer,
        canShoot: status === 'playing' && elapsedMs - lastShotMs >= 420
      };
    }
    function start() {
      status = 'playing';
      startedAt = now();
      elapsedMs = score = streak = bestStreak = hits = attempts = 0;
      anchorMs = anchorDistance = 0;
      lastShotMs = -Infinity;
      target = 0.5;
      return snapshot();
    }
    function finish() {
      updateTime();
      if (status === 'playing') status = 'ended';
      return snapshot();
    }
    function shoot() {
      var before = snapshot();
      if (!before.canShoot) {
        return {
          accepted: false, reason: status === 'playing' ? 'cooldown' : 'not-playing',
          hit: false, perfect: false, points: 0, shot: null, state: before
        };
      }
      var offset = before.cursor - before.target;
      var hit = Math.abs(offset) <= before.halfWidth;
      var perfect = hit && Math.abs(offset) <= before.halfWidth * 0.24;
      anchorDistance = distanceAt(elapsedMs);
      anchorMs = elapsedMs;
      lastShotMs = elapsedMs;
      attempts++;
      if (hit) {
        hits++;
        streak++;
        bestStreak = Math.max(bestStreak, streak);
      } else {
        streak = 0;
      }
      var points = hit ? (perfect ? 3 : 2) * streakFactor() * (before.buzzer ? 2 : 1) : 0;
      score += points;
      target = 0.2 + 0.6 * random();
      return {
        accepted: true, reason: null, hit: hit, perfect: perfect, points: points,
        shot: { fromX: before.cursor, targetX: before.target,
          grade: perfect ? 'perfect' : hit ? 'hit' : 'miss', offset: offset },
        state: snapshot()
      };
    }
    return { start: start, tick: snapshot, shoot: shoot, finish: finish, snapshot: snapshot };
  }

  // Pass storage explicitly so even a throwing window.localStorage getter can
  // be handled by the caller. Missing storage is a supported memory-only mode.
  function createBestStore(storage, key) {
    if (key === undefined) key = 'nbc.swish20.best.v1';
    var best = 0;
    function validScore(value) {
      return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0;
    }
    function persisted() {
      try {
        var raw = storage.getItem(key);
        if (typeof raw !== 'string' || !/^\d+$/.test(raw)) return null;
        var value = Number(raw);
        return validScore(value) ? value : null;
      } catch (error) {
        return null;
      }
    }
    function read() {
      var value = persisted();
      if (value !== null) best = Math.max(best, value);
      return best;
    }
    function save(score) {
      var previous = persisted();
      if (previous !== null) best = Math.max(best, previous);
      if (!validScore(score)) return { best: best, stored: false };
      best = Math.max(best, score);
      if (previous !== null && previous === best) return { best: best, stored: true };
      // Only increase an actual valid score. Do not write zero for absent data.
      if (best > (previous === null ? 0 : previous)) {
        try {
          storage.setItem(key, String(best));
          // Verify storage actually retained the score, not just a successful call.
          return { best: best, stored: persisted() === best };
        } catch (error) {
          return { best: best, stored: false };
        }
      }
      return { best: best, stored: false };
    }
    return { read: read, save: save };
  }
  return { DURATION_MS: DURATION_MS, createGame: createGame, createBestStore: createBestStore };
}));
