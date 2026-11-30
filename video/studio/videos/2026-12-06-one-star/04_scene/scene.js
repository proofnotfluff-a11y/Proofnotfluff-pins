/* 2026-12-06-one-star (v4 told): the v4 template's helpers (wordT, px, plate, stampPlate, steps, push, focus) kept whole */
/* from 2026-12-05-wrong-house; places drawn for this story; cards only for numbers and names, no label (Todd, Nov 19). */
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
const BLUE = '#5B8FB9', WOOD = '#8C5A33', DWOOD = '#5A3A22', GREY = '#9AA0AD', SLATE = '#4A4E5A';
/* a pixel star, filled gold or empty grey */
const star = (P, x, y, on) => { const c = on ? GOLD : '#C9CCD3'; P(x + 6, y, 4, 16, c); P(x, y + 6, 16, 4, c); P(x + 3, y + 3, 10, 10, c); };
/* her phone on the table: n review cards with one star each; gone (0 to 1) wipes the cards away one by one */
const phone = (k, n, o = {}) => {
  const P = px(k);
  P(0, 0, 360, 640, DWOOD); for (let y = 14; y < 640; y += 26) P(0, y, 360, 2, '#4A2E1B');
  P(92, 236, 176, 330, INK); P(100, 252, 160, 300, '#F4EFE6'); P(160, 242, 40, 4, '#3A2F45');
  const gone = o.gone || 0;
  for (let i = 0; i < n; i++) {
    if (gone * n > n - 1 - i + 0.001) continue;
    const y = 266 + i * 70;
    P(108, y, 144, 56, INK); P(110, y + 2, 140, 52, CREAM);
    P(116, y + 8, 16, 16, i ? TEAL : WINE);
    for (let j = 0; j < 5; j++) star(P, 138 + j * 22, y + 6, j < 1);
    P(116, y + 32, 120, 4, '#C9B79C'); P(116, y + 42, 90, 4, '#C9B79C');
  }
  if (o.empty && gone >= 1) { P(130, 380, 100, 4, '#C9CCD3'); }
};
/* the kitchen: a plum wall and the table edge */
const kitchen = (k, dim = 0) => { const P = px(k); wall(k, '#3B2F4A', '#33283F'); P(240, 120, 80, 100, INK); P(244, 124, 72, 92, '#87CEEB'); P(278, 124, 4, 92, INK); P(0, 470, 360, 170, WOOD); P(0, 470, 360, 4, DWOOD); dimmer(k, dim); };
/* his side: a grey wall, a whiteboard of jobs */
const office = (k, cal = 0, dim = 0) => {
  const P = px(k); wall(k, '#4A4E5A', '#42464F');
  P(60, 110, 240, 190, INK); P(64, 114, 232, 182, CREAM);
  for (let r = 0; r < 4; r++) for (let c = 0; c < 6; c++) { const x = 72 + c * 37, y = 140 + r * 38; P(x, y, 32, 32, '#E6D3BC'); if (cal < 1 && (r * 6 + c) % 3 === 0 && (r * 6 + c) / 24 >= cal) P(x + 4, y + 10, 24, 10, TEAL); }
  P(64, 114, 232, 18, RED); P(0, 470, 360, 170, '#5A4A3A');
  dimmer(k, dim);
};
/* her house on a quiet street, his truck at the curb */
const street = (k, f = [180, 300, 1.4]) => {
  focus(k, f[0], f[1], f[2], (P) => {
    groundW(P, Math.floor(k.T * 30)); tree(P, 40, 178, 1.1); tree(P, 330, 182, 1.2);
    const x = 100, y = 220, w = 160, h = 96;
    P(x, y, w, h, INK); P(x + 3, y + 3, w - 6, h - 3, '#D9C8E0'); for (let yy = y + 10; yy < y + h; yy += 8) P(x + 3, yy, w - 6, 1, '#C6B4CF');
    for (let i = 0; i < 20; i++) P(x - 8 + i * 4, y - i * 2, w + 16 - i * 8, 2, i % 5 === 4 ? '#2B2033' : PLUM);
    [[18, 20], [112, 20], [18, 58], [112, 58]].forEach(([a, b]) => { P(x + a, y + b, 28, 22, INK); P(x + a + 2, y + b + 2, 24, 18, BLUE); });
    P(x + 66, y + 50, 28, 46, INK); P(x + 68, y + 52, 24, 44, RED);
    P(-400, 380, 1200, 40, '#5E6470'); for (let xx = -390; xx < 760; xx += 50) P(xx, 399, 24, 3, GOLD);
    const tx = 210; P(tx, 350, 110, 30, INK); P(tx + 2, 352, 106, 26, CREAM); P(tx + 66, 330, 42, 24, INK); P(tx + 68, 332, 38, 20, CREAM); P(tx + 74, 335, 26, 12, '#BDE6F5');
    P(tx + 6, 360, 50, 8, ORANGE); [tx + 18, tx + 86].forEach((wx) => { P(wx, 374, 16, 16, INK); P(wx + 5, 379, 6, 6, GREY); });
  });
};
/* inside: a torn-up floor and an open wall */
const room = (k, dim = 0) => {
  const P = px(k); wall(k, '#E6D3BC', '#D2BCA2');
  P(30, 120, 130, 220, '#C9B79C'); for (let x = 36; x < 160; x += 24) P(x, 120, 8, 220, '#B08A5A'); P(30, 120, 130, 8, '#B08A5A');
  P(0, 400, 360, 240, '#B07A47'); for (let y = 410; y < 640; y += 18) P(0, y, 360, 2, '#8C5A33');
  P(180, 430, 120, 90, '#3A3430'); for (let i = 0; i < 5; i++) P(186 + i * 22, 436, 14, 70, '#5A524A');
  dimmer(k, dim);
};
/* the jewelry box on her dresser, open and empty */
const jewel = (k, z = 1) => {
  zoom(k, z, (P) => {
    wall(k, '#3B2F4A', '#33283F'); P(0, 360, 360, 280, DWOOD); P(0, 360, 360, 6, '#4A2E1B');
    P(90, 170, 180, 110, INK); P(94, 174, 172, 102, WINE); P(104, 184, 152, 82, '#5A2432');
    P(80, 280, 200, 90, INK); P(84, 284, 192, 82, WINE); P(96, 296, 168, 54, '#2B1A20');
    for (let i = 0; i < 4; i++) P(104 + i * 40, 304, 32, 38, '#3A2228');
    P(170, 330, 20, 6, GOLD);
  });
};
/* one key on a ring, held up close */
const key = (k, T) => {
  const P = px(k); wall(k, '#2B2033', '#251B2C');
  const sw = Math.round(Math.sin(T * 3) * 2);
  P(170, 120, 20, 80, GREY); P(150 + sw, 180, 60, 60, INK); P(156 + sw, 186, 48, 48, GOLD); P(170 + sw, 200, 20, 20, INK);
  P(174 + sw, 240, 12, 140, INK); P(176 + sw, 240, 8, 138, GOLD); P(186 + sw, 340, 22, 8, GOLD); P(186 + sw, 360, 16, 8, GOLD);
};
/* a public front: the courthouse (columns) or the state office (a round seal) */
const civic = (k, kind = 'court', dim = 0) => {
  const P = px(k);
  P(0, 0, 360, 420, SKY); P(0, 420, 360, 220, '#8C8F99');
  if (kind === 'court') {
    for (let i = 0; i < 16; i++) P(30 + i * 9, 150 - i * 4, 300 - i * 18, 4, i % 4 === 3 ? GREY : '#C9CCD3');
    P(30, 150, 300, 14, INK); P(34, 154, 292, 8, '#E6E8EC');
    for (let x = 50; x < 320; x += 44) { P(x, 164, 20, 200, INK); P(x + 2, 164, 16, 200, '#E6E8EC'); }
    for (let s = 0; s < 4; s++) P(20 - s * 6, 364 + s * 14, 320 + s * 12, 14, s % 2 ? '#C9CCD3' : '#B4B8C2');
  } else {
    P(40, 170, 280, 250, INK); P(44, 174, 272, 246, '#C9CCD3'); for (let y = 200; y < 400; y += 40) for (let x = 60; x < 300; x += 40) { P(x, y, 24, 24, INK); P(x + 2, y + 2, 20, 20, BLUE); }
    P(150, 110, 60, 60, INK); P(154, 114, 52, 52, GOLD); P(166, 126, 28, 28, '#B8452A');
    P(150, 340, 60, 80, SLATE);
  }
  dimmer(k, dim);
};
/* the police car at the curb, its lights going; away (0 to 1) drives it off */
const cruiser = (k, T, away = 0) => {
  focus(k, 180, 330, 2.0, (P) => {
    groundW(P, 0); P(-400, 350, 1200, 70, '#5E6470');
    const x = 110 + away * 420;
    P(x, 320, 150, 40, INK); P(x + 2, 322, 146, 36, CREAM); P(x + 30, 296, 90, 28, INK); P(x + 34, 300, 82, 20, '#BDE6F5');
    P(x + 2, 334, 146, 8, SLATE); const on = Math.floor(T * 6) % 2;
    P(x + 54, 288, 20, 8, on ? RED : '#5A2432'); P(x + 76, 288, 20, 8, on ? '#3A2F45' : BLUE);
    [x + 20, x + 106].forEach((wx) => { P(wx, 350, 22, 22, INK); P(wx + 7, 357, 8, 8, GREY); });
  });
};
/* the courtroom: wood wall, the bench, two tables, the jury box between */
const court = (k, f = [180, 330, 1.0], dim = 0) => {
  focus(k, f[0], f[1], f[2], (P) => {
    P(-400, -400, 1200, 800, '#6B4426'); for (let x = -400; x < 800; x += 30) P(x, -400, 2, 800, '#5A3A22');
    P(-400, 400, 1200, 400, '#4A2E1B');
    P(110, 160, 140, 70, INK); P(114, 164, 132, 66, '#8C5A33'); P(166, 120, 28, 28, GOLD);
    P(130, 250, 100, 60, INK); P(134, 254, 92, 56, '#7A5030'); for (let i = 0; i < 3; i++) P(140 + i * 28, 240, 20, 14, '#3A2F45');
    P(10, 360, 120, 40, INK); P(14, 364, 112, 36, WOOD); P(230, 360, 120, 40, INK); P(234, 364, 112, 36, WOOD);
  }, 880);
  dimmer(k, dim);
};
/* a wall clock whose hands spin through the hours */
const clock = (k, T, t0) => {
  const P = px(k); wall(k, '#E6D3BC', '#D2BCA2');
  const cx = 180, cy = 260, r = 70;
  for (let a = 0; a < 64; a++) { const t = a / 64 * Math.PI * 2; P(cx + Math.cos(t) * r - 4, cy + Math.sin(t) * r - 4, 8, 8, INK); }
  for (let a = 0; a < 12; a++) { const t = a / 12 * Math.PI * 2; P(cx + Math.cos(t) * (r - 14) - 2, cy + Math.sin(t) * (r - 14) - 2, 4, 4, SLATE); }
  const u = (T - t0) * 9, hand = (ang, len, w, c) => { for (let i = 0; i < len; i += 3) P(cx + Math.sin(ang) * i - w / 2, cy - Math.cos(ang) * i - w / 2, w, w, c); };
  hand(u * Math.PI * 2 / 12, 40, 6, INK); hand(u * Math.PI * 2, 58, 4, RED);
};
const her = (k, x, sc, pose, mood, o = {}) => owner(k, x, sc, pose, mood, Object.assign({feet: 1950}, o));
const him = (k, x, sc, pose, o = {}) => pro(k, x, sc, pose, Object.assign({feet: 1950}, o));
const L_HER = {cx: 290, bg: INK, rule: WINE, pad: 24}, L_HIM = {cx: 800, bg: INK, rule: GOLD, pad: 24};

