// Scripted drivers used by the tests. They press the same keys a player would.
// roam: wanders the road graph.  follow: drives along the game's own gold line.
window.roam = (o = {}) => { const L = lastExit, p = L.player, N = L.world.nodes; let cur = null, prev = null, rev = 0, stuck = 0;
  const ok = n => n.kind !== 'dock' && (o.alley || n.kind !== 'alley') && (o.decks || n.y < 1) && (!o.stay || n.realm === L.game.here);
  const near = () => N.filter(ok).sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) + Math.abs(a.y - p.y) * 9 - Math.hypot(b.x - p.x, b.z - p.z) - Math.abs(b.y - p.y) * 9)[0];
  return () => { const K = L.keys; for (const k in K) K[k] = false; if (!cur || Math.hypot(cur.x - p.x, cur.z - p.z) > 140) { cur = near(); prev = null; }
    if (Math.hypot(cur.x - p.x, cur.z - p.z) < 16) { const h = Math.atan2(p.vx, p.vz), away = n => { if (!o.shy) return 0; let s = 0; for (const c of L.police.list) if (c.on && !c.wreck && c.d < 160) { const d = Math.hypot(c.x - n.x, c.z - n.z); s -= Math.max(0, 1 - d / 120); } return s * 1.5; };
      const opt = cur.e.map(e => N[e[0]]).filter(n => n !== prev && ok(n)), sc = new Map(opt.map(n => [n, Math.cos(Math.atan2(n.x - cur.x, n.z - cur.z) - h) * (o.straight ?? .6) + Math.random() + away(n)])); const nx = opt.sort((a, b) => sc.get(b) - sc.get(a))[0] || prev || near(); prev = cur; cur = nx; }
    let dh = Math.atan2(cur.x - p.x, cur.z - p.z) - p.h; dh = Math.atan2(Math.sin(dh), Math.cos(dh));
    if (rev > 0) { rev--; K.KeyS = true; K[dh > 0 ? 'KeyD' : 'KeyA'] = true; return; }
    if (dh > .06) K.KeyA = true; if (dh < -.06) K.KeyD = true; const lim = Math.abs(dh) > .5 ? 16 : (o.v || 48) * L.REALMS[L.game.here].grip ** .4;
    if (p.f < lim) K.KeyW = true; else if (p.f > lim + 6) K.KeyS = true; if (Math.abs(dh) > .8 && p.f > 20) K.Space = true; if (o.nitro && Math.abs(dh) < .1 && p.nitro > .4) K.ShiftLeft = true;
    if (Math.abs(p.f) < 2) { if (++stuck > 50) { stuck = 0; rev = 50; } } else stuck = 0; }; };
window.follow = (o = {}) => { const L = lastExit, p = L.player, m = L.mission; let rev = 0, stuck = 0, side = 1;
  return () => { const K = L.keys, R = m.route; for (const k in K) K[k] = false; if (rev > 0) { rev--; K.KeyS = true; K[side > 0 ? 'KeyA' : 'KeyD'] = true; return; } if (!R.length) return;
    const type = m.S?.type, t = R.find(n => Math.hypot(n.x - p.x, n.z - p.z) > (type === 'jumps' ? 6 : 16)) || R[R.length - 1]; let dh = Math.atan2(t.x - p.x, t.z - p.z) - p.h; dh = Math.atan2(Math.sin(dh), Math.cos(dh));
    if (dh > .05) K.KeyA = true; if (dh < -.05) K.KeyD = true; const i = R.indexOf(t), n = R[i + 1]; let bend = 0; if (n) { bend = Math.abs(Math.atan2(n.x - t.x, n.z - t.z) - Math.atan2(t.x - p.x, t.z - p.z)); bend = Math.min(bend, 6.283 - bend); }
    const d = Math.hypot(t.x - p.x, t.z - p.z), g = L.REALMS[L.game.here].grip; let lim = Math.abs(dh) > .6 && d < 34 ? 7 : Math.abs(dh) > .45 ? 15 : bend > .6 ? 14 + d * .5 * g : (o.v || 44) * g ** .35; if (type === 'gap' && Math.abs(p.x + 160) < 7 && p.y > 5) lim = 70; if (type === 'jumps' && Math.abs(dh) < .3 && Math.abs(p.z - 1010) < 9) lim = 60;
    if (p.f < lim) K.KeyW = true; else if (p.f > lim + 4) K.KeyS = true; if (Math.abs(dh) > .9 && p.f > 18) K.Space = true; if ((o.nitro || type === 'gap') && Math.abs(dh) < .08 && bend < .3 && lim > 40) K.ShiftLeft = true;
    if (Math.abs(p.f) < 1.5) { if (++stuck > 45) { stuck = 0; rev = 45; side = Math.random() < .5 ? 1 : -1; } } else stuck = 0; }; };
window.step = (sec, fn) => { const n = Math.round(sec * 60); for (let i = 0; i < n; i++) { fn && fn(i); lastExit.T += 1 / 60; lastExit.tick(1 / 60, lastExit.T); } };
window.put = (x, z, h = 0, v = 0, y = 0) => { Object.assign(lastExit.player, { x, z, y, visY: y, h, vx: Math.sin(h) * v, vz: Math.cos(h) * v, vy: 0, yaw: 0, spin: 0, drift: 0, grounded: true, surf: null, health: 100, nitro: 1, emp: 0 }); };
window.setSave = (done, law) => { const L = lastExit; L.store.set('v1.missions', done); localStorage.removeItem('lastexit.v1.law'); L.store.set('v4.met', 511); L.law.load(); if (law) law(L.law); };
window.calm = () => { const g = lastExit.game; lastExit.endChase(); g.pursuit = 'free'; g.heat = 1; g.heatT = 0; lastExit.police.list.forEach(c => c.on = false); };
window.release = () => { for (const k in lastExit.keys) lastExit.keys[k] = false; };
// Play one mission. `safe` drivers cannot be damaged or busted; the others drive like a person who is not very careful.
window.playMission = (i, max = 300, safe = false) => { const L = lastExit, g = L.game, m = L.mission, M = L.MISSIONS[i]; setSave(i); g.retry = null; L.startRun(M); const nav = follow({ nitro: 1, v: 46 }), ro = roam({ nitro: 1, v: 48, straight: .3, stay: 1, shy: 1 }), log = []; let s = 0, left = 0, out = 0;
  while (s < max && g.state === 'play') { const was = m.step, c = m.cur, T = m.time, q = m.S; let near = 0; step(.25, () => { const S = m.S; let hunt = null; if (S?.type === 'wreck' || S?.type === 'survive') hunt = null; (m.route.length ? nav : ro)(); near = L.police.list.filter(c => c.on && !c.wreck && c.d < 32).length; if (S?.type === 'stations' ? m.goal && Math.hypot(m.goal.x - L.player.x, m.goal.z - L.player.z) < 40 : near > 1 && !S?.noEmp && Math.abs(L.player.f) < 14) L.fireEmp(); if (safe) { L.player.health = 100; g.bust = 0; } if (g.here !== M.realm) out++; });
    s += .25; if (c && (m.cur !== c || m.step !== was)) log.push(`${q.type} ${s | 0}s` + (T ? ` left ${T | 0}` : '')); if (c && !m.cur) break; }
  const won = L.store.get('v1.missions') > i; return { i, title: M.title, won, out, t: s, end: won ? '' : g.state === 'over' ? document.getElementById('overP').textContent : m.last ? 'failed' : 'unfinished ' + m.S?.type + ' ' + m.count + '/' + m.total, log: log.join(', '), hp: L.player.health | 0 }; };
