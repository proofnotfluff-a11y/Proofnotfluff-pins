/* 2026-12-06-roof-back (v4 told): the v4 template's helpers (wordT, px, plate, stampPlate, steps, push, focus) kept whole */
/* from 2026-12-06-one-star; places drawn for this story; cards only for numbers and names, no label (Todd, Nov 19). */
const INK = '#120D14', CREAM = '#FFF7EA', SAND = '#E6D3BC', GOLD = '#F7C873', ORANGE = '#F2A541', RED = '#E2633B', TEAL = '#6FB7A8', DTEAL = '#2F6F67', NIGHT = '#1B1420', PLUM = '#2B2033', WINE = '#7A3442', SKY = '#87CEEB';
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const WS = () => (window.WORDS && window.WORDS.words) || [];
/* the start of the first word matching re at or after a cue (id) or a time; dflt seconds after it when no word matches */
const wordT = (k, id, re, dflt = 0) => {
  const t0 = typeof id === 'number' ? id : k.S(id);
  const w = WS().find((x) => x.start >= t0 - 0.05 && re.test(x.w));
  return w ? w.start : t0 + dflt;
};
/* the low-res painter (360 x 640, one unit = 3 frame pixels) */
const px = (k) => {
  const ctx = k.ctx;
  return (x, y, w, h, c) => { x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h); if (w > 0 && h > 0 && c) { ctx.fillStyle = c; ctx.fillRect(x * 3, y * 3, w * 3, h * 3); } };
};
/* a centered plate of rows [[text, size, color], ...] with its top at y; returns its bottom. Sizes are whole steps of */
/* the display face (66, 132, 198) so the pixels stay square. */
const plate = (k, rows, y, o = {}) => {
  const cx = o.cx || 540, pad = o.pad || 36, gap = o.gap || 18;
  const hs = rows.map(([, z]) => Math.round(z * 1.0)), w = Math.ceil((Math.max(...rows.map(([s, z]) => k.measure(s, {size: z}))) + 2 * pad) / 6) * 6;
  const h = hs.reduce((a, b) => a + b, 0) + gap * (rows.length - 1) + 2 * pad - 6, x = Math.round((cx - w / 2) / 3) * 3;
  k.shape(k.rectPts(x + 9, y + 9, w, h, 0), {fill: INK, line: false});
  k.shape(k.rectPts(x, y, w, h, 0), {fill: o.bg || NIGHT, line: false});
  k.shape(k.rectPts(x, y, w, 9, 0), {fill: o.rule || ORANGE, line: false});
  let yy = y + pad;
  rows.forEach(([s, z, c], i) => { k.text(s, cx, yy, {size: z, color: c || CREAM, align: 'center'}); yy += hs[i] + gap; });
  return y + h;
};
/* the same plate landing as a stamp at t0 (put a [sfx: stamp] cue there for the hit-stop) */
const stampPlate = (k, rows, y, t0, o = {}) => {
  const hgt = rows.reduce((a, [, z]) => a + z, 0) + 18 * (rows.length - 1) + 66;
  return k.stampIn(t0, () => plate(k, rows, y, o), {at: [o.cx || 540, y + hgt], freeze: o.freeze, drop: o.drop});
};

