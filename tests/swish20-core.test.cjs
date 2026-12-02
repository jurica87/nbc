'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const corePath = path.join(__dirname, '../js/swish20-core.js');
function memoryStorage(initial = null) {
  const data = new Map(initial === null ? [] : [['nbc.swish20.best.v1', initial]]);
  const writes = [];
  return { data, writes, getItem: key => data.has(key) ? data.get(key) : null,
    setItem(key, value) { writes.push([key, value]); data.set(key, value); } };
}
function nextCenter(fixture, from, until = 20000) {
  for (let t = from; t < until; t += 1) {
    const s = fixture.at(t);
    if (s.canShoot && Math.abs(s.cursor - s.target) < s.halfWidth * 0.1) {
      return { t, before: s, shot: fixture.game.shoot() };
    }
  }
  return null;
}
// A missing implementation is an explicit assertion failure in the first RED run.
function core() {
  assert.ok(fs.existsSync(corePath), 'SWISH20 core implementation exists');
  return require(corePath);
}
function clockGame(random = () => 0.5) {
  let time = 1000;
  const game = core().createGame({ now: () => time, random });
  return { game, at: ms => { time = 1000 + ms; return game.tick(); } };
}

test('exports CommonJS and browser global, ready state and clean start defaults', () => {
  const api = core();
  assert.equal(api.DURATION_MS, 20000);
  assert.deepEqual(Object.keys(api).sort(), ['DURATION_MS', 'createBestStore', 'createGame']);
  const context = vm.createContext({ performance: { now: () => 12 } });
  vm.runInContext(fs.readFileSync(corePath, 'utf8'), context);
  assert.equal(context.SwishCore.DURATION_MS, 20000);
  assert.equal(context.SwishCore.createGame().start().status, 'playing');
  const { game } = clockGame();
  assert.deepEqual(game.snapshot(), {
    status: 'ready', score: 0, bestStreak: 0, streak: 0, hits: 0, attempts: 0,
    remainingMs: 20000, elapsedMs: 0, cursor: 0.08, target: 0.5,
    halfWidth: 0.115, speed: 0.42, multiplier: 1, buzzer: false, canShoot: false
  });
  const state = game.start();
  assert.equal(state.status, 'playing');
  assert.equal(state.canShoot, true);
  state.score = 999;
  assert.equal(game.snapshot().score, 0, 'snapshots do not expose mutable state');
});

test('cursor ping-pongs in real elapsed time independently of tick frequency', () => {
  const sparse = clockGame();
  const dense = clockGame();
  sparse.game.start();
  dense.game.start();
  assert.ok(sparse.at(100).cursor > 0.08);
  let turnedLeft = false;
  let previous = 0.08;
  for (let t = 0; t <= 19999; t += 13) {
    const state = dense.at(t);
    assert.ok(state.cursor >= 0.08 && state.cursor <= 0.92);
    if (state.cursor < previous) turnedLeft = true;
    previous = state.cursor;
  }
  assert.ok(turnedLeft);
  assert.deepEqual(sparse.at(19999), dense.at(19999));
  assert.ok(sparse.game.snapshot().speed > 0.42);
  assert.ok(sparse.game.snapshot().halfWidth < 0.115);
});

test('accepted hits change velocity without jumps or frame-frequency dependence', () => {
  const sparse = clockGame();
  const dense = clockGame();
  sparse.game.start();
  dense.game.start();
  let previousTime = 0;
  let hits = 0;
  for (let t = 0; t < 19999; t += 37) {
    const before = sparse.at(t);
    for (let denseTime = previousTime; denseTime < t; denseTime += 3) dense.at(denseTime);
    assert.deepEqual(dense.at(t), before);
    if (before.canShoot && Math.abs(before.cursor - before.target) < before.halfWidth * 0.1) {
      const a = sparse.game.shoot();
      const b = dense.game.shoot();
      assert.deepEqual(a, b);
      assert.equal(a.state.cursor, before.cursor, 'difficulty never teleports cursor');
      hits++;
    }
    previousTime = t;
  }
  assert.ok(hits >= 7);
  assert.deepEqual(sparse.at(20000), dense.at(20000));
});