window.SCENE = {
  look: 'arcade',
  v4: true,
  host: false,
  endCard: false,
  images: [],
  trauma: {level: 0.6, other: 0.4, end: 0.5},
  sections: {
    /* ---- hook: frame 0 the phone, two one-star reviews, the suit; 0.5 s her; "remodeler" him; "seven" $750,000 ---- */
    hook: (k, T) => {
      const tH = 0.5, tR = Math.max(1.2, W(k, 'hook', /^remodeler/i, 2.0)), tS = Math.max(tR + 0.6, W(k, 'hook', /^seven/i, 3.2));
      if (T < tH) { phone(k, 2); plate(k, [['SUED FOR', 132, CREAM], ['$750,000', 198, GOLD]], 264); }
      else if (T < tR) { k.cut(tH); kitchen(k, 0.1); her(k, 540, 3.0, 'phone', 'cross'); }
      else { k.cut(tR); push(k, T, tR, () => { office(k, 0, 0.1); him(k, 540, 3.0, 'clip', {face: -1}); }, 0.05, 1000); if (T >= tS) steps(k, T, [[tS, [['SUED FOR', 132, CREAM], ['$750,000', 198, GOLD]], 1]]); }
      return {host: false};
    },
    /* ---- place: her street, his truck at the curb; 2012 ---- */
    place: (k, T) => {
      const t0 = k.S('place'), tY = W(k, 'place', /^(2012|twenty)/i, 2.4);
      k.cut(t0);
      street(k, [180, 300, 1.35 + 0.15 * clamp((T - t0) / 4)]);
      if (T >= tY) steps(k, T, [[tY, [['2012', 198, GOLD]], 1]]);
      return {host: false};
    },
    /* ---- job: inside, half-done work; on "ended" she points him out ---- */
    job: (k, T) => {
      const t0 = k.S('job'), tE = W(k, 'job', /^ended/i, 2.2);
      k.cut(t0);
      room(k, 0.05);
      if (T < tE) { him(k, 320, 2.2, 'lean', {feet: 1800, face: 1}); her(k, 790, 2.2, 'refuse', 'cross', {feet: 1800}); }
      else { k.cut(tE); him(k, 320, 2.2, 'shrug', {feet: 1800, face: 1}); her(k, 790, 2.2, 'point', 'cross', {feet: 1800, at: [1040, 700]}); }
      return {host: false};
    },
    /* ---- reviews: her phone, the first review filling in; SHODDY ---- */
    reviews: (k, T) => {
      const t0 = k.S('reviews'), tS = W(k, 'reviews', /^shoddy/i, 3.0);
      k.cut(t0);
      push(k, T, t0, () => phone(k, T < tS ? 1 : 2), 0.06, 900);
      if (T >= tS) steps(k, T, [[tS, [['SHODDY', 198, RED]], 1]]);
      return {host: false};
    },
    /* ---- key: the empty jewelry box; on "key" one key held up ---- */
    key: (k, T) => {
      const t0 = k.S('key'), tK = W(k, 'key', /^key/i, 4.0);
      if (T < tK) { k.cut(t0); jewel(k, 1 + 0.12 * clamp((T - t0) / 4)); }
      else { k.cut(tK); key(k, T); }
      return {host: false};
    },
    /* ---- thief: him close, reading it on his phone, cross ---- */
    thief: (k, T) => {
      const t0 = k.S('thief'), tT = W(k, 'thief', /^thief/i, 1.4);
      k.cut(t0);
      office(k, 0, 0.15); him(k, 540, 3.0, T < tT ? 'clip' : 'shrug', {face: -1});
      if (T >= tT) steps(k, T, [[tT, [['THIEF?', 198, RED]], 1]]);
      return {host: false};
    },
    /* ---- sue: his job board emptying; LOST $300,000 HE SAYS; on "court" the courthouse ---- */
    sue: (k, T) => {
      const t0 = k.S('sue'), tN = W(k, 'sue', /^three/i, 2.4), tC = W(k, 'sue', /^court/i, 6.6);
      const tW = W(k, 'sue', /^work/i, 5.0);
      if (T < tC) { k.cut(t0); if (T < tW) push(k, T, t0, () => office(k, clamp((T - t0) / 3)), 0.12, 900); else { k.cut(tW); office(k, 1, 0.15); him(k, 540, 3.0, 'shrug', {face: -1}); } if (T >= tN) steps(k, T, [[tN, [['LOST $300,000', 132, GOLD], ['HE SAYS', 132, CREAM]], 1]]); }
      else { k.cut(tC); push(k, T, tC, () => civic(k, 'court'), 0.06, 900); }
      return {host: false};
    },
    /* ---- back: her close at the table, arms folded; on "sued" her own papers ---- */
    back: (k, T) => {
      const t0 = k.S('back'), tS = W(k, 'back', /^sued/i, 2.0);
      k.cut(t0);
      kitchen(k, 0.1);
      if (T < tS) her(k, 540, 3.0, 'refuse', 'cross');
      else { k.cut(tS); her(k, 400, 2.7, 'point', 'smug', {at: [900, 1000], feet: 1900}); const P = px(k); P(250, 300, 70, 90, INK); P(253, 303, 64, 84, CREAM); for (let y = 315; y < 380; y += 10) P(260, y, 48, 3, '#C9B79C'); }
      return {host: false};
    },
    /* ---- report: the state office; on "arrested" the police car, lights going ---- */
    report: (k, T) => {
      const t0 = k.S('report'), tA = W(k, 'report', /^arrested/i, 3.6);
      if (T < tA) { k.cut(t0); push(k, T, t0, () => civic(k, 'state'), 0.06, 900); }
      else { k.cut(tA); cruiser(k, T, 0); }
      return {host: false};
    },
    /* ---- dropped: the car drives off; CHARGES DROPPED ---- */
    dropped: (k, T) => {
      const t0 = k.S('dropped'), tD = W(k, 'dropped', /^dropped/i, 2.8);
      k.cut(t0);
      cruiser(k, T, clamp((T - t0) / 3.2));
      if (T >= tD) steps(k, T, [[tD, [['CHARGES', 132, CREAM], ['DROPPED', 132, TEAL]], 1]]);
      return {host: false};
    },
    /* ---- jury: the courtroom, wide; him at the left table, her at the right ---- */
    jury: (k, T) => {
      const t0 = k.S('jury');
      k.cut(t0);
      court(k, [180, 330, 1.0 + 0.08 * clamp((T - t0) / 2.2)]);
      him(k, 240, 1.1, 'stand', {feet: 1380, face: 1}); her(k, 840, 1.1, 'stand', 'calm', {feet: 1380});
      return {host: false};
    },
    /* ---- lawyers: his side close, CAMPAIGN; on "terrified" her side close; on "warn" TO WARN PEOPLE ---- */
    lawyers: (k, T) => {
      const t0 = k.S('lawyers'), tCa = W(k, 'lawyers', /^campaign/i, 1.6), tT = W(k, 'lawyers', /^her$/i, 2.9), tW = W(k, 'lawyers', /^warn/i, 6.0);
      if (T < tT) { k.cut(t0); court(k, [70, 330, 2.2], 0.2); him(k, 540, 3.0, 'talk', {face: -1}); if (T >= tCa) steps(k, T, [[tCa, [['CAMPAIGN', 198, GOLD]], 1]]); }
      else { k.cut(tT); court(k, [290, 330, 2.2], 0.2); her(k, 540, 3.0, T < tW ? 'refuse' : 'talk', 'calm'); if (T >= tW) steps(k, T, [[tW, [['TO WARN', 132, CREAM], ['PEOPLE', 132, TEAL]], 1]]); }
      return {host: false};
    },
    /* ---- hours: the clock spins; 9 HOURS ---- */
    hours: (k, T) => {
      const t0 = k.S('hours'), tN = W(k, 'hours', /^nine/i, 1.4);
      k.cut(t0);
      clock(k, T, t0);
      if (T >= tN) steps(k, T, [[tN, [['9 HOURS', 198, GOLD]], 1]]);
      return {host: false};
    },
    /* ---- end (the payoff, 78% in): the courtroom; BOTH DEFAMED; then $0 and $0, one each side ---- */
    end: (k, T) => {
      const t0 = k.S('end'), tD = W(k, 'end', /^defamed/i, 1.6), tZ = W(k, 'end', /^dollar/i, 4.8);
      k.cut(t0);
      court(k, [180, 340, 1.15 + 0.1 * clamp((T - t0) / 5)], 0.25);
      him(k, 250, 1.3, T < tZ ? 'stand' : 'shrug', {feet: 1450, face: 1}); her(k, 830, 1.3, T < tZ ? 'stand' : 'argue', T < tZ ? 'calm' : 'cross', {feet: 1450});
      if (T >= tD && T < tZ) steps(k, T, [[tD, [['BOTH', 132, CREAM], ['DEFAMED', 132, RED]], 1]]);
      if (T >= tZ) { steps(k, T, [[tZ, [['$0', 198, GOLD]], 1]], L_HIM); steps(k, T, [[tZ, [['$0', 198, GOLD]], 1]], L_HER); }
      return {host: false};
    },
    /* ---- down: her phone, the reviews wiped away one by one ---- */
    down: (k, T) => {
      const t0 = k.S('down'), tS = W(k, 'down', /^shortly/i, 3.0);
      k.cut(t0);
      if (T < tS) { kitchen(k, 0.1); her(k, 540, 3.0, 'phone', 'calm'); }
      else { k.cut(tS); phone(k, 2, {gone: clamp((T - tS) / 1.6), empty: true}); }
      return {host: false};
    },
    /* ---- ask: the split, her with the phone left, him with his papers right; a label each on its word ---- */
    ask: (k, T) => {
      const t0 = k.S('ask'), tWr = W(k, 'ask', /^wrote/i, 2.4), tSu = W(k, 'ask', /^sued/i, 4.0);
      k.cut(t0);
      push(k, T, t0, () => { split(k); her(k, 290, 2.3, 'phone', 'calm', {feet: 1850}); him(k, 800, 2.3, 'clip', {feet: 1850, face: -1}); }, 0.08, 1100);
      if (T >= tWr) steps(k, T, [[tWr, [['SHE', 132, CREAM], ['WROTE IT', 132, GOLD]], 1]], L_HER);
      if (T >= tSu) steps(k, T, [[tSu, [['HE', 132, CREAM], ['SUED', 132, GOLD]], 1]], L_HIM);
      return {host: false};
    },
  },
};