const zoom = (k, z, fn) => { const c = k.ctx; c.save(); if (z !== 1) { c.translate(540 * (1 - z), 836 * (1 - z)); c.scale(z, z); } fn(px(k)); c.restore(); };
const dimmer = (k, a) => { if (a) px(k)(0, 0, 360, 640, `rgba(18,13,20,${a})`); };
const wall = (k, c, c2) => { const P = px(k); P(0, 0, 360, 640, c); for (let y = 20; y < 640; y += 22) P(0, y, 360, 1, c2); };
/* a second person as a plain dark shape (the business partner: no source describes them, so no face and no clothes) */
const shape2 = (k, x, y, s = 1) => { const c = k.ctx, q = (v) => Math.round(v / 3) * 3; c.fillStyle = '#3A2F45'; c.fillRect(q(x - 33 * s), q(y - 345 * s), q(66 * s), q(72 * s)); c.fillRect(q(x - 12 * s), q(y - 273 * s), q(24 * s), q(15 * s)); c.fillRect(q(x - 54 * s), q(y - 258 * s), q(108 * s), q(18 * s)); c.fillRect(q(x - 66 * s), q(y - 240 * s), q(132 * s), q(130 * s)); c.fillRect(q(x - 45 * s), q(y - 110 * s), q(36 * s), q(110 * s)); c.fillRect(q(x + 9 * s), q(y - 110 * s), q(36 * s), q(110 * s)); };
/* the cast. Close shots from the waist up, feet far below the frame (feet 1700 or so), faces between y 700 and 1100. */
const pro = (k, x, sc, pose, o = {}) => k.snow(x, o.feet || 1150, Object.assign({scale: sc, pose, face: 1, talk: false}, o));
const owner = (k, x, sc, pose, mood, o = {}) => k.client(x, o.feet || 1150, Object.assign({role: 'homeowner', scale: sc, pose, mood, face: -1}, o));
/* a row of plates in time: [[t, rows, stamp?], ...]; the last one whose time has come shows; a later one lands as a stamp */
const steps = (k, T, list, o = {}, y = 264) => {
  let i = 0; list.forEach(([t], j) => { if (j && T >= t - 0.06) i = j; });
  const [t, rows, st] = list[i];
  if (i === 0 && !st) return plate(k, rows, y, o);
  return stampPlate(k, rows, y, t, Object.assign({drop: 0.06, freeze: 4}, o));
};
const push = (k, T, t0, fn, amt = 0.07, cy = 1100) => { const c = k.ctx, z = 1 + amt * clamp((T - t0) / 4); c.save(); c.translate(540, cy); c.scale(z, z); c.translate(-540, -cy); fn(); c.restore(); };
const W = (k, id, re, d) => wordT(k, id, re, d) - 0.1;
const focus = (k, ux, uy, z, fn, fy = 880) => { const c = k.ctx; c.save(); c.translate(540, fy); c.scale(z, z); c.translate(-ux * 3, -uy * 3); fn(px(k)); c.restore(); };
/* a wide ground that reaches past the frame on every side, for focused shots */
const groundW = (P, F) => { P(-400, -400, 1200, 700, SKY); P(-400, 300, 1200, 16, '#BDE6F5'); const cx = (Math.floor(F / 6) % 440) - 70; P(cx, 92, 46, 9, CREAM); P(cx + 10, 85, 24, 7, CREAM); P(-400, 316, 1200, 700, '#3E7A62'); P(-400, 316, 1200, 3, '#2F5A4A'); for (let i = 0; i < 90; i++) P(-200 + (i * 53) % 760, 324 + (i * 37) % 300, 3, 1, '#2F5A4A'); };
const tree = (P, x, y, s = 1) => { P(x - 4 * s, y + 46 * s, 8 * s, 40 * s, '#5A3A22'); P(x - 28 * s, y + 10 * s, 56 * s, 42 * s, '#24453A'); P(x - 20 * s, y, 40 * s, 56 * s, '#2F5A4A'); P(x - 12 * s, y + 6 * s, 14 * s, 12 * s, '#3E7A62'); };
const split = (k) => { const P = px(k); P(0, 0, 180, 640, '#253048'); P(180, 0, 180, 640, '#5A4A2A'); P(178, 0, 4, 640, INK); for (let y = 20; y < 640; y += 22) { P(0, y + 11, 178, 1, '#1D2740'); P(182, y, 178, 1, '#4A3C22'); } };


