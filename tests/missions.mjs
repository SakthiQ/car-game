// node tests/missions.mjs safe [runs]     a driver that cannot crash proves every mission can be finished in its realm
// node tests/missions.mjs honest [runs] [from] [to]    a careless driver with normal damage measures the difficulty
import { open } from './harness.mjs'; const safe = process.argv[2] !== 'honest', runs = +process.argv[3] || 1, from = (+process.argv[4] || 1) - 1, to = +process.argv[5] || 19, { b, p } = await open(); let bad = 0;
for (let i = from; i < to; i++) { const r = []; for (let k = 0; k < runs; k++) r.push(await p.evaluate(([i, s]) => playMission(i, 300, s), [i, safe])); const w = r.filter(x => x.won).length, out = r.reduce((a, x) => a + x.out, 0); if (safe && (!w || out)) bad++;
  console.log(`${String(i + 1).padStart(2)} ${r[0].title.padEnd(18)} ${w}/${runs}  ${safe ? r[0].log + (out ? '  LEFT REALM ' + out : '') : 'hp ' + r.map(x => x.hp).join(',')}  ${[...new Set(r.map(x => x.end).filter(Boolean))].join(' | ')}`); }
if (p.errors.length) { bad++; console.log(p.errors.slice(0, 5)); } await b.close(); process.exit(bad ? 1 : 0);