test('absolute deadline, long gap, early finish and restart have stable snapshots', () => {
  const { game, at } = clockGame();
  assert.equal(game.finish().status, 'ready');
  game.start();
  assert.equal(at(19999).remainingMs, 1);
  assert.equal(at(20000).status, 'ended');
  assert.equal(game.snapshot().elapsedMs, 20000);
  assert.equal(game.snapshot().canShoot, false);
  assert.deepEqual(at(90000), game.snapshot());
  const initial = game.start();
  assert.equal(initial.remainingMs, 20000);
  assert.equal(initial.cursor, 0.08);
  assert.equal(at(90500).elapsedMs, 500);
  const stopped = game.finish();
  assert.equal(stopped.status, 'ended');
  assert.equal(stopped.remainingMs, 19500);
  assert.deepEqual(at(999999), stopped);
  assert.deepEqual(game.finish(), stopped);
  game.start();
  const late = at(1999999);
  assert.equal(late.elapsedMs, 20000);
  assert.equal(late.remainingMs, 0);
});

test('shots use old target, cooldown ignores spam, exact deadline rejects shots', () => {
  let draws = 0;
  const f = clockGame(() => { draws++; return 1; });
  assert.deepEqual(f.game.shoot(), {
    accepted: false, reason: 'not-playing', hit: false, perfect: false,
    points: 0, shot: null, state: f.game.snapshot()
  });
  f.game.start();
  const miss = f.game.shoot();
  assert.equal(miss.accepted, true);
  assert.equal(miss.reason, null);
  assert.equal(miss.hit, false);
  assert.equal(miss.points, 0);
  assert.deepEqual(miss.shot, { fromX: 0.08, targetX: 0.5, grade: 'miss', offset: -0.42 });
  assert.equal(miss.state.target, 0.8);
  assert.equal(miss.state.attempts, 1);
  assert.equal(miss.state.canShoot, false);
  for (let t = 0; t < 420; t += 1) {
    f.at(t);
    const ignored = f.game.shoot();
    assert.equal(ignored.accepted, false);
    assert.equal(ignored.reason, 'cooldown');
    assert.equal(ignored.state.attempts, 1);
    assert.equal(ignored.state.target, 0.8);
    assert.equal(ignored.shot, null);
  }
  assert.equal(draws, 1);
  assert.equal(f.at(420).canShoot, true);
  assert.equal(f.game.shoot().accepted, true);
  assert.equal(draws, 2);
  f.at(20000);
  assert.equal(f.game.shoot().reason, 'not-playing');
  assert.equal(draws, 2);
  f.at(90000);
  assert.equal(f.game.shoot().state.attempts, 2);
});

test('shoot samples the clock itself and rejects an unobserved deadline or long gap', () => {
  for (const gap of [20000, 95000]) {
    let now = 123;
    const game = core().createGame({ now: () => now, random: () => 0.5 });
    game.start();
    now += gap; // No rendering tick has observed the deadline.
    const shot = game.shoot();
    assert.equal(shot.accepted, false);
    assert.equal(shot.reason, 'not-playing');
    assert.equal(shot.state.attempts, 0);
    assert.equal(shot.state.score, 0);
    assert.equal(shot.state.elapsedMs, 20000);
    assert.equal(shot.state.remainingMs, 0);
    assert.equal(shot.state.status, 'ended');
  }
});

