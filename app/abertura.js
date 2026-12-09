/* THE GATE — abertura e tela de login.
 *
 * Desenha por cima da ficha: céu estrelado, lua, anel de runas girando e um d20 em 3D.
 *   TheGateAbertura.montar()                  mostra o cenário (portal escurecido)
 *   TheGateAbertura.login({ entrar, local })  mostra "Entrar com Google" e "Continuar sem entrar".
 *       entrar() é chamado direto no clique (o navegador só abre a janela do Google assim) e deve
 *       devolver uma Promise; se ela falhar, o botão volta e TheGateAbertura.erro(msg) mostra o motivo.
 *   TheGateAbertura.tocar(fim)                 o portal acende, o d20 rola sozinho até o 20 e a
 *       abertura some, revelando a ficha. Clicar em qualquer lugar (ou Esc) pula. fim() é chamado no final.
 *   TheGateAbertura.fechar()                   some na hora.
 * Sem som. O laço de desenho para quando a abertura sai (nada fica rodando por trás da ficha).
 */
(function () {
  "use strict";
  if (window.TheGateAbertura) return;

  const CSS = `
  #gate-ab{position:fixed;inset:0;z-index:100;background:#05030c;color:#f3e6c4;font-family:'Cinzel',Georgia,serif;transition:opacity .7s ease;overflow:hidden}
  #gate-ab.saindo{opacity:0;pointer-events:none}
  #gate-ab canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
  #gate-ab .t{position:absolute;left:0;right:0;top:4vh;text-align:center;pointer-events:none;padding:0 16px;transition:opacity .6s}
  #gate-ab .t h1{margin:0;font-weight:900;font-size:clamp(30px,5.6vw,68px);letter-spacing:.22em;text-indent:.22em;text-shadow:0 0 24px rgba(255,190,90,.35),0 3px 14px rgba(0,0,0,.9)}
  #gate-ab .t p{margin:10px 0 0;font-weight:500;font-size:clamp(11px,1.3vw,15px);letter-spacing:.32em;color:rgba(243,230,196,.72);text-transform:uppercase}
  #gate-ab .a{position:absolute;left:0;right:0;bottom:4vh;display:flex;flex-direction:column;align-items:center;gap:8px;padding:0 16px;transition:opacity .7s}
  #gate-ab .a[hidden]{display:none}
  #gate-ab .a.saiu{opacity:0;pointer-events:none}
  #gate-ab .entrar{display:inline-flex;align-items:center;gap:12px;font-family:inherit;font-weight:700;font-size:clamp(14px,1.4vw,17px);letter-spacing:.18em;text-transform:uppercase;color:#f3e6c4;background:rgba(20,10,40,.55);border:1px solid rgba(243,214,150,.75);padding:15px 30px;border-radius:4px;cursor:pointer;backdrop-filter:blur(6px);transition:background .25s,box-shadow .25s,transform .15s}
  #gate-ab .entrar:hover{background:rgba(60,30,100,.55);box-shadow:0 0 28px rgba(255,200,110,.35)}
  #gate-ab .entrar:focus-visible,#gate-ab .local:focus-visible{outline:2px solid #f3d696;outline-offset:3px}
  #gate-ab .entrar:active{transform:scale(.98)}
  #gate-ab .entrar:disabled{cursor:default;opacity:.85}
  #gate-ab .local{font-family:Georgia,serif;font-size:14px;color:rgba(243,230,196,.6);background:none;border:0;text-decoration:underline;text-underline-offset:3px;cursor:pointer;padding:6px}
  #gate-ab .local:hover{color:#f3e6c4}
  #gate-ab .erro{min-height:1.2em;font-family:Georgia,serif;font-size:14px;color:#f0a39b;text-align:center;max-width:460px}
  #gate-ab .dica{position:absolute;left:0;right:0;bottom:3vh;text-align:center;font-size:12px;letter-spacing:.25em;text-transform:uppercase;color:rgba(243,230,196,.45);opacity:0;transition:opacity .6s;pointer-events:none}
  #gate-ab .dica.on{opacity:1}`;
  const GOOGLE = '<svg width="20" height="20" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>';

  let raiz = null, cv = null, cx = null, laco = 0, fimCb = null;
  let W = 0, H = 0, M = 0, DPR = 1;
  const reduzir = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const rnd = (a, b) => a + Math.random() * (b - a);
  const CY = .54;

  // ---------- d20 ----------
  const PHI = (1 + Math.sqrt(5)) / 2;
  const V = [[0,1,PHI],[0,1,-PHI],[0,-1,PHI],[0,-1,-PHI],[1,PHI,0],[1,-PHI,0],[-1,PHI,0],[-1,-PHI,0],[PHI,0,1],[PHI,0,-1],[-PHI,0,1],[-PHI,0,-1]];
  const dist = (a, b) => Math.hypot(a[0]-b[0], a[1]-b[1], a[2]-b[2]);
  const adj = (i, j) => Math.abs(dist(V[i], V[j]) - 2) < 1e-6;
  const FACES = [];
  for (let i = 0; i < 12; i++) for (let j = i + 1; j < 12; j++) for (let k = j + 1; k < 12; k++)
    if (adj(i, j) && adj(j, k) && adj(i, k)) FACES.push({ v: [i, j, k] });
  FACES.forEach((f) => { const c = [0, 1, 2].map((a) => (V[f.v[0]][a] + V[f.v[1]][a] + V[f.v[2]][a]) / 3); const n = Math.hypot(...c); f.c = c.map((a) => a / n); });
  { let n = 1; FACES.forEach((f) => { if (f.num) return; const op = FACES.find((g) => g !== f && Math.abs(g.c[0] + f.c[0]) + Math.abs(g.c[1] + f.c[1]) + Math.abs(g.c[2] + f.c[2]) < 1e-6); f.num = n; op.num = 21 - n; n++; }); }
  const FACE20 = FACES.find((f) => f.num === 20);
  const qmul = (a, b) => [a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3], a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2], a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1], a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]];
  const qeixo = (e, ang) => { const n = Math.hypot(...e) || 1, s = Math.sin(ang / 2); return [Math.cos(ang / 2), e[0]/n*s, e[1]/n*s, e[2]/n*s]; };
  const qnorm = (q) => { const n = Math.hypot(...q); return q.map((a) => a / n); };
  const qrot = (q, v) => { const p = qmul(qmul(q, [0, ...v]), [q[0], -q[1], -q[2], -q[3]]); return [p[1], p[2], p[3]]; };
  function qslerp(a, b, t) {
    let d = a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3];
    if (d < 0) { b = b.map((x) => -x); d = -d; }
    if (d > .9995) return qnorm(a.map((x, i) => x + (b[i] - x) * t));
    const th = Math.acos(d), s = Math.sin(th);
    return a.map((x, i) => x * Math.sin((1 - t) * th) / s + b[i] * Math.sin(t * th) / s);
  }

  // ---------- estado ----------
  let qDado = qeixo([1, .4, .2], .7), estado = "parado", tEstado = 0, giro = null, qAlvo = null, brilho = 0, dadoY = 0, dadoZ = 0;
  let escuro = 1, escuroAlvo = 1, tocando = false, T = 0, ultimo = 0;
  const DUR_ROLAGEM = 1.9;
  const QUIQUES = [[.44, .13], [.3, .055], [.2, .022], [.14, .009]];
  const RUNAS = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ".split("");
  const acesa = new Array(RUNAS.length).fill(-99);
  let proximaRuna = 0, relogioRuna = 0, estrelas = [], explosao = [];
  const faiscas = Array.from({ length: 90 }, () => ({ a: rnd(0, 6.3), r: rnd(.55, 1.5), v: rnd(.08, .28) * (Math.random() < .5 ? 1 : -1), s: rnd(.6, 1.8), x: 0, y: 0, vx: 0, vy: 0 }));
  const mouse = { x: 0, y: 0, sx: 0, sy: 0, px: -9999, py: -9999, ativo: false };
  const mudar = (e) => { estado = e; tEstado = 0; };

  function redimensionar() {
    if (!cv) return;
    DPR = Math.min(devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; M = Math.min(W, H);
    cv.width = W * DPR; cv.height = H * DPR; cx.setTransform(DPR, 0, 0, DPR, 0, 0);
    estrelas = Array.from({ length: Math.round(W * H / 5000) }, () => ({ x: rnd(-40, W + 40), y: rnd(-40, H + 40), r: rnd(.3, 1.4), p: rnd(0, 6.3) }));
  }
  const aoMover = (e) => { mouse.x = (e.clientX / W) * 2 - 1; mouse.y = (e.clientY / H) * 2 - 1; mouse.px = e.clientX; mouse.py = e.clientY; mouse.ativo = true; };
  const aoClicar = (e) => { if (tocando && estado !== "saindo" && !e.target.closest("button")) sair(); };
  const aoTecla = (e) => { if (tocando && e.key === "Escape" && estado !== "saindo") sair(); };

  // ---------- desenho ----------
  function fundo(t, ox, oy) {
    const g = cx.createRadialGradient(W / 2, H * .55, 0, W / 2, H * .55, Math.max(W, H) * .75);
    g.addColorStop(0, "#22134a"); g.addColorStop(.5, "#0e0824"); g.addColorStop(1, "#030208");
    cx.fillStyle = g; cx.fillRect(0, 0, W, H);
    [[.2, .25, "80,40,160", .5], [.82, .7, "40,60,160", .4], [.6, .15, "140,50,120", .25]].forEach(([fx, fy, cor, a], i) => {
      const x = W * fx + ox * (10 + i * 4) + Math.sin(t * .05 + i) * 20, y = H * fy + oy * 8, r = M * (.45 + i * .1);
      const n = cx.createRadialGradient(x, y, 0, x, y, r); n.addColorStop(0, `rgba(${cor},${a * .35})`); n.addColorStop(1, `rgba(${cor},0)`);
      cx.fillStyle = n; cx.fillRect(0, 0, W, H);
    });
    estrelas.forEach((s) => { cx.fillStyle = `rgba(255,248,230,${.25 + .6 * Math.sin(t * 1.3 + s.p) ** 2})`; cx.beginPath(); cx.arc(s.x - ox * 6, s.y - oy * 6, s.r, 0, 7); cx.fill(); });
  }
  function lua(ox, oy) {
    const x = W * .87 - ox * 12, y = H * .17 - oy * 10, r = M * .07;
    const g = cx.createRadialGradient(x, y, r * .8, x, y, r * 4); g.addColorStop(0, "rgba(230,210,255,.22)"); g.addColorStop(1, "rgba(230,210,255,0)");
    cx.fillStyle = g; cx.fillRect(0, 0, W, H);
    cx.fillStyle = "#e9e0f5"; cx.beginPath(); cx.arc(x, y, r, 0, 7); cx.fill();
    cx.fillStyle = "rgba(160,140,190,.25)"; [[-.3, -.2, .22], [.25, .15, .16], [-.05, .35, .12]].forEach(([a, b, c]) => { cx.beginPath(); cx.arc(x + a * r, y + b * r, c * r, 0, 7); cx.fill(); });
  }
  // o portal: anel de runas acendendo em sequência
  function portal(t, ox, oy) {
    const x0 = W / 2 + ox * 10, y0 = H * CY + oy * 8, R = M * .28, b = brilho;
    const glow = cx.createRadialGradient(x0, y0, R * .55, x0, y0, R * 1.35);
    glow.addColorStop(0, `rgba(150,100,255,${.10 + .2 * b})`); glow.addColorStop(.6, `rgba(255,190,110,${.04 + .18 * b})`); glow.addColorStop(1, "rgba(150,100,255,0)");
    cx.fillStyle = glow; cx.beginPath(); cx.arc(x0, y0, R * 1.35, 0, 7); cx.fill();
    cx.save(); cx.translate(x0, y0); cx.rotate(-t * .07);
    const Rr = R * .86, bb = 1 + b * 1.5, aro = Rr + M * .04;
    cx.lineWidth = 1; cx.strokeStyle = `rgba(190,160,255,${.3 * bb})`;
    cx.beginPath(); cx.arc(0, 0, aro, 0, 7); cx.stroke(); cx.beginPath(); cx.arc(0, 0, Rr - M * .04, 0, 7); cx.stroke();
    for (let i = 0; i < 72; i++) { cx.save(); cx.rotate(i / 72 * 6.283); cx.beginPath(); cx.moveTo(0, -aro); cx.lineTo(0, -aro - (i % 6 ? 4 : 10)); cx.stroke(); cx.restore(); }
    cx.font = `${Math.round(M * .042)}px serif`; cx.textAlign = "center"; cx.textBaseline = "middle";
    RUNAS.forEach((ch, i) => {
      const luz = b > 0 ? 1 : Math.max(0, 1 - (t - acesa[i]) / 2.6);
      cx.save(); cx.rotate(i / RUNAS.length * 6.283); cx.translate(0, -Rr);
      cx.shadowColor = "rgba(255,200,110,1)"; cx.shadowBlur = 18 * luz;
      cx.fillStyle = luz > .02 ? `rgba(${200 + 55 * luz},${170 + 45 * luz},${255 - 140 * luz},${.4 + .6 * luz})` : "rgba(200,175,255,.38)";
      cx.fillText(ch, 0, 0); cx.restore();
    });
    cx.restore();
  }
  function dado(t, ox, oy) {
    const x0 = W / 2 + ox * 18, y0 = H * CY + oy * 14 + dadoY;
    const escala = estado === "rolando" ? 1 + .2 * Math.min(1, tEstado * 3) + dadoZ * 1.6 : estado === "parado" ? 1 : 1.2;
    const R = M * .115 * escala, F = 7;
    const P = V.map((v) => { const r = qrot(qDado, v); const k = F / (F + r[2]); return [x0 + r[0] * R / 1.9 * k, y0 + r[1] * R / 1.9 * k, r[2]]; });
    const lista = FACES.map((f) => ({ f, n: qrot(qDado, f.c), z: (P[f.v[0]][2] + P[f.v[1]][2] + P[f.v[2]][2]) / 3 })).sort((a, b) => b.z - a.z);
    const halo = cx.createRadialGradient(x0, y0, 0, x0, y0, R * 2.4); halo.addColorStop(0, `rgba(255,200,120,${.18 + .05 * Math.sin(t * 2) + brilho * .5})`); halo.addColorStop(1, "rgba(255,200,120,0)");
    cx.fillStyle = halo; cx.fillRect(x0 - R * 3, y0 - R * 3, R * 6, R * 6);
    lista.forEach(({ f, n }) => {
      const frente = -n[2]; const [a, b, c] = f.v.map((i) => P[i]);
      cx.beginPath(); cx.moveTo(a[0], a[1]); cx.lineTo(b[0], b[1]); cx.lineTo(c[0], c[1]); cx.closePath();
      const l = Math.max(0, frente), destaque = brilho > 0 && f === FACE20 ? brilho : 0;
      cx.fillStyle = frente > 0 ? `rgba(${50 + 80 * l + 150 * destaque},${25 + 40 * l + 120 * destaque},${95 + 70 * l - 70 * destaque},.82)` : "rgba(20,10,45,.5)";
      cx.fill();
      cx.strokeStyle = `rgba(255,215,140,${frente > 0 ? .55 + .4 * l : .18})`; cx.lineWidth = frente > 0 ? 1.4 : .8; cx.stroke();
      if (frente > .3) {
        const mx = (a[0] + b[0] + c[0]) / 3, my = (a[1] + b[1] + c[1]) / 3;
        cx.font = `700 ${Math.round(R * .3 * (.55 + .45 * l))}px Cinzel, Georgia, serif`; cx.textAlign = "center"; cx.textBaseline = "middle";
        cx.shadowColor = "rgba(255,190,90,.9)"; cx.shadowBlur = destaque ? 20 : 6;
        cx.fillStyle = `rgba(255,${225 + 30 * destaque},${170 + 60 * destaque},${(frente - .3) / .7})`; cx.fillText(f.num, mx, my + R * .02);
        cx.shadowBlur = 0;
      }
    });
  }
  function particulas(dt, t) {
    const x0 = W / 2, y0 = H * CY;
    cx.globalCompositeOperation = "lighter";
    faiscas.forEach((p) => {
      p.a += p.v * dt;
      const alvoX = x0 + Math.cos(p.a) * M * .42 * p.r, alvoY = y0 + Math.sin(p.a) * M * .19 * p.r;
      if (!p.x) { p.x = alvoX; p.y = alvoY; }
      let fx = (alvoX - p.x) * 2.2, fy = (alvoY - p.y) * 2.2;
      if (mouse.ativo) { const dx = mouse.px - p.x, dy = mouse.py - p.y, d = Math.hypot(dx, dy) || 1; if (d < M * .3) { const k = (1 - d / (M * .3)) * 900; fx += dx / d * k; fy += dy / d * k; } }
      p.vx = (p.vx + fx * dt) * .9; p.vy = (p.vy + fy * dt) * .9; p.x += p.vx * dt; p.y += p.vy * dt;
      cx.fillStyle = `rgba(210,180,255,${.45 + .35 * Math.sin(t * 3 + p.a)})`; cx.beginPath(); cx.arc(p.x, p.y, p.s, 0, 7); cx.fill();
    });
    explosao = explosao.filter((e) => (e.l -= dt) > 0);
    explosao.forEach((e) => { e.x += e.vx * dt; e.y += e.vy * dt; e.vx *= .97; e.vy *= .97; cx.fillStyle = `rgba(255,${190 + Math.random() * 50},110,${e.l / e.l0})`; cx.beginPath(); cx.arc(e.x, e.y, e.s * (e.l / e.l0 + .3), 0, 7); cx.fill(); });
    cx.globalCompositeOperation = "source-over";
  }
  function vinheta() {
    const v = cx.createRadialGradient(W / 2, H / 2, M * .35, W / 2, H / 2, Math.max(W, H) * .75);
    v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,.7)"); cx.fillStyle = v; cx.fillRect(0, 0, W, H);
    if (estado === "vinte" && tEstado < .7) { cx.fillStyle = `rgba(255,230,170,${.55 * (1 - tEstado / .7)})`; cx.fillRect(0, 0, W, H); }
  }

  // ---------- rolagem planejada até o 20 ----------
  function rolar() {
    if (estado !== "parado") return;
    const c = qrot(qDado, FACE20.c), alvo = [0, 0, -1];
    let eixoA = [c[1] * alvo[2] - c[2] * alvo[1], c[2] * alvo[0] - c[0] * alvo[2], c[0] * alvo[1] - c[1] * alvo[0]];
    if (Math.hypot(...eixoA) < 1e-4) eixoA = [1, 0, 0];
    const angA = Math.acos(Math.max(-1, Math.min(1, c[0] * alvo[0] + c[1] * alvo[1] + c[2] * alvo[2])));
    qAlvo = qnorm(qmul(qeixo([0, 0, 1], rnd(-.5, .5)), qmul(qeixo(eixoA, angA), qDado)));
    giro = { eixo: [1, rnd(-.35, .35), rnd(-.25, .25)], voltas: Math.PI * 2 * (Math.random() < .5 ? 3 : 4), q0: qDado };
    mudar("rolando");
  }

  function quadro(agora) {
    if (!raiz) return;
    const dt = Math.min(.05, (agora - ultimo) / 1000 || 0); ultimo = agora; T += dt; tEstado += dt;
    mouse.sx += (mouse.x - mouse.sx) * .05; mouse.sy += (mouse.y - mouse.sy) * .05;
    const ox = mouse.sx, oy = mouse.sy;
    relogioRuna += dt; if (relogioRuna > .16) { relogioRuna = 0; acesa[proximaRuna] = T; proximaRuna = (proximaRuna + 1) % RUNAS.length; }

    if (estado === "parado") qDado = qnorm(qmul(qeixo([.35, 1, .15], dt * .45), qDado));
    else if (estado === "rolando") {
      const p = Math.min(1, tEstado / DUR_ROLAGEM), e = 1 - Math.pow(1 - p, 3.2);
      qDado = qnorm(qmul(qeixo(giro.eixo, giro.voltas * (1 - e)), qslerp(giro.q0, qAlvo, e)));
      let tq = tEstado, alt = 0;
      for (const [d, h] of QUIQUES) { if (tq < d) { const u = tq / d; alt = 4 * h * u * (1 - u); break; } tq -= d; }
      dadoY = -alt * M; dadoZ = alt;
      if (p >= 1) { qDado = qAlvo; dadoY = 0; dadoZ = 0; giro.balanco = [rnd(-1, 1), rnd(-1, 1), rnd(-.3, .3)]; mudar("assentando"); }
    } else if (estado === "assentando") {
      qDado = qnorm(qmul(qeixo(giro.balanco, .14 * Math.exp(-tEstado * 7) * Math.sin(tEstado * 24)), qAlvo));
      if (tEstado >= .45) {
        qDado = qAlvo; mudar("vinte"); brilho = 1;
        for (let i = 0; i < 160; i++) { const a = rnd(0, 6.3), v = rnd(80, 520), l = rnd(.6, 1.6); explosao.push({ x: W / 2, y: H * CY, vx: Math.cos(a) * v, vy: Math.sin(a) * v, s: rnd(1, 2.6), l, l0: l }); }
      }
    } else if (estado === "vinte") {
      brilho = Math.max(.35, 1 - tEstado * .5);
      if (tEstado > 1.25) sair();
    }

    escuro += (escuroAlvo - escuro) * Math.min(1, dt * 2.2);
    fundo(T, ox, oy); lua(ox, oy); portal(T, ox, oy); particulas(dt, T); dado(T, ox, oy);
    if (escuro > .01) { cx.fillStyle = `rgba(6,3,14,${.5 * escuro})`; cx.fillRect(0, 0, W, H); }
    vinheta();
    laco = requestAnimationFrame(quadro);
  }

  // ---------- entrada e saída ----------
  function montar() {
    if (raiz) return;
    if (!document.getElementById("gate-ab-css")) { const st = document.createElement("style"); st.id = "gate-ab-css"; st.textContent = CSS; document.head.appendChild(st); }
    if (!document.querySelector('link[href*="family=Cinzel"]')) { const l = document.createElement("link"); l.rel = "stylesheet"; l.href = "https://fonts.googleapis.com/css2?family=Cinzel:wght@500;700;900&display=swap"; document.head.appendChild(l); }
    raiz = document.createElement("div"); raiz.id = "gate-ab"; raiz.setAttribute("role", "dialog"); raiz.setAttribute("aria-label", "Entrada do THE GATE");
    raiz.innerHTML = '<canvas aria-hidden="true"></canvas>' +
      '<div class="t"><h1>THE GATE</h1><p>Open the Gate. Enter Your Story.</p></div>' +
      '<div class="a" hidden><button class="entrar" type="button">' + GOOGLE + '<span>Entrar com Google</span></button>' +
      '<div class="erro" role="alert"></div><button class="local" type="button">Continuar sem entrar</button></div>' +
      '<div class="dica">Clique para pular</div>';
    document.body.appendChild(raiz);
    cv = raiz.querySelector("canvas"); cx = cv.getContext("2d");
    redimensionar();
    addEventListener("resize", redimensionar); addEventListener("pointermove", aoMover);
    raiz.addEventListener("pointerdown", aoClicar); addEventListener("keydown", aoTecla);
    ultimo = performance.now(); laco = requestAnimationFrame(quadro);
  }

  function login({ entrar, local }) {
    montar();
    const a = raiz.querySelector(".a"), btn = a.querySelector(".entrar"), txt = btn.querySelector("span");
    a.hidden = false; a.classList.remove("saiu"); escuroAlvo = 1;
    btn.onclick = () => {
      if (btn.disabled) return;
      btn.disabled = true; txt.textContent = "Entrando…"; erro("");
      Promise.resolve().then(entrar).catch(() => { btn.disabled = false; txt.textContent = "Entrar com Google"; });
    };
    a.querySelector(".local").onclick = () => { if (local) local(); };
    btn.focus({ preventScroll: true });
  }

  function erro(msg) { const el = raiz && raiz.querySelector(".erro"); if (el) el.textContent = msg || ""; }

  function tocar(fim) {
    montar(); fimCb = fim || null;
    const a = raiz.querySelector(".a"); a.classList.add("saiu");
    escuroAlvo = 0; tocando = true;
    if (reduzir) { sair(); return; }
    setTimeout(() => { if (raiz && estado === "parado") { raiz.querySelector(".dica").classList.add("on"); rolar(); } }, 650);
  }

  function sair() {
    if (!raiz || estado === "saindo") return;
    mudar("saindo");
    raiz.querySelector(".dica").classList.remove("on");
    fechar();
  }

  function fechar() {
    if (!raiz) { if (fimCb) { const f = fimCb; fimCb = null; f(); } return; }
    const el = raiz; raiz = null;
    el.classList.add("saindo");
    removeEventListener("resize", redimensionar); removeEventListener("pointermove", aoMover); removeEventListener("keydown", aoTecla);
    setTimeout(() => { cancelAnimationFrame(laco); el.remove(); }, 750);
    if (fimCb) { const f = fimCb; fimCb = null; f(); }
  }

  window.TheGateAbertura = { montar, login, erro, tocar, fechar };
})();