/* ---- the places (low-res painter units, 360 x 640) ---- */
const BLUE = '#5B8FB9', WOOD = '#8C5A33', DWOOD = '#5A3A22', GREY = '#9AA0AD', SLATE = '#4A4E5A', SHING = '#3E3A44', SHING2 = '#2E2A34', PLY = '#C8A26A', FELT = '#22202A';
const WINTER = '#9AA6B4', STORM = '#5E6672';
/* a ground for winter (grey sky, brown grass) or summer (the template's) */
const groundWinter = (P, F) => { P(-400, -400, 1200, 700, WINTER); P(-400, 300, 1200, 16, '#B4BEC9'); P(-400, 316, 1200, 700, '#7A6A4A'); P(-400, 316, 1200, 3, '#5E5038'); for (let i = 0; i < 90; i++) P(-200 + (i * 53) % 760, 324 + (i * 37) % 300, 3, 1, '#5E5038'); };
/* her house. roof: 'new' shingles, 'half' half shingled, 'bare' plywood boards; season 'summer' or 'winter' (a wreath) */
const house = (k, f, roof = 'new', season = 'summer', o = {}) => {
  focus(k, f[0], f[1], f[2], (P) => {
    const F = Math.floor(k.T * 30);
    if (season === 'winter') groundWinter(P, F); else groundW(P, F);
    tree(P, 34, 180, 1.1); tree(P, 332, 184, 1.2);
    const x = 96, y = 214, w = 168, h = 100;
    P(x, y, w, h, INK); P(x + 3, y + 3, w - 6, h - 3, '#E8DCC8'); for (let yy = y + 10; yy < y + h; yy += 8) P(x + 3, yy, w - 6, 1, '#D6C7AE');
    for (let i = 0; i < 22; i++) {
      const rx = x - 10 + i * 4, rw = w + 20 - i * 8, ry = y - i * 2;
      let c = i % 4 === 3 ? SHING2 : SHING;
      if (roof === 'bare') c = i % 3 === 2 ? '#2A1E14' : PLY;
      if (roof === 'half') c = i < 11 ? (i % 4 === 3 ? SHING2 : SHING) : (i % 4 === 3 ? '#A9844E' : PLY);
      P(rx, ry, rw, 2, c);
    }
    if (roof === 'bare') { for (let i = 0; i < 7; i++) { const rx = x + 4 + i * 26, top = y - 42 + Math.round(Math.abs(rx + 1 - (x + w / 2)) / 2); P(rx, top, 4, y - top, '#2A1E14'); } P(x + 40, y - 20, 34, 12, '#2A1E14'); P(x + 104, y - 14, 26, 10, '#2A1E14'); }
    [[16, 20], [124, 20], [16, 60], [124, 60]].forEach(([a, b]) => { P(x + a, y + b, 28, 22, INK); P(x + a + 2, y + b + 2, 24, 18, season === 'winter' ? '#F7E3A8' : BLUE); });
    P(x + 68, y + 50, 30, 50, INK); P(x + 70, y + 52, 26, 48, DTEAL);
    if (season === 'winter') { for (let a = 0; a < 16; a++) { const t = a / 16 * Math.PI * 2; P(x + 83 + Math.cos(t) * 9 - 2, y + 66 + Math.sin(t) * 9 - 2, 5, 5, '#2F6B3A'); } P(x + 80, y + 74, 6, 5, RED); }
    if (o.pile) { P(250, 340, 70, 20, INK); for (let i = 0; i < 8; i++) P(254 + (i * 13) % 60, 330 + (i * 7) % 18, 16, 8, i % 2 ? SHING : SHING2); }
    if (o.bundle) { P(150, y - 40, 30, 12, INK); P(152, y - 38, 26, 8, SHING); }
  });
};
/* storm clouds rolling over a bare roof, rain starting */
const storm = (k, T, t0) => {
  focus(k, 180, 210, 1.6, (P) => {
    P(-400, -400, 1200, 900, STORM);
    const dx = Math.round((T - t0) * 14);
    for (let i = 0; i < 7; i++) { const cx = -60 + i * 70 + (dx % 70); P(cx, 90 + (i % 3) * 18, 90, 34, '#3A404C'); P(cx + 14, 76 + (i % 3) * 18, 56, 24, '#454C59'); }
    for (let i = 0; i < 22; i++) P(96 - 10 + i * 4, 214 - i * 2, 188 - i * 8, 2, i % 4 === 3 ? '#A9844E' : PLY);
    P(96, 214, 168, 100, INK); P(99, 217, 162, 97, '#D6C7AE');
    const r = Math.floor((T - t0) * 40);
    if (T - t0 > 0.6) for (let i = 0; i < 40; i++) P((i * 37 + r * 3) % 360, (i * 53 + r * 11) % 300, 1, 8, '#BDD3E6');
  });
};
/* her inside under the open ceiling: grey sky through the rafters, rain coming down on her */
const coverShot = (k, T, t0) => {
  const P = px(k); wall(k, '#E8DCC8', '#D6C7AE');
  P(0, 0, 360, 230, WINTER); for (let i = 0; i < 8; i++) P(i * 50 - 6, 0, 12, 230, '#2A1E14');
  P(0, 222, 360, 10, '#2A1E14'); P(0, 232, 22, 6, '#2A1E14'); P(70, 232, 40, 8, '#2A1E14'); P(200, 232, 30, 6, '#2A1E14'); P(300, 232, 60, 8, '#2A1E14');
  her(k, 540, 3.0, 'refuse', 'cross');
  const r = Math.floor((T - t0) * 34); for (let i = 0; i < 30; i++) P((i * 41 + r * 2) % 360, (i * 67 + r * 9) % 560, 2, 10, '#4F8FC4');
};
/* up through the open rafters: the grey sky */
const rafters = (k, T) => {
  const P = px(k); P(0, 0, 360, 640, WINTER);
  for (let i = 0; i < 7; i++) { P(i * 60 - 10, 0, 14, 640, '#8C6A3A'); P(i * 60 - 8, 0, 4, 640, '#A9844E'); }
  P(0, 300, 360, 18, '#7A5A30');
  const r = Math.floor(T * 30); for (let i = 0; i < 26; i++) P((i * 41 + r) % 360, (i * 67 + r * 9) % 640, 1, 7, '#E6EEF5');
};
/* inside: rain through a stained ceiling onto her couch and table */
const leak = (k, T, t0) => {
  const P = px(k); wall(k, '#D9C8A8', '#C9B79C');
  P(0, 0, 360, 90, '#BFAF92'); P(110, 60, 140, 40, '#8C7A5A'); P(130, 70, 100, 26, '#6E5E44');
  P(40, 330, 200, 90, INK); P(44, 334, 192, 60, WINE); P(44, 394, 192, 22, '#5A2432'); P(30, 320, 30, 100, INK); P(220, 320, 30, 100, INK);
  P(260, 380, 80, 10, INK); P(270, 390, 8, 60, INK); P(322, 390, 8, 60, INK);
  P(0, 470, 360, 170, '#8C7A5A');
  const r = (T - t0) * 60;
  for (let i = 0; i < 22; i++) { const y = 96 + ((i * 47 + r * 4) % 260); P(124 + (i * 23) % 112, y, 3, 14, '#4F8FC4'); }
  const wet = clamp((T - t0) / 3); P(100, 336, 120 * wet + 10, 8, '#3A5A78'); P(0, 520, 260 * wet, 6, '#7FA9C8');
};
/* her table: one envelope, not opened */
const envelope = (k, T, t0, z0 = 1, rate = 0.1) => {
  zoom(k, z0 + rate * clamp((T - t0) / 3), (P) => {
    P(0, 0, 360, 640, DWOOD); for (let y = 14; y < 640; y += 26) P(0, y, 360, 2, '#4A2E1B');
    P(90, 250, 180, 120, INK); P(94, 254, 172, 112, CREAM);
    for (let i = 0; i < 30; i++) { P(94 + i * 3, 254 + i * 2, 3, 3, '#D6C7AE'); P(263 - i * 3, 254 + i * 2, 3, 3, '#D6C7AE'); }
    P(110, 330, 60, 4, '#9AA0AD'); P(110, 340, 40, 4, '#9AA0AD'); P(228, 270, 22, 26, BLUE);
  });
};
/* a few bills in her hand; split (0 to 1) fans them into three small stacks */
const bills = (P, x, y, split = 0) => {
  for (let i = 0; i < 3; i++) { const dx = Math.round(split * (i - 1) * 26), dy = Math.round(split * Math.abs(i - 1) * 6); P(x + dx, y + dy - i * 3, 40, 20, INK); P(x + dx + 2, y + dy - i * 3 + 2, 36, 16, '#7FB38A'); P(x + dx + 14, y + dy - i * 3 + 6, 10, 8, '#4E8A5C'); }
};
/* a folded newspaper on a table, its last page turning over */
const paper = (k, T, t0) => {
  const P = px(k); P(0, 0, 360, 640, DWOOD); for (let y = 14; y < 640; y += 26) P(0, y, 360, 2, '#4A2E1B');
  P(70, 220, 220, 240, INK); P(74, 224, 212, 232, '#F1ECE2');
  P(84, 236, 192, 22, '#3A3430'); for (let r = 0; r < 9; r++) { P(84, 272 + r * 18, 90, 4, '#B9B2A6'); P(186, 272 + r * 18, 90, 4, '#B9B2A6'); }
  const u = clamp((T - t0) / 1.2), fw = Math.round(212 * (1 - u));
  if (u < 1) { P(74 + 212 - fw, 224, fw, 232, '#E3DCCF'); P(74 + 212 - fw, 224, 3, 232, '#B9B2A6'); }
};
/* the police car at the curb, its lights going */
const cruiser = (k, T, f = [180, 330, 2.0]) => {
  focus(k, f[0], f[1], f[2], (P) => {
    groundWinter(P, 0); P(-400, 350, 1200, 70, '#5E6470');
    const x = 110;
    P(x, 320, 150, 40, INK); P(x + 2, 322, 146, 36, CREAM); P(x + 30, 296, 90, 28, INK); P(x + 34, 300, 82, 20, '#BDE6F5');
    P(x + 2, 334, 146, 8, SLATE); const on = Math.floor(T * 6) % 2;
    P(x + 54, 288, 20, 8, on ? RED : '#5A2432'); P(x + 76, 288, 20, 8, on ? '#3A2F45' : BLUE);
    [x + 20, x + 106].forEach((wx) => { P(wx, 350, 22, 22, INK); P(wx + 7, 357, 8, 8, GREY); });
  });
};
const her = (k, x, sc, pose, mood, o = {}) => owner(k, x, sc, pose, mood, Object.assign({feet: 1950}, o));
const him = (k, x, sc, pose, o = {}) => pro(k, x, sc, pose, Object.assign({feet: 1950}, o));
const L_HER = {cx: 282, bg: INK, rule: WINE, pad: 18}, L_HIM = {cx: 806, bg: INK, rule: GOLD, pad: 18};
const doorBg = (k, dim = 0) => { const P = px(k); wall(k, '#E8DCC8', '#D6C7AE'); P(120, 80, 120, 420, INK); P(126, 86, 108, 414, DTEAL); P(212, 300, 10, 10, GOLD); for (let a = 0; a < 16; a++) { const t = a / 16 * Math.PI * 2; P(180 + Math.cos(t) * 24 - 4, 180 + Math.sin(t) * 24 - 4, 9, 9, '#2F6B3A'); } P(176, 200, 9, 8, RED); P(0, 500, 360, 140, '#7A6A4A'); dimmer(k, dim); };