test('inclusive perfect/hit boundaries and immediately outside use pre-shot geometry', () => {
  for (const [ratio, grade] of [[0, 'perfect'], [0.24, 'perfect'], [0.240001, 'hit'], [1, 'hit'], [1.000001, 'miss']]) {
    const probe = clockGame();
    probe.game.start();
    let picked;
    for (let t = 600; t < 1300; t++) {
      const s = probe.at(t);
      const wanted = s.cursor - s.halfWidth * ratio;
      const rng = (wanted - 0.2) / 0.6;
      const target = 0.2 + 0.6 * rng;
      if (rng < 0 || rng > 1) continue;
      if ((ratio === 0.24 || ratio === 1) && Math.abs(s.cursor - target) !== s.halfWidth * ratio) continue;
      picked = { t, rng, target };
      break;
    }
    assert.ok(picked, 'fixture reaches representable exact boundary ' + ratio);
    const f = clockGame(() => picked.rng);
    f.game.start();
    f.game.shoot(); // Miss at .08; choose next target through the public RNG.
    const before = f.at(picked.t);
    const shot = f.game.shoot();
    assert.equal(shot.shot.grade, grade, 'boundary ratio ' + ratio);
    assert.equal(shot.shot.offset, before.cursor - before.target);
    assert.equal(shot.shot.fromX, before.cursor);
    assert.equal(shot.shot.targetX, picked.target);
    assert.equal(shot.hit, grade !== 'miss');
    assert.equal(shot.perfect, grade === 'perfect');
    assert.equal(shot.points, grade === 'perfect' ? 3 : grade === 'hit' ? 2 : 0);
  }
});

test('streak scoring, buzzer bonus, difficulty caps, miss reset and clean replay', () => {
  const f = clockGame();
  f.game.start();
  let from = 0;
  let count = 0;
  let score = 0;
  let sawBuzzer = false;
  let reachedSpeedCap = false;
  let reachedWidthFloor = false;
  let latest;
  while ((latest = nextCenter(f, from))) {
    count++;
    const factor = Math.min(3, 1 + Math.floor((count - 1) / 3));
    const expected = 3 * factor * (latest.before.remainingMs <= 5000 ? 2 : 1);
    const s = latest.shot.state;
    assert.equal(latest.shot.points, expected);
    assert.equal(s.multiplier, factor * (s.buzzer ? 2 : 1));
    assert.equal(s.streak, count);
    assert.equal(s.bestStreak, count);
    assert.equal(s.hits, count);
    score += expected;
    assert.equal(s.score, score);
    assert.ok(s.speed >= latest.before.speed && s.speed <= 1.1);
    assert.ok(s.halfWidth <= latest.before.halfWidth && s.halfWidth >= 0.045);
    sawBuzzer ||= s.buzzer;
    reachedSpeedCap ||= s.speed === 1.1;
    reachedWidthFloor ||= s.halfWidth === 0.045;
    from = latest.t + 420;
  }
  assert.ok(count >= 7, 'reach maximum streak factor');
  assert.ok(sawBuzzer);
  assert.ok(reachedSpeedCap);
  assert.ok(reachedWidthFloor);
  assert.equal(f.at(20000).score, score);
  assert.equal(f.game.shoot().accepted, false);
  f.game.start();
  const hit = nextCenter(f, 20000, 40000);
  const best = hit.shot.state.bestStreak;
  let miss;
  for (let t = hit.t + 420; t < 40000; t++) {
    const s = f.at(t);
    if (Math.abs(s.cursor - s.target) > s.halfWidth) { miss = f.game.shoot(); break; }
  }
  assert.equal(miss.state.streak, 0);
  assert.equal(miss.state.bestStreak, best);
  assert.equal(miss.state.hits, 1);
  assert.equal(miss.points, 0);
  f.game.finish();
  assert.equal(f.game.shoot().accepted, false);
  const clean = f.game.start();
  for (const key of ['score', 'hits', 'attempts', 'streak', 'bestStreak', 'elapsedMs']) assert.equal(clean[key], 0);
  assert.equal(clean.target, 0.5);
  assert.equal(clean.speed, 0.42);
  assert.equal(clean.halfWidth, 0.115);
  assert.equal(clean.canShoot, true);
});

