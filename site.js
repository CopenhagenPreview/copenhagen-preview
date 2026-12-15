/* Copenhagen Preview: henter indhold fra content/*.json (redigeres i Pages CMS) og bygger siderne. */
(function () {
  var FILER = ["indstillinger", "billetter", "nyheder-oversigt", "sessions", "program", "sponsorer", "om", "billetinfo"];

  /* Sprog: de engelske sider ligger i /en/ og har <html lang="en" data-base="../">.
     Indholdet hentes fra de samme filer; hvert tekstfelt kan have et engelsk søskendefelt
     med "En" til sidst (fx titel / titelEn). Er det engelske felt tomt, bruges det danske. */
  var EN = document.documentElement.lang === "en";
  var BASE = document.documentElement.getAttribute("data-base") || "";
  var t = function (da, en) { return EN ? en : da; };
  var ORD = {
    "Dagens vært": "Your host", "Sessionvært": "Session host", "Speaker": "Speaker", "Moderator": "Moderator",
    "Session": "Session", "Keynote": "Keynote", "Debat": "Debate", "Workshop": "Workshop", "Tema": "Theme",
    "Åbning": "Opening", "Velkomst": "Welcome", "Afslutning": "Closing", "Pause": "Break", "Netværk": "Networking",
    "Oplægsholder": "Speaker", "Oplægsholdere": "Speakers", "Taler": "Speaker", "Talere": "Speakers", "Vært": "Host",
    "pr. person": "per person", "under 30 år": "under 30",
    "Nyhed": "News", "Tema": "Theme", "Program": "Programme", "Billetter": "Tickets", "Partnere": "Partners", "Ny taler": "New speaker"
  };
  var ord = function (s) { return EN && ORD[s] ? ORD[s] : s; };
  var udfyldt = function (v) {
    if (Array.isArray(v)) return v.some(function (x) { return typeof x === "string" ? x.trim() !== "" : x != null; });
    return typeof v === "string" ? v.trim() !== "" : v != null;
  };
  var lokaliser = function (x) {
    if (Array.isArray(x)) { x.forEach(lokaliser); return x; }
    if (x && typeof x === "object") {
      Object.keys(x).forEach(function (k) {
        if (/.En$/.test(k)) { if (udfyldt(x[k])) x[k.slice(0, -2)] = x[k]; }
        else lokaliser(x[k]);
      });
    }
    return x;
  };

  var $ = function (id) { return document.getElementById(id); };
  var esc = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  };
  /* Billedstier fra Pages CMS starter med "/". Gør dem relative, så de virker overalt. */
  var src = function (p) { p = String(p || ""); return /^(https?:)?\/\//.test(p) ? p : BASE + p.replace(/^\//, ""); };
  var kr = function (n) { return EN ? "DKK " + Number(n).toLocaleString("en-GB") : Number(n).toLocaleString("da-DK").replace(/,/g, ".") + " kr."; };
  var initials = function (name) {
    var w = String(name || "").split(/\s+/).filter(Boolean);
    return w.length > 1 ? w[0][0] + w[w.length - 1][0] : (w[0] || "").slice(0, 2);
  };
  var paras = function (arr) { return (arr || []).filter(Boolean).map(function (p) { return "<p>" + esc(p) + "</p>"; }).join(""); };
  var set = function (id, html) { var el = $(id); if (el) el.innerHTML = html; };
  var list = function (x) { return Array.isArray(x) ? x : []; };

  var hent = function (navn) {
    return fetch(BASE + "content/" + navn + ".json", { cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error(navn + ": " + r.status); return r.json(); })
      .catch(function (e) { console.error("Kunne ikke hente content/" + navn + ".json", e); return null; });
  };

  /* Burgermenu på mobil */
  (function () {
    var header = document.querySelector(".site-header"), knap = header && header.querySelector(".menu-knap");
    if (!knap) return;
    var saet = function (aaben) {
      header.classList.toggle("menu-aaben", aaben);
      knap.setAttribute("aria-expanded", aaben ? "true" : "false");
      knap.setAttribute("aria-label", aaben ? t("Luk menu", "Close menu") : t("Åbn menu", "Open menu"));
    };
    knap.addEventListener("click", function () { saet(!header.classList.contains("menu-aaben")); });
    header.querySelector(".mainnav").addEventListener("click", function (e) { if (e.target.closest("a")) saet(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && header.classList.contains("menu-aaben")) { saet(false); knap.focus(); } });
  })();

  /* Interne links er uden .html (fx "program"), hvilket GitHub Pages forstår.
     Hvor siden vises med .html i adressen eller i Claude-previewet, tilføjes .html ved klik. */
  if (/\.html$/.test(location.pathname) || /claude/.test(location.hostname)) {
    document.addEventListener("click", function (e) {
      var a = e.target.closest && e.target.closest("a[href]"); if (!a) return;
      var m = /^((?:\.\.\/|\.\/)*)([a-z0-9æøå\/-]*)(#.*)?$/.exec(a.getAttribute("href"));
      if (!m || (!m[1] && !m[2])) return;
      var sti = m[2];
      sti = !sti || /\/$/.test(sti) ? sti + "index.html" : sti + ".html";
      a.setAttribute("href", m[1].replace(/^\.\/$/, "") + sti + (m[3] || ""));
    }, true);
  }

  Promise.all(FILER.map(hent)).then(function (res) {
    var C = {};
    FILER.forEach(function (n, i) { C[n] = EN ? lokaliser(res[i]) : res[i]; });
    render(C);
  });

  function render(C) {
    var S = C.indstillinger || {};
    var billetter = list(C.billetter), nyheder = list(C["nyheder-oversigt"]), sessions = list(C.sessions).filter(function (x) { return !x.skjult; }),
        program = list(C.program), sponsorer = list(C.sponsorer), om = C.om || {}, info = C.billetinfo || {};
    var tel = function () { return "tel:+45" + String(S.kontaktTelefon || "").replace(/\s/g, ""); };

    /* Logo fra Indstillinger */
    /* Logoet skæres til, så gennemsigtig luft omkring det ikke gør headeren højere.
       Selve billedfilen ændres ikke; det sker kun i visningen. */
    var trimLogo = function (img) {
      var box = img.parentNode, W = img.naturalWidth, H = img.naturalHeight;
      try {
        var sk = Math.min(1, 800 / W), cw = Math.max(1, Math.round(W * sk)), ch = Math.max(1, Math.round(H * sk));
        var cv = document.createElement("canvas"); cv.width = cw; cv.height = ch;
        var cx = cv.getContext("2d"); cx.drawImage(img, 0, 0, cw, ch);
        var d = cx.getImageData(0, 0, cw, ch).data, x0 = cw, y0 = ch, x1 = -1, y1 = -1;
        for (var y = 0; y < ch; y++) for (var x = 0; x < cw; x++) {
          if (d[(y * cw + x) * 4 + 3] > 20) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
        }
        if (x1 >= x0 && y1 >= y0) {
          var l = x0 / sk, t = y0 / sk, vw = (x1 + 1) / sk - l, vh = (y1 + 1) / sk - t;
          box.style.aspectRatio = vw + " / " + vh;
          img.style.width = (W / vw * 100) + "%";
          img.style.marginLeft = (-l / vw * 100) + "%";
          img.style.marginTop = (-t / vw * 100) + "%";
        }
      } catch (e) { /* fx hvis billedet ikke kan læses: vis det uændret */ }
      img.classList.add("logo-klar");
    };
    document.querySelectorAll(".logo img").forEach(function (img) {
      var klar = function () { trimLogo(img); };
      img.addEventListener("load", klar);
      img.addEventListener("error", function () { img.classList.add("logo-klar"); });
      if (S.logo) { img.src = src(S.logo); if (S.navn) img.alt = S.navn; }
      else if (img.complete && img.naturalWidth) klar();
    });
    setTimeout(function () { document.querySelectorAll(".logo img").forEach(function (img) { img.classList.add("logo-klar"); }); }, 3000);

    /* Fælles felter */
    document.querySelectorAll("[data-konf]").forEach(function (el) {
      var key = el.getAttribute("data-konf");
      if (S[key] != null) el.textContent = S[key];
    });
    var temaEl = document.querySelector("[data-tema]");
    if (temaEl && S.tema) {
      var tt = esc(S.tema), f = esc(S.temaFremhaev || "");
      var at = f ? tt.lastIndexOf(f) : -1;
      temaEl.innerHTML = at >= 0 ? tt.slice(0, at) + "<em>" + f + "</em>" + tt.slice(at + f.length) : tt;
    }
    document.querySelectorAll("[data-tt]").forEach(function (a) { a.href = S.ticketTailorUrl; });
    document.querySelectorAll("[data-tt-admin]").forEach(function (a) { a.href = S.ticketTailorAdministrer; });
    document.querySelectorAll("[data-soster]").forEach(function (a) { a.href = S.sosterSite; });
    document.querySelectorAll("[data-nyhedsbrev]").forEach(function (a) { a.href = S.nyhedsbrevUrl; });
    document.querySelectorAll("[data-mail]").forEach(function (a) { a.href = "mailto:" + S.kontaktEmail; a.textContent = S.kontaktEmail; });
    document.querySelectorAll("[data-tel]").forEach(function (a) { a.href = tel(); a.textContent = S.kontaktTelefon; });

    /* Priser i forsidens faktaboks */
    if (billetter.length) {
      var hoved = billetter.filter(function (b) { return b.fremhaevet; })[0] || billetter[0];
      var andre = billetter.filter(function (b) { return b !== hoved && b.pris != null && b.pris !== ""; });
      set("pris-fakta", esc(kr(hoved.pris)) + "<small>" + andre.map(function (b) {
        return esc(b.navn) + " " + esc(kr(b.pris));
      }).join(" · ") + "</small>");
    }

    /* Billede under faktaboksen */
    var fb = $("fakta-billede");
    if (fb) {
      if (S.faktaBillede) {
        var bimg = '<img src="' + esc(src(S.faktaBillede)) + '" alt="' + esc(S.faktaBilledeAlt || "") + '">';
        fb.innerHTML = (S.faktaBilledeLink ? '<a href="' + esc(S.faktaBilledeLink) + '">' + bimg + "</a>" : bimg) +
          (S.faktaBilledeTekst ? '<figcaption class="mono">' + esc(S.faktaBilledeTekst) + "</figcaption>" : "");
        fb.hidden = false;
      } else { fb.hidden = true; fb.innerHTML = ""; }
    }

    /* Nyheder */
    if ($("news") && nyheder.length) {
      var MDR = EN ? ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
                   : ["januar", "februar", "marts", "april", "maj", "juni", "juli", "august", "september", "oktober", "november", "december"];
      var nDato = function (n) {
        if (n.datoTekst) return n.datoTekst;
        var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(n.dato || ""); if (!m) return "";
        return EN ? (+m[3]) + " " + MDR[+m[2] - 1] + " " + m[1] : (+m[3]) + ". " + MDR[+m[2] - 1] + " " + m[1];
      };
      /* Den nyeste nyhed vises stort med billede; de næste fire med overskrift og begyndelsen af teksten */
      var item = function (n, stor) {
        var url = "nyheder/" + encodeURIComponent(n.slug);
        var fokus = /^[\d.]+% [\d.]+%$/.test(n.billedeFokus || "") ? ' style="object-position:' + n.billedeFokus + '"' : "";
        return '<article class="news-item">' +
          (stor && n.billede ? '<a class="news-img" href="' + url + '" tabindex="-1" aria-hidden="true"><img src="' + esc(src(n.billede)) + '" alt=""' + fokus + "></a>" : "") +
          '<p class="mono news-meta"><time>' + esc(nDato(n)) + "</time> · <b>" + esc(ord(n.kategori || "Nyhed")) + "</b></p>" +
          '<h3><a href="' + url + '">' + esc(n.titel) + "</a></h3>" +
          (n.uddrag ? '<p class="uddrag">' + esc(n.uddrag) + "</p>" : "") +
          (stor ? '<p><a class="news-mere mono" href="' + url + '">' + t("Læs mere →", "Read more →") + "</a></p>" : "") +
          "</article>";
      };
      var vis = nyheder.slice(0, 5);
      set("news", '<div class="news-lead">' + item(vis[0], true) + "</div>" +
        '<div class="news-list">' + vis.slice(1).map(function (n) { return item(n, false); }).join("") + "</div>");
    }

    /* Kasser */
    var tones = ["wash", "ink", "signal"];
    var synlige = function (arr) { return list(arr).filter(function (x) { return !x.skjult; }); };
    var DATA = { sessions: sessions, program: program };
    var isBreak = function (p) { return p.type === "Pause" || p.type === "Netværk" || (p.type === "Afslutning" && !p.beskrivelse); };
    var phText = function (p) {
      if (p.maerke) return p.maerke;
      var who = String(p.talere || "").split(",")[0].split(" og ")[0].trim();
      if (!who || /annonceres|arrangørerne|panel/i.test(who)) return p.type;
      return initials(who);
    };
    var imgTag = function (path, fokus, hele, baggrund) {
      var st = [];
      if (fokus) st.push("object-position:" + fokus);
      if (hele) st.push("object-fit:contain", "background-color:" + (baggrund || "transparent"));
      return '<img src="' + esc(src(path)) + '" alt=""' + (st.length ? ' style="' + esc(st.join(";")) + '"' : "") + ">";
    };
    var imgHtml = function (p, i) {
      if (p.billede) return imgTag(p.billede, p.billedeFokus, p.billedeHele, p.billedeBaggrund);
      var ph = phText(p) || "";
      return '<div class="ph ph--' + tones[i % 3] + (ph.length > 4 ? " ph--word" : "") + '" aria-hidden="true"><span>' + esc(ph) + "</span></div>";
    };
    /* Lille sprogmærke ved siden af typen: slå "På engelsk" til i CMS'en, ellers står der dansk */
    var sprogTag = function (p) {
      if (!p || p.type === "Dagens vært" || /^(Pause|Netværk)$/.test(p.type)) return "";
      return '<span class="tag tag--sprog">' + (p.engelsk ? t("Engelsk", "English") : t("Dansk", "Danish")) + "</span>";
    };
    var tagHtml = function (v) { return '<span class="tag tag--' + esc(String(v || "").replace(/\s/g, "-")) + '">' + esc(ord(v)) + "</span>"; };
    var boxHtml = function (p, i, wide, kilde, idx) {
      return '<article class="box' + (wide ? " box--wide" : "") + '" data-src="' + kilde + '" data-idx="' + idx + '" data-tone="' + i + '">' +
        '<button type="button" class="box-open" aria-label="' + t("Læs mere om ", "Read more about ") + esc(p.titel) + '"></button>' +
        '<div class="box-img">' + imgHtml(p, i) + "</div>" +
        '<div class="box-body">' +
          '<p class="box-meta">' + tagHtml(p.type) + sprogTag(p) + "</p>" +
          "<h3>" + esc(p.titel) + "</h3>" +
          (p.beskrivelse ? "<p>" + esc(p.beskrivelse) + "</p>" : "") +
          (p.talere ? '<p class="box-who"><span class="mono">' + esc(ord(p.talereLabel) || t("Taler", "Speaker")) + "</span>" + esc(p.talere) + "</p>" : "") +
          '<span class="box-more">' + t("Læs mere +", "Read more +") + "</span>" +
        "</div></article>";
    };

    set("teaser", sessions.map(function (p, i) { return boxHtml(p, i, false, "sessions", i); }).join(""));
    var sNote = $("sessions-note"); if (sNote) sNote.textContent = S.sessionsNote || "";

    var pNote = $("program-note"); if (pNote) pNote.textContent = S.programNote || "";
    if ($("program-tom")) $("program-tom").hidden = !!S.visProgram;
    if ($("program-fuldt")) $("program-fuldt").hidden = !S.visProgram;
    if ($("schedule") && S.visProgram) {
      var n = 0;
      set("schedule", program.map(function (p, idx) {
        var time = '<div class="tl-time">' + esc(p.start) + (p.slut ? "<small>" + t("til ", "to ") + esc(p.slut) + "</small>" : "") + "</div>";
        if (isBreak(p)) {
          return '<div class="tl-row tl-row--break">' + time + '<div class="tl-break">' + tagHtml(p.type) + "<h3>" + esc(p.titel) + "</h3></div></div>";
        }
        return '<div class="tl-row">' + time + boxHtml(p, n++, true, "program", idx) + "</div>";
      }).join(""));
    }

    /* Popup: session og personer */
    var dlg = null, cur = null;
    var shell = function (imgPart, tag, body, actions) {
      return '<div class="modal-inner">' +
        '<div class="modal-img">' + imgPart + "</div>" +
        '<div class="modal-body">' +
          '<div class="modal-top"><div class="modal-top-left"><div class="modal-thumb" aria-hidden="true">' + imgPart + "</div>" + tag + '</div><button type="button" class="modal-close">' + t("Luk ×", "Close ×") + '</button></div>' +
          body +
          '<p class="modal-facts mono"><span>' + esc(S.datoLang) + "</span><span>" + esc(S.tid) + "</span><span>" + esc(S.sted) + "</span></p>" +
          '<div class="modal-actions">' + actions + "</div>" +
        "</div></div>";
    };
    var showSession = function () {
      var p = cur.p;
      var text = (p.mere && p.mere.length ? p.mere : [p.beskrivelse]).filter(Boolean);
      var people = "";
      var personer = synlige(p.personer);
      if (personer.length) {
        people = '<div class="modal-speaker"><span class="mono">' + (personer.length === 1 ? t("Mød oplægsholderen", "Meet the speaker") : t("Mød oplægsholderne", "Meet the speakers")) + "</span>" + '<div class="people">' +
          personer.map(function (x, i) {
            var pic = x.billede ? imgTag(x.billede, x.billedeFokus) : '<span class="person-ini">' + esc(initials(x.navn)) + "</span>";
            return '<button type="button" class="person" data-person="' + i + '"><span class="person-img">' + pic + '</span><span class="person-txt"><strong>' + esc(x.navn) + '</strong><span class="mono">' + esc(ord(x.rolle)) + "</span></span></button>";
          }).join("") + "</div></div>";
      } else if (p.talere) {
        people = '<div class="modal-speaker"><span class="mono">' + esc(ord(p.talereLabel) || t("Taler", "Speaker")) + "</span><strong>" + esc(p.talere) + "</strong></div>";
      }
      dlg.innerHTML = shell(imgHtml(p, cur.tone), tagHtml(p.type) + sprogTag(p),
        '<h2 id="modal-title">' + esc(p.titel) + '</h2><div class="modal-text">' + paras(text) + "</div>" + people,
        '<a class="btn" href="billetter">' + t("Køb billet →", "Buy ticket →") + "</a>" + (cur.src === "program" ? "" : '<a class="link-arrow" href="program">' + t("Se programmet", "See the programme") + "</a>"));
    };
    var showPerson = function (i) {
      var x = synlige(cur.p.personer)[i]; if (!x) return;
      var pic = x.billede ? imgTag(x.billede, x.billedeFokus) : '<div class="ph ph--ink"><span>' + esc(initials(x.navn)) + "</span></div>";
      dlg.innerHTML = shell(pic, tagHtml(x.rolle),
        '<h2 id="modal-title">' + esc(x.navn) + '</h2><div class="modal-text">' + paras(x.bio) +
          (x.url ? '<p><a class="link-arrow" href="' + esc(x.url) + '">' + esc(x.linkTekst || t("Hjemmeside →", "Website →")) + "</a></p>" : "") + "</div>" +
        '<div class="modal-speaker"><span class="mono">' + (x.rolle === "Sessionvært" ? t("Vært for", "Host of") : "Session") + "</span><strong>" + esc(cur.p.titel) + "</strong></div>",
        '<button type="button" class="btn btn--ghost modal-back">' + t("← Tilbage til sessionen", "← Back to the session") + '</button><a class="link-arrow" href="billetter">' + t("Køb billet →", "Buy ticket →") + "</a>");
      var c = dlg.querySelector(".modal-back"); if (c) c.focus({ preventScroll: true });
    };
    var aabn = function () {
      document.documentElement.classList.add("modal-open");
      if (typeof dlg.showModal === "function") dlg.showModal(); else dlg.setAttribute("open", "");
    };
    var openBox = function (kilde, idx, tone) {
      var p = (DATA[kilde] || [])[idx]; if (!p) return;
      lavDlg();
      cur = { src: kilde, p: p, tone: tone };
      showSession();
      aabn();
    };
    var lavDlg = function () {
      if (!dlg) {
        dlg = document.createElement("dialog");
        dlg.className = "modal";
        dlg.setAttribute("aria-labelledby", "modal-title");
        document.body.appendChild(dlg);
        dlg.addEventListener("click", function (e) {
          var person = e.target.closest(".person");
          if (person) { showPerson(+person.dataset.person); return; }
          if (e.target.closest(".modal-back")) { showSession(); var f = dlg.querySelector(".person"); if (f) f.focus({ preventScroll: true }); return; }
          if (e.target === dlg || e.target.closest(".modal-close")) dlg.close();
        });
        dlg.addEventListener("close", function () { document.documentElement.classList.remove("modal-open"); });
      }
    };
    document.addEventListener("click", function (e) {
      var box = e.target.closest(".box[data-idx]");
      if (box) openBox(box.dataset.src, +box.dataset.idx, +box.dataset.tone || 0);
    });

    /* Sponsorer */
    set("tiers", sponsorer.map(function (lvl) {
      var sp = list(lvl.sponsorer);
      var slots = sp.map(function (s) {
        var inner = s.logo ? '<img src="' + esc(src(s.logo)) + '" alt="' + esc(s.navn) + '">' : '<span class="slot-name">' + esc(s.navn) + "</span>";
        return s.url ? '<a class="slot" href="' + esc(s.url) + '">' + inner + "</a>" : '<div class="slot">' + inner + "</div>";
      });
      var pladser = Math.max(Number(lvl.pladser) || 0, sp.length);
      for (var i = sp.length; i < pladser; i++) slots.push('<div class="slot slot--empty">' + t("Ledig plads", "Available") + "</div>");
      var cls = pladser === 1 ? "slots--1" : pladser <= 4 ? "slots--" + pladser : "slots--6";
      return '<div class="tier">' + (lvl.navn ? "<h3>" + esc(lvl.navn) + "</h3>" : "") + '<div class="slots ' + cls + '">' + slots.join("") + "</div></div>";
    }).join(""));
    /* Logoer fylder lige meget: størrelsen afhænger af forholdet mellem bredde og højde.
       På mobil får brede logoer mere plads på rækken. */
    var mobil = window.matchMedia ? window.matchMedia("(max-width: 720px)") : null;
    var fitLogo = function (img) {
      var r = img.naturalWidth / img.naturalHeight; if (!r) return;
      if (mobil && mobil.matches) {
        img.style.width = Math.round(Math.sqrt(4800 * r)) + "px";
      } else {
        var w = 40 * Math.sqrt(r);              /* % af feltets bredde */
        var maxW = 80 * r / 1.5;                /* så højden højst bliver ca. 80 % af feltet */
        img.style.width = Math.min(95, w, maxW).toFixed(1) + "%";
      }
    };
    var fitAll = function () { document.querySelectorAll(".slot img").forEach(fitLogo); };
    document.querySelectorAll(".slot img").forEach(function (img) {
      if (img.complete) fitLogo(img); else img.addEventListener("load", function () { fitLogo(img); });
    });
    if (mobil) { if (mobil.addEventListener) mobil.addEventListener("change", fitAll); else if (mobil.addListener) mobil.addListener(fitAll); }
    var sTekst = $("sponsor-tekst"); if (sTekst) sTekst.textContent = S.sponsorTekst || "";

    /* Om-siden og forsidens principper */
    set("om-tema-label", esc(om.temaLabel || ""));
    set("om-tema-overskrift", esc(om.temaOverskrift || ""));
    set("om-tema-under", esc(om.temaUnderoverskrift || ""));
    set("om-indledning", paras(om.indledning));
    set("om-frem", paras(om.frem));
    set("om-arrangoer", paras(om.samarbejde));
    set("om-principper", list(om.principper).map(function (p) {
      return '<div class="principle"><h3>' + esc(p.titel) + "</h3><p>" + esc(p.tekst) + "</p></div>";
    }).join(""));
    set("om-maalgruppe", list(om.maalgruppe).map(function (m) { return "<li>" + esc(m) + "</li>"; }).join(""));
    set("om-hold", list(om.hold).map(function (t) {
      var portrait = t.foto ? '<img src="' + esc(src(t.foto)) + '" alt="' + (EN ? "Portrait of " : "Portræt af ") + esc(t.navn) + '">' : '<span aria-hidden="true">' + esc(initials(t.navn)) + "</span>";
      return '<article class="speaker"><div class="portrait">' + portrait + "</div><h3>" + esc(t.navn) + '</h3><p class="mono rolle">' + esc(t.rolle) + "</p>" +
        (t.tekst ? "<p>" + esc(t.tekst) + "</p>" : "") +
        (t.url ? '<p><a class="link-arrow" href="' + esc(t.url) + '">' + (EN ? "Read more →" : "Læs mere →") + "</a></p>" : "") + "</article>";
    }).join(""));
    set("om-kontakt", list(om.kontakt).map(function (k) {
      return '<div class="contact-item"><h3>' + esc(k.label) + "</h3><p>" + esc(k.tekst) + "</p>" +
        (k.visEmail ? '<a class="email" href="mailto:' + esc(S.kontaktEmail) + '">' + esc(S.kontaktEmail) + "</a>" : "") +
        (k.visTelefon ? '<a class="email" href="' + tel() + '">' + t("Tlf. ", "Tel. ") + esc(S.kontaktTelefon) + "</a>" : "") +
        (k.link ? '<a class="link-arrow" href="' + esc(k.link) + '">' + esc(k.linkTekst || t("Læs mere →", "Read more →")) + "</a>" : "") + "</div>";
    }).join(""));

    /* Billetside */
    if ($("tickets")) {
      var label = EN ? { salg: "On sale", snart: "Coming soon", udsolgt: "Sold out" } : { salg: "På salg", snart: "Kommer snart", udsolgt: "Udsolgt" };
      set("tickets", billetter.map(function (b) {
        var open = b.status === "salg";
        var price = b.pris != null && b.pris !== ""
          ? '<div class="price">' + esc(kr(b.pris)) + "<small>" + esc(ord(b.enhed) || t("pr. person", "per person")) + "</small></div>"
          : '<div class="price price--text">' + esc(b.enhed || "") + "</div>";
        return '<article class="ticket' + (b.fremhaevet ? " ticket--featured" : "") + '">' +
          "<div><h2>" + esc(b.navn) + (b.stempel ? ' <span class="flag">' + esc(ord(b.stempel)) + "</span>" : "") + "</h2><p>" + esc(b.beskrivelse) + "</p></div>" +
          "<ul>" + list(b.inkluderer).map(function (i) { return "<li>" + esc(i) + "</li>"; }).join("") + "</ul>" +
          price +
          '<div class="ticket-action"><span class="status status--' + esc(b.status) + '">' + esc(label[b.status] || b.status) + "</span>" +
          '<a class="btn' + (b.fremhaevet ? " btn--signal" : "") + '" href="' + esc(b.url || S.ticketTailorUrl) + '"' + (open ? "" : ' aria-disabled="true" tabindex="-1"') + ">" +
          (open ? t("Køb billet →", "Buy ticket →") : esc(label[b.status] || "")) + "</a></div></article>";
      }).join(""));
    }
    var faq = function (arr, firstOpen) {
      return list(arr).map(function (q, i) {
        return "<details" + (firstOpen && i === 0 ? " open" : "") + "><summary>" + esc(q.titel) + "</summary><p>" + esc(q.tekst) +
          (q.link ? ' <a href="' + esc(q.link) + '">' + esc(q.linkTekst || t("Læs mere →", "Read more →")) + "</a>" : "") + "</p></details>";
      }).join("");
    };
    set("billet-inkluderet", faq(info.inkluderet, true));
    set("billet-praktisk", faq(info.praktisk, false));

    var y = $("year"); if (y) y.textContent = new Date().getFullYear();
    document.documentElement.classList.add("indhold-klar");
    document.documentElement.classList.remove("laster");
  }
})();