window.SCENE = {
  look: 'arcade',
  v4: true,
  host: false,
  endCard: false,
  images: [],
  trauma: {level: 0.6, other: 0.4, end: 0.5},
  sections: {
    /* ---- hook: frame 0 the bare roof, ROOF STRIPPED; 0.5 s her close looking up; "stripped" the roof closer ---- */
    hook: (k, T) => {
      const tH = 0.5, tS = Math.max(1.4, W(k, 'hook', /^stripped/i, 3.0));
      if (T < tH) { house(k, [180, 165, 1.5], 'bare', 'winter'); plate(k, [['ROOF', 198, CREAM], ['STRIPPED', 198, RED]], 264); }
      else if (T < tS) { k.cut(tH); push(k, T, tH, () => { doorBg(k, 0.15); her(k, 540, 3.0, 'stand', 'cross', {face: -1}); }, 0.05, 1000); }
      else { k.cut(tS); house(k, [180, 215, 2.4 + 0.2 * clamp((T - tS) / 2)], 'bare', 'winter'); }
      return {host: false};
    },
    /* ---- deal: June, the roof going on, him up top with a bundle; JUNE ---- */
    deal: (k, T) => {
      const t0 = k.S('deal'), tJ = W(k, 'deal', /^june/i, 0.6);
      k.cut(t0);
      house(k, [180, 280, 1.3 + 0.12 * clamp((T - t0) / 4)], 'half', 'summer', {bundle: true});
      if (T >= tJ) steps(k, T, [[tJ, [['JUNE', 198, GOLD]], 1]]);
      return {host: false};
    },
    /* ---- spoken: the two of them talking in the yard, no papers; on "insurance" the envelope ---- */
    spoken: (k, T) => {
      const t0 = k.S('spoken'), tI = W(k, 'spoken', /^insurance/i, 2.6);
      if (T < tI) { k.cut(t0); focus(k, 180, 300, 1.0, (P) => groundW(P, Math.floor(k.T * 30))); him(k, 330, 2.3, 'talk', {feet: 1850, face: 1}); her(k, 760, 2.3, 'talk', 'calm', {feet: 1850}); }
      else { k.cut(tI); envelope(k, T, tI); }
      return {host: false};
    },
    /* ---- checkq: the envelope closer, still sealed, on her table ---- */
    checkq: (k, T) => {
      const t0 = k.S('checkq');
      k.cut(t0);
      envelope(k, T, t0, 1.25, 0.3);
      return {host: false};
    },
    /* ---- demand: winter, him close at her door, hand out; DECEMBER ---- */
    demand: (k, T) => {
      const t0 = k.S('demand'), tD = W(k, 'demand', /^(mid|december)/i, 0.6);
      k.cut(t0);
      push(k, T, t0, () => { doorBg(k, 0.1); him(k, 540, 3.0, 'point', {face: -1, at: [300, 900]}); }, 0.06, 1000);
      if (T >= tD) steps(k, T, [[tD, [['DECEMBER', 198, GOLD]], 1]]);
      return {host: false};
    },
    /* ---- parts: her close, a few bills; on "parts" they fan into three stacks ---- */
    parts: (k, T) => {
      const t0 = k.S('parts'), tP = W(k, 'parts', /^parts/i, 2.4);
      k.cut(t0);
      doorBg(k, 0.1); her(k, 520, 3.0, 'pay', 'calm');
      const P = px(k); bills(P, 30, 372, clamp((T - tP) / 0.5));
      return {host: false};
    },
    /* ---- refuse: him close, head shaking (a shrug); on "rain" the storm over the roof ---- */
    refuse: (k, T) => {
      const t0 = k.S('refuse'), tR = W(k, 'refuse', /^rain/i, 5.0);
      if (T < tR) { k.cut(t0); doorBg(k, 0.15); him(k, 540 + Math.round(Math.sin(T * 9) * 6), 3.0, T - t0 < 1.6 ? 'shrug' : 'point', {face: -1, at: [220, 300]}); }
      else { k.cut(tR); storm(k, T, tR); }
      return {host: false};
    },
    /* ---- gone: the roof close, bare boards, a pile of torn shingles on the lawn ---- */
    gone: (k, T) => {
      const t0 = k.S('gone');
      k.cut(t0);
      house(k, [185, 250, 1.45 + 0.12 * clamp((T - t0) / 4)], 'bare', 'winter', {pile: true});
      return {host: false};
    },
    /* ---- cover: up through the rafters at a grey sky, rain falling ---- */
    cover: (k, T) => {
      const t0 = k.S('cover');
      k.cut(t0);
      push(k, T, t0, () => coverShot(k, T, t0), 0.05, 900);
      return {host: false};
    },
    /* ---- rain: water through the ceiling onto her couch ---- */
    rain: (k, T) => {
      const t0 = k.S('rain');
      k.cut(t0);
      leak(k, T, t0);
      return {host: false};
    },
    /* ---- damage: closer on the soaked couch; $11,500 OF DAMAGE ---- */
    damage: (k, T) => {
      const t0 = k.S('damage');
      k.cut(t0);
      zoom(k, 1.6 + 0.08 * clamp((T - t0) / 4), () => leak(k, T, t0 - 3));
      const tB = W(k, 'damage', /^by$/i, 3.0);
      if (T < tB) steps(k, T, [[t0, [['$11,500', 198, GOLD], ['OF DAMAGE', 132, CREAM]], 1]]);
      return {host: false};
    },
    /* ---- arrest (the payoff, about 64% in): the police car at the curb, lights going ---- */
    arrest: (k, T) => {
      const t0 = k.S('arrest');
      k.cut(t0);
      cruiser(k, T, [180, 330, 1.6 + 0.12 * clamp((T - t0) / 3)]);
      return {host: false};
    },
    /* ---- charges: closer on the car; 2 MISDEMEANOR CHARGES; on "forty" $4,500 BOND ---- */
    charges: (k, T) => {
      const t0 = k.S('charges'), tB = W(k, 'charges', /^forty/i, 3.0);
      k.cut(t0);
      cruiser(k, T, [190, 320, 2.4]);
      steps(k, T, [[t0, [['2 MISDEMEANOR', 132, CREAM], ['CHARGES', 132, RED]], 1], [tB, [['$4,500', 198, GOLD], ['BOND', 132, CREAM]], 1]]);
      return {host: false};
    },
    /* ---- his: him close, arms out; on "scammed" he points back at her house ---- */
    his: (k, T) => {
      const t0 = k.S('his'), tS = W(k, 'his', /^scammed/i, 3.0);
      k.cut(t0);
      push(k, T, t0, () => { focus(k, 180, 300, 1.0, (P) => groundWinter(P, 0)); him(k, 540, 3.0, T < tS ? 'shrug' : 'point', {face: -1, at: [100, 500]}); }, 0.05, 1000);
      return {host: false};
    },
    /* ---- stop: the newspaper, its last page turning over ---- */
    stop: (k, T) => {
      const t0 = k.S('stop');
      k.cut(t0);
      paper(k, T, t0);
      return {host: false};
    },
    /* ---- ask: the split, her with the bills left, him with a bundle right; a label each on its word ---- */
    ask: (k, T) => {
      const t0 = k.S('ask'), tP = W(k, 'ask', /^pay$/i, 2.4), tC = W(k, 'ask', /^charged/i, 4.0);
      k.cut(t0);
      push(k, T, t0, () => { split(k); her(k, 290, 2.3, 'pay', 'calm', {feet: 1850}); him(k, 800, 2.3, 'clip', {feet: 1850, face: -1}); }, 0.08, 1100);
      if (T >= tP) steps(k, T, [[tP, [['SHE', 132, CREAM], ['COULDN\'T', 132, GOLD], ['PAY IN', 132, GOLD], ['FULL', 132, GOLD]], 1]], L_HER);
      if (T >= tC) steps(k, T, [[tC, [['HE WAS', 132, CREAM], ['CHARGED', 132, GOLD]], 1]], L_HIM);
      return {host: false};
    },
  },
};