test('buzzer begins at exactly 15000ms and target random range includes both ends', () => {
  for (const [rng, target] of [[0, 0.2], [1, 0.8]]) {
    const f = clockGame(() => rng);
    f.game.start();
    assert.equal(f.game.shoot().state.target, target);
    assert.equal(f.at(14999).buzzer, false);
    assert.equal(f.at(15000).buzzer, true);
    assert.equal(f.game.snapshot().multiplier, 2);
    assert.equal(f.at(20000).buzzer, false);
  }
});

test('best store reads validated integers, persists string increases, never overwrites lower', () => {
  const storage = memoryStorage('20');
  const store = core().createBestStore(storage);
  assert.equal(store.read(), 20);
  assert.deepEqual(store.save(15), { best: 20, stored: true });
  assert.deepEqual(storage.writes, []);
  assert.deepEqual(store.save(22), { best: 22, stored: true });
  assert.deepEqual(storage.writes, [['nbc.swish20.best.v1', '22']]);
  assert.deepEqual(store.save(22), { best: 22, stored: true });
  assert.equal(storage.writes.length, 1);
  storage.data.set('nbc.swish20.best.v1', '40');
  assert.deepEqual(store.save(30), { best: 40, stored: true });
  assert.equal(storage.writes.length, 1, 'observe newer external best before writing');
  const custom = core().createBestStore(storage, 'custom.best');
  assert.equal(custom.read(), 0);
  assert.deepEqual(custom.save(3), { best: 3, stored: true });
  assert.equal(storage.data.get('custom.best'), '3');
});

test('best store rejects corrupt persisted values and invalid score inputs safely', () => {
  for (const raw of [null, '', ' ', 'NaN', 'Infinity', '-1', '1.5', '12oops', '{}', '1e3', '9007199254740992']) {
    assert.equal(core().createBestStore(memoryStorage(raw)).read(), 0, String(raw));
  }
  assert.equal(core().createBestStore(memoryStorage('0')).read(), 0);
  assert.equal(core().createBestStore(memoryStorage(String(Number.MAX_SAFE_INTEGER))).read(), Number.MAX_SAFE_INTEGER);
  const storage = memoryStorage('9');
  const store = core().createBestStore(storage);
  for (const score of [NaN, Infinity, -Infinity, -1, 0.1, '12', null, undefined, {}, Number.MAX_SAFE_INTEGER + 1]) {
    assert.deepEqual(store.save(score), { best: 9, stored: false });
  }
  assert.deepEqual(storage.writes, []);
  assert.deepEqual(store.save(0), { best: 9, stored: true });
});

test('blocked, missing, throwing and silently failing storage preserves in-memory best honestly', () => {
  for (const storage of [undefined, null, {}, {
    getItem() { throw new Error('blocked'); }, setItem() { throw new Error('blocked'); }
  }, {
    get getItem() { throw new Error('unavailable'); }
  }, { getItem() { return null; }, setItem() {} }]) {
    const store = core().createBestStore(storage);
    assert.equal(store.read(), 0);
    assert.deepEqual(store.save(27), { best: 27, stored: false });
    assert.equal(store.read(), 27);
    assert.deepEqual(store.save(1), { best: 27, stored: false });
    assert.deepEqual(store.save(NaN), { best: 27, stored: false });
  }
  const storage = memoryStorage('10');
  const setItem = storage.setItem.bind(storage);
  storage.setItem = () => { throw new Error('quota'); };
  const store = core().createBestStore(storage);
  assert.deepEqual(store.save(33), { best: 33, stored: false });
  assert.equal(storage.getItem('nbc.swish20.best.v1'), '10');
  assert.equal(store.read(), 33);
  storage.setItem = setItem;
  assert.deepEqual(store.save(4), { best: 33, stored: true });
  assert.equal(storage.getItem('nbc.swish20.best.v1'), '33');
});
