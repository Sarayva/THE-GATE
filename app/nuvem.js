/* THE GATE — ponte com o Firebase.
 *
 * A ficha (index.html) conversa com o servidor por window.claude.use("db" | "user" | "room"),
 * a mesma interface que o claude.ai oferece. Fora do claude.ai, este arquivo cria essa interface
 * em cima do Firebase (login Google + Firestore), para o THE GATE funcionar sozinho no GitHub Pages.
 *
 * Só liga quando: não estamos no claude.ai (window.claude não existe) e firebase-config.js trouxe
 * a configuração do projeto. Sem isso, a ficha continua no modo local (salva no navegador).
 *
 * Coleções no Firestore:
 *   players/{uid}    fichas de cada jogador ({ chars, order, v })
 *   perfis/{uid}     nome de quem entrou (para o painel do mestre)
 *   config/mestres   { uids: [...] } — quem é mestre (editado só pelo console do Firebase)
 *   rolagens/{id}    rolagens de dados, para a mesa ver ao vivo
 */
(function () {
  "use strict";
  const cfg = window.THE_GATE_FIREBASE;
  if (window.claude || !cfg || !cfg.apiKey) return;

  const BASE = "https://www.gstatic.com/firebasejs/10.12.2/";
  let pronto = null;
  window.THE_GATE_NUVEM = true;   // avisa a ficha que a abertura e o login ficam por conta daqui
  // o cenário entra já, escurecido, enquanto o Firebase carrega (sem piscar a ficha por baixo)
  if (window.TheGateAbertura) window.TheGateAbertura.montar();

  // ---------- tela de login ----------
  function telaLogin(entrar, erro) {
    let el = document.getElementById("gate-login");
    if (!el) {
      el = document.createElement("div");
      el.id = "gate-login";
      el.setAttribute("role", "dialog");
      el.setAttribute("aria-label", "Entrar no THE GATE");
      el.style.cssText = "position:fixed;inset:0;z-index:90;display:grid;place-items:center;background:#0d0b14;color:#ebe7dd;font-family:'Alegreya Sans',system-ui,sans-serif;padding:16px";
      el.innerHTML =
        '<div style="max-width:420px;width:100%;display:flex;flex-direction:column;gap:14px;text-align:center">' +
        '<div style="font-family:\'Alegreya SC\',Georgia,serif;font-size:2.4rem;letter-spacing:.14em;color:#d6a24a">THE GATE</div>' +
        '<div style="opacity:.75">Entre com sua conta Google para abrir suas fichas e jogar com a mesa.</div>' +
        '<button id="gate-entrar" type="button" style="font:inherit;font-weight:700;font-size:1.05rem;padding:12px 18px;border-radius:8px;border:1px solid #d6a24a;background:#d6a24a;color:#1b1405;cursor:pointer">Entrar com Google</button>' +
        '<div id="gate-erro" role="alert" style="color:#e46d64;min-height:1.2em;font-size:.9rem"></div>' +
        '<div style="opacity:.55;font-size:.85rem">Sem entrar, a ficha funciona só neste navegador.</div>' +
        '<button id="gate-local" type="button" style="font:inherit;background:none;border:0;color:#a3a2ad;text-decoration:underline;cursor:pointer">Continuar sem entrar</button>' +
        "</div>";
      document.body.appendChild(el);
    }
    el.querySelector("#gate-erro").textContent = erro || "";
    el.querySelector("#gate-entrar").onclick = entrar;
    return el;
  }

  const MSG_ERRO = (e) => e && e.code === "auth/popup-blocked" ? "O navegador bloqueou a janela de login. Libere pop-ups para este site e tente de novo."
    : e && e.code === "auth/unauthorized-domain" ? "Este endereço ainda não está liberado no Firebase (Authentication › Domínios autorizados)."
    : e && (e.code === "auth/popup-closed-by-user" || e.code === "auth/cancelled-popup-request") ? "" : "Não consegui entrar agora. Tente de novo.";
  const jaViu = () => { try { return sessionStorage.getItem("gate.abertura") === "1"; } catch (e) { return false; } };
  const marcarVisto = () => { try { sessionStorage.setItem("gate.abertura", "1"); } catch (e) {} };

  // Login pela abertura do THE GATE (abertura.js): o portal escurecido com "Entrar com Google".
  // Ao entrar, o d20 rola sozinho e a abertura some. Quem já está logado vê a animação uma vez por visita.
  function esperarLoginAbertura(auth, A, AB) {
    return new Promise((resolve, reject) => {
      let pediuLogin = false;
      const parar = A.onAuthStateChanged(auth, (u) => {
        if (u) {
          parar();
          if (pediuLogin || !jaViu()) AB.tocar(marcarVisto); else AB.fechar();
          resolve(u); return;
        }
        pediuLogin = true;
        AB.login({
          entrar: () => A.signInWithPopup(auth, new A.GoogleAuthProvider()).catch((e) => { AB.erro(MSG_ERRO(e)); throw e; }),
          local: () => { parar(); AB.tocar(marcarVisto); reject(new Error("local")); },
        });
      });
    });
  }

  function esperarLogin(auth, A) {
    if (window.TheGateAbertura) return esperarLoginAbertura(auth, A, window.TheGateAbertura);
    return new Promise((resolve, reject) => {
      const parar = A.onAuthStateChanged(auth, (u) => {
        if (u) { parar(); document.getElementById("gate-login")?.remove(); resolve(u); return; }
        const el = telaLogin(async () => {
          try { await A.signInWithPopup(auth, new A.GoogleAuthProvider()); }
          catch (e) {
            const msg = e && e.code === "auth/popup-blocked" ? "O navegador bloqueou a janela de login. Libere pop-ups para este site e tente de novo."
              : e && e.code === "auth/unauthorized-domain" ? "Este endereço ainda não está liberado no Firebase (Authentication › Domínios autorizados)."
              : e && e.code === "auth/popup-closed-by-user" ? "" : "Não consegui entrar agora. Tente de novo.";
            el.querySelector("#gate-erro").textContent = msg;
          }
        });
        el.querySelector("#gate-local").onclick = () => { parar(); el.remove(); reject(new Error("local")); };
      });
    });
  }

  function carregar() {
    if (pronto) return pronto;
    pronto = (async () => {
      const [APP, A, F] = await Promise.all([import(BASE + "firebase-app.js"), import(BASE + "firebase-auth.js"), import(BASE + "firebase-firestore.js")]);
      const app = APP.initializeApp(cfg);
      const auth = A.getAuth(app);
      const db = F.getFirestore(app);
      const u = await esperarLogin(auth, A);
      F.setDoc(F.doc(db, "perfis", u.uid), { nome: u.displayName || "", atualizado: Date.now() }, { merge: true }).catch(() => {});
      let mestre = false, dono = false;
      try {
        const s = await F.getDoc(F.doc(db, "config", "mestres"));
        if (s.exists()) { mestre = (s.data().uids || []).includes(u.uid); dono = s.data().dono === u.uid; }
      } catch (e) {}
      return { A, F, auth, db, u, mestre, dono };
    })();
    return pronto;
  }

  // ---------- tradução de erros e documentos ----------
  const erroDe = (e) => ({ code: e && e.code === "permission-denied" ? "invalid_argument" : "unavailable", message: (e && e.message) || "" });
  const doc = (s) => ({ id: s.id, exists: s.exists(), data: () => s.data(), metadata: s.metadata });
  const partes = (p) => String(p).split("/").filter(Boolean);

  function fazerDb(c) {
    const { F, db } = c;
    return {
      doc(path) {
        const ref = F.doc(db, ...partes(path));
        return {
          get: async () => doc(await F.getDoc(ref)),
          set: (data) => F.setDoc(ref, data).catch((e) => { throw erroDe(e); }),
          update: (data) => F.updateDoc(ref, data).catch((e) => { throw erroDe(e); }),
          delete: () => F.deleteDoc(ref).catch((e) => { throw erroDe(e); }),
          onSnapshot: (next, err) => F.onSnapshot(ref, (s) => next(doc(s)), (e) => err && err(erroDe(e))),
        };
      },
      collection(path) {
        const ref = F.collection(db, ...partes(path));
        return {
          onSnapshot: (next, err) => F.onSnapshot(ref, (s) => next({ docs: s.docs.map(doc), size: s.size, empty: s.empty, metadata: s.metadata }), (e) => err && err(erroDe(e))),
        };
      },
    };
  }

  function fazerUser(c) {
    const { F, db, u, mestre, dono, A, auth } = c;
    const cache = {};
    const refMestres = F.doc(db, "config", "mestres");
    return {
      nuvem: true,
      dono,
      email: u.email || "",
      // Mestres da mesa (só o dono altera; as regras do Firestore garantem isso no servidor)
      async pessoas() {
        const s = await F.getDocs(F.collection(db, "perfis"));
        return s.docs.map((d) => ({ id: d.id, nome: (d.data() && d.data().nome) || "" }));
      },
      async mestres() { const s = await F.getDoc(refMestres); return s.exists() ? (s.data().uids || []) : []; },
      async definirMestres(uids) { await F.updateDoc(refMestres, { uids }).catch((e) => { throw erroDe(e); }); },
      id: async () => u.uid,
      isOwner: async () => mestre,
      canEdit: async () => mestre,
      can: async () => true,
      me: async () => ({ id: u.uid, name: u.displayName || "", email: u.email || null, isOwner: mestre, canEdit: mestre }),
      async profiles(ids) {
        const lista = [...new Set([].concat(ids || []))], out = {};
        await Promise.all(lista.map(async (id) => {
          if (!cache[id]) {
            try { const s = await F.getDoc(F.doc(db, "perfis", id)); cache[id] = { id, name: (s.exists() && s.data().nome) || "" }; }
            catch (e) { cache[id] = { id, name: "" }; }
          }
          out[id] = cache[id];
        }));
        return out;
      },
      sair: () => A.signOut(auth),
    };
  }

  function fazerRoom(c) {
    const { F, db, u } = c;
    const col = F.collection(db, "rolagens"), meus = new Set();
    return {
      async emit(topic, data) {
        const ref = F.doc(col); meus.add(ref.id);
        await F.setDoc(ref, { ...(data || {}), topic, by: u.uid, em: F.serverTimestamp() });
      },
      // só as rolagens novas: a primeira leitura (o último minuto) é ignorada
      on(topic, handler, onErr) {
        const q = F.query(col, F.where("em", ">", F.Timestamp.fromMillis(Date.now() - 60000)));
        let primeira = true;
        return F.onSnapshot(q, (s) => {
          if (primeira) { primeira = false; return; }
          s.docChanges().forEach((ch) => {
            if (ch.type !== "added") return;
            const d = ch.doc.data();
            if (d.topic !== topic) return;
            const { topic: _t, by, em, ...dados } = d;
            handler({ topic, data: dados, by, sameTab: meus.has(ch.doc.id), isMe: by === u.uid, kind: "viewer", guest: false });
          });
        }, (e) => onErr && onErr(erroDe(e)));
      },
    };
  }

  window.claude = {
    async use(nome) {
      let c;
      try { c = await carregar(); }
      catch (e) {   // sem login ou sem rede: modo local (e a abertura não pode ficar presa na tela)
        if (e && e.message !== "local" && window.TheGateAbertura) window.TheGateAbertura.tocar(marcarVisto);
        return null;
      }
      if (nome === "db") return fazerDb(c);
      if (nome === "user") return fazerUser(c);
      if (nome === "room") return fazerRoom(c);
      return null;
    },
  };
})();
