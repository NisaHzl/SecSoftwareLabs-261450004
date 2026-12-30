/*
sayfa.js - Sayfanın kendisi

NE İŞE YARAR?
    Dört çeşit ekran var: açılış, dosya ağacı, altı adım ve "Dene". Bu dosya
    onları çizer, adım açılınca sunucudan o adımı çalıştırmasını ister.

    Her adımın ekranı aynı: solda dosya ağacı, ortada giren, dosyanın kendisi
    ve çıkan. Altta "Kayıt": hangi dosya ne yaptı, kaç saniye sürdü.
    Bir adımdan çıkan şey sonraki adıma giriyor.

    Ekrandaki yazılar burada değil, metinler.py'da.
*/

import {
  MODELS, big, byLine, connection, count, csv, decimal, el, fileName, inLines, lamps, markRules, models, network, numbers, part,
  percent, ruleAnswers, scale, split, table, trade, verdict,
} from "./cizim.js";

const $ = (selector) => document.querySelector(selector);
const all = (selector) => document.querySelectorAll(selector);
const CALM = matchMedia("(prefers-reduced-motion: reduce)").matches;      // bilgisayarda "hareketi azalt" açık mı?
const wait = (ms) => new Promise((done) => setTimeout(done, CALM ? 0 : ms));

const HOME = -1, TREE = 0, TRY = 7;     // 1-6 eğitimin altı adımı
let home, pages = [];           // metinler.py'daki yazılar: açılış, [dosya ağacı, yedi dosya]
let modelReady = false;         // kayıtlı model var mı?
let at = HOME;                  // hangi ekrandayız
let turn = 0;                   // ekran değiştikçe artar, eski ekranın yarım işi durur
let results = {}, asked = {};   // iş -> sonucu, iş -> sunucuya giden istek
let log = [], tries = [];       // alttaki kayıt: biten işler, denenen bağlantılar
let opened = new Set(["data", "src"]);  // soldaki ağaçta açık duran klasörler

// "Eğit" adımında üç iş var, çünkü üç model var. Ağaçta hiç yok, diğerlerinde bir.
const jobsOf = (page) => ({ agac: [], egit: Object.keys(MODELS) })[page.id] ?? [page.id];
const finished = (page) => jobsOf(page).every((job) => results[job]);
const caught = (exam) => Math.round(exam.caught * 100);
const falseAlarms = (exam) => Math.round(exam.false_alarm * 100);

// ---------- Her adıma ne giriyor, ne çıkıyor? Sayılar, o parçayı yapan satır ----------
const TRAIN_FILE = "UNSW_NB15_training-set.csv", TEST_FILE = "UNSW_NB15_testing-set.csv";
const INPUTS = {
  oku: () => [csv(TRAIN_FILE, "eğitim verisi", pages[1].raw)],
  kural: () => [table(results.oku.examples)],
  hazirla: () => [table(results.oku.examples)],
  egit: () => [numbers(results.hazirla.examples, results.oku.examples)],
  birlestir: () => [part("Random Forest", "en iyi model"), part("2 kural", "rules.py")],
  sina: () => [part("Hibrit sistem", "model + kurallar"), csv(TEST_FILE, "test verisi", pages[6].raw)],
};
const OUTPUTS = {
  oku: () => [table(results.oku.examples, 1, 2), big(0, count(results.oku.rows), "bağlantı okundu, 5 örnek gösteriliyor")],
  kural: () => [ruleAnswers(results.kural.examples, results.oku.examples), big(2, percent(results.kural.correct), "doğruluk")],
  hazirla: () => [numbers(results.hazirla.examples, results.oku.examples, [1, 2]), split(results.hazirla.train, results.hazirla.validation)],
  egit: (working) => [models(results, working)],
  birlestir: () => [scale(), trade(results.birlestir)],
  sina: () => [lamps(caught(results.sina), "100 saldırıda ", " doğru tespit"),
    lamps(falseAlarms(results.sina), "100 normalde ", " yanlış alarm"), byLine(1, el("p.note", "Yanan her lamba bir alarmı gösterir."))],
};
/** "Kayıt" bölümünde bir işin karşısına ne yazılıyor? */
const WROTE = {
  oku: ({ rows }) => `${count(rows)} bağlantı okundu`,
  kural: ({ correct }) => `iki kural uygulandı, doğruluk ${percent(correct)}`,
  hazirla: ({ train, validation }) => `${count(train)} satır eğitim, ${count(validation)} satır doğrulama`,
  birlestir: () => "Random Forest ile kurallar birleştirildi",
  sina: ({ rows }) => `${count(rows)} bağlantıyla test edildi`,
};
const wrote = (job, result) => WROTE[job]?.(result) ?? `${MODELS[job][0]} eğitildi, F1 skoru ${decimal(result.f1)}`;

// Sonraki adıma geçen şey: bu ekrandaki yeri, sonraki ekrandaki yeri. Geçişte biri diğerine kayıyor.
const CARRIED = {
  oku: [".out .xy", ".in .xy"], kural: [".in .xy", ".in .xy"], hazirla: [".out .xy", ".in .xy"],
  egit: [".out .best", ".in .part"], birlestir: [".out .scale", ".in .part"],
};
/** İki ekranda da duran şeyin eski ve yeni yeri. */
function shared(from, to) {
  if (to === from + 1) return CARRIED[pages[from]?.id] ?? [];
  if (to === from - 1) return [...CARRIED[pages[to]?.id] ?? []].reverse();
  return [];
}

// ---------- Ekranları çizme ----------
function button(title, onClick, disabled = false) {
  const node = el("button", title);
  node.type = "button";
  node.disabled = disabled;
  node.addEventListener("click", onClick);
  return node;
}

/** Cümlenin içindeki dosya adlarını kod yazısıyla yazar. */
const withFileNames = (sentence) => sentence.split(/(\w+\.py)/).map((text, i) => i % 2 ? el("code", text) : text);

function drawHome() {
  const steps = pages.slice(1, TRY).map((page, i) => {
    const step = button("", () => open(i + 1));
    step.append(el("b", page.name), el("code", page.file), el("p", page.summary));
    return el("li", el("h2", el("span", String(i + 1))), step);
  });
  $("#page").className = turn ? "home" : "home fresh";      // çizimdeki paket sadece sayfa ilk açılınca yola çıkıyor
  $("#page").replaceChildren(
    el("div.intro", el("h1", "Bu bağlantı", el("br"), "normal mi,", el("br"), "saldırı mı?"), el("p.text", home.text),
      el("div.start", button("Modeli eğit", () => { results = {}; asked = {}; log = []; open(1); }), button("Dosya ağacı", () => open(TREE)),
        button("Bağlantı dene", () => open(TRY), !modelReady)), modelReady ? null : el("p.note", "Bağlantı denemek için önce model eğitilmelidir.")),
    network(), el("ol.steps", steps));
}

/** Dosya ağacı ekranı: bütün klasörler açık, her dosyanın yanında ne işe yaradığı. */
function drawTree(tree) {
  const file = ([name, text]) => {
    const number = numberOf(name);
    if (number < 0) return el("li", el("div", fileName(name), el("p", text)));
    const node = button("", () => open(number), number === TRY && !modelReady);
    node.append(el("b", String(number)), fileName(name), el("p", text));
    return el("li", node);
  };
  const folder = ([name, text, inside]) => el("li.folder", el("h3", el("code", name + "/"), text), list(inside));
  const list = (items) => el("ul", items.map((item) => item.length > 2 ? folder(item) : file(item)));
  $("#page").className = "tree";
  $("#page").replaceChildren(el("h1", tree.name), el("p.text", tree.text),
    el("section", el("h2", el("code", tree.file)), el("div.columns", list(tree.inside.slice(0, 2)), list(tree.inside.slice(2)))));
}
const numberOf = (name) => pages.findIndex((page, i) => i > TREE && page.file === name);

/** Adımlarda solda duran ağaç. Klasöre basınca açılıp kapanıyor, numaralı dosyaya basınca o adım açılıyor. */
function drawSideTree() {
  const file = ([name, text]) => {
    const number = numberOf(name), node = number < 0 ? el("span") : button("", () => open(number));
    if (number > 0) node.append(el("b", String(number)));
    node.append(fileName(name));
    node.title = text;
    node.dataset.file = name;
    return el("li", node);
  };
  const folder = ([name, , inside]) => {
    const title = button("", () => toggleFolder(name)), node = el("li.folder", title, opened.has(name) ? list(inside) : null);
    title.append(el("code", name + "/"));
    title.ariaExpanded = opened.has(name);
    node.dataset.folder = name;
    return node;
  };
  const list = (items) => el("ul", items.map((item) => item.length > 2 ? folder(item) : file(item)));
  const title = button("", () => open(TREE));
  title.append(el("code", pages[TREE].file));
  $("#tree").replaceChildren(el("h2", title), list(pages[TREE].inside));
}

function toggleFolder(name) {
  const { scrollTop } = $("#tree > ul");
  opened.has(name) ? opened.delete(name) : opened.add(name);
  drawSideTree();
  markTree();
  const folder = $(`[data-folder="${name}"]`);
  $("#tree > ul").scrollTop = scrollTop;            // ağaç yeniden çizildi, kaldığı yerde dursun
  folder.scrollIntoView({ block: "nearest" });
  folder.firstChild.focus({ preventScroll: true });
}

/** Soldaki ağaçta hangisi bitti, hangisindeyiz, hangi dosyalar ona yardım ediyor? */
function markTree() {
  const page = pages[at], helpers = page?.helpers?.match(/\w+\.py/g) ?? [], reading = { oku: TRAIN_FILE, sina: TEST_FILE }[page?.id];
  all("#tree [data-file]").forEach((node) => {
    const name = node.dataset.file, number = numberOf(name);
    node.className = number === at ? "now" : helpers.includes(name) || name === reading ? "helper" : "";
    node.classList.toggle("done", number > 0 && number < TRY && finished(pages[number]));
    node.ariaCurrent = number === at ? "step" : null;
    if (number === TRY) node.disabled = !modelReady;
  });
}

const KINDS = [
  ["normal", "Normal", "olağan trafik"], ["dos", "DoS", "hizmet kesme"],
  ["tarama", "Tarama", "açık port arama"], ["exploit", "Exploit", "zafiyet kullanma"],
];

function drawStep(page) {
  const code = page.code.map(({ line, code, meaning }, i) => {
    const node = el("li", el("span", String(line)), el("code", code.replace(/ (?=& |and )/, "\n")), el("p", inLines(meaning)));
    // İş bitince satırın üstüne gelirsen o satırın yaptığı parça yanıyor.
    node.addEventListener("mouseenter", () => { if (!document.body.classList.contains("busy")) light(i); });
    node.addEventListener("mouseleave", () => { if (!document.body.classList.contains("busy")) light(); });
    return node;
  });
  $("#page").className = "step";
  $("#page").replaceChildren(el("h1", page.name), el("p.text", page.text),
    el("section.in", el("h2", el("span", "Giren"))),
    el("section.file", el("h2", el("code", el("span.path", "src/"), page.file)), el("ol", code), page.helpers ? el("p.helpers", withFileNames(page.helpers)) : null),
    el("section.out", el("h2", el("span", "Çıkan"))));
  if (page.id === "dene") drawKinds();
  else fill(page);
}

const put = (side, title, ...things) => $(side).replaceChildren(el("h2", el("span", title)), ...things);

/** Gireni ve çıkanı yerine koyar. Henüz belli değilse boş bırakır. */
function fill(page, working) {
  const ready = pages.slice(0, pages.indexOf(page)).every(finished), made = ready && finished(page);
  // Giren bir kere konuyor. Yeniden çizilse önceki adımdan kayarak gelen tablo yolda kaybolur.
  if (ready && $(".in").children.length === 1) $(".in").append(...INPUTS[page.id]());
  put(".out", "Çıkan", ...(made || (ready && working) ? OUTPUTS[page.id](working) : []));
  if (made && page.id === "kural") markRules($(".in .xy"), results.kural);
  $("#page").classList.toggle("fed", ready);
  $("#page").classList.toggle("made", made);
}

/** "Dene" ekranında giren, seçilen bağlantı. */
function drawKinds() {
  $(".in").append(el("div.kinds", KINDS.map(([kind, title, note]) => {
    const node = button("", () => tryConnection(kind));
    node.append(el("b", title), el("small", note));
    node.dataset.kind = kind;
    return node;
  })));
  put(".out", "Çıkan", el("div.answer.screen", el("p.word", "?")), scale());
}

/** Alttaki kayıt. "Dene" ekranında denenen bağlantılar, adımlarda biten işler. */
function drawLog() {
  const trying = at === TRY;
  const rows = trying
    ? tries.map(({ time, title, answer, right }) => el("li.try", el("time", time), el("b", title), el("span", "model ", percent(answer.probability, 1)),
      el("span", "kural ", answer.no_reply || answer.high_ttl ? "sağlandı" : "sağlanmadı"), verdict(answer.decision === "ATTACK"), el("span", right ? "doğru" : "yanlış")))
    : log.map(({ time, file, text, seconds }) => el("li", el("time", time), el("code", file), el("span", text), el("span", seconds)));
  $("#log").replaceChildren(el("h2", el("span", trying ? "Denenenler" : "Kayıt")), rows.length ? el("ol.screen", rows)
    : el("p.note", trying ? "Denenen bağlantılar burada listelenir." : "Çalışan dosyalar burada listelenir."));
  $("#log ol")?.scrollTo(0, 1e6);
}

/** Bütün ekran: soldaki ağaç, ortası, alttaki kayıt ve düğmeler. */
function drawPage() {
  const page = pages[at] ?? home;
  busy(false);
  document.body.dataset.at = page.id ?? "acilis";
  $("#next").textContent = at === TRY ? "Başa dön" : at === TRY - 1 ? "Dene" : "Devam";
  showNotes(false);
  $("#notes").replaceChildren(el("h2", el("span", "Açıklamalar")), ...(page.notes ?? []).map(([topic, text]) => el("section", el("h3", topic), el("p", text))),
    el("h2", el("span", "Terimler")), el("dl", page.terms.map(([term, meaning]) => el("div", el("dt", term), el("dd", meaning)))));
  if (at === HOME) drawHome();
  else if (at === TREE) drawTree(page);
  else {
    drawSideTree();
    drawStep(page);
    drawLog();
    markTree();
  }
}

function showNotes(open) {
  $("#notes").hidden = !open;
  $("#info").textContent = open ? "Açıklamaları kapat" : "Açıklamalar";
  $("#info").ariaExpanded = open;
}

/** Başka ekrana geçer. Adım daha önce çalışmadıysa çalıştırır. */
async function open(index) {
  const mine = ++turn, [here, there] = shared(at, index);
  const carry = (selector) => {
    all(".carried").forEach((node) => node.classList.remove("carried"));
    if (selector) $(selector)?.classList.add("carried");
  };
  const change = () => { at = index; drawPage(); carry(there); };
  carry(here);
  if (document.startViewTransition && !CALM) await document.startViewTransition(change).updateCallbackDone;
  else change();
  if (index > TREE && index < TRY && mine === turn) await run(pages[index], mine);
}

// ---------- Sunucuyla konuşma ----------
async function ask(address, options) {
  const answer = await fetch(address, options).catch(() => {
    throw new Error("Sunucuya ulaşılamıyor. baslat.bat penceresi kapanmış olabilir. Yeniden açıp sayfayı yenileyin.");
  });
  const body = await answer.json();
  if (!answer.ok) throw new Error(body.error);
  return body;
}

const now = () => new Date().toLocaleTimeString("tr-TR");
const duration = (seconds) => Math.max(seconds, 0.01).toLocaleString("tr-TR", { maximumFractionDigits: seconds < 1 ? 2 : 1 }) + " sn";

/** Bir işi yaptırır. Aynı iş daha önce istendiyse yenisini istemez, onu bekler. */
function doJob(job) {
  const [requests, answers, lines] = [asked, results, log];
  requests[job] ??= ask("/api/adim/" + job, { method: "POST" })
    .then((result) => {
      answers[job] = result;
      const { file } = pages.find((page) => jobsOf(page).includes(job));
      lines.push({ time: now(), file, text: wrote(job, result), seconds: duration(result.seconds) });
      if (at > TREE && at < TRY) drawLog();
    })
    .catch((error) => { delete requests[job]; throw error; });
  return requests[job];
}

// ---------- Eğitimin bir adımı ----------
const busy = (on) => {
  document.body.classList.toggle("busy", on);
  $("#next").disabled = on;
};
/** Dosyadaki bir satırı ve o satırın yaptığı parçaları yakar. Numara verilmezse hepsi söner. */
function light(number) {
  all(".file li").forEach((line, i) => line.classList.toggle("on", i === number));
  all("#page [data-line]").forEach((piece) => piece.classList.toggle("lit", piece.dataset.line === String(number)));
  all(".building [data-line]").forEach((piece) => { if (number === undefined || +piece.dataset.line <= number) piece.classList.add("shown"); });
}

async function run(page, mine) {
  if (finished(page)) return;
  const here = () => mine === turn;       // hâlâ bu ekranda mıyız?
  busy(true);
  try {
    // Aradan bir adım seçildiyse önce ondan öncekiler çalışıyor.
    for (const earlier of pages.slice(0, pages.indexOf(page)).filter((item) => !finished(item))) {
      put(".out", "Çıkan", el("p.note", "Önce ", el("code", earlier.file), " çalışıyor…"));
      for (const job of jobsOf(earlier)) await doJob(job);
      if (!here()) return;
      markTree();
    }
    await (page.id === "egit" ? watchModels : watchLines)(page, here);
    if (!here()) return;
    modelReady ||= page.id === "sina";
    markTree();
    light();
  } catch (error) {
    if (!here()) return;
    light();
    put(".out", "Hata", el("p.note", error.message), button("Tekrar dene", () => open(at)));
  }
  busy(false);
}

/** İlk satır iş bitene kadar yanar. Sonra satırlar sırayla yanar, her satırla onun yaptığı parça görünür. */
async function watchLines(page, here) {
  fill(page);
  light(0);
  await Promise.all([doJob(page.id), wait(700)]);
  if (!here()) return;
  $("#page").classList.add("building");
  fill(page);
  for (let i = 0; i < page.code.length && here(); i++) {
    light(i);
    await wait(900);
  }
}

/** Üç model sırayla eğitilir: önce fit satırı yanar, sonra predict. En sonda en iyisi seçilir. */
async function watchModels(page, here) {
  for (const job of jobsOf(page)) {
    light(0);
    fill(page, job);
    const note = $(".working span"), started = Date.now();
    const clock = setInterval(() => { note.textContent = `eğitiliyor, ${Math.floor((Date.now() - started) / 1000)} sn`; }, 200);
    await doJob(job).finally(() => clearInterval(clock));
    if (!here()) return;
    light(1);
    fill(page, "not");
    await wait(700);
    if (!here()) return;
  }
  light(2);
  fill(page);
  await wait(900);
}

// ---------- "Dene" ----------
async function tryConnection(kind) {
  const mine = ++turn, here = () => mine === turn, title = KINDS.find(([name]) => name === kind)[1];
  drawPage();
  $(`[data-kind=${kind}]`).classList.add("picked");
  busy(true);
  try {
    const answer = await ask("/api/dene/" + kind);
    if (!here()) return;
    $(".in").append(connection(answer.connection));
    $("#page").classList.add("fed");
    const attack = answer.decision === "ATTACK", right = answer.decision === answer.actual, word = attack ? "SALDIRI" : "NORMAL";
    const said = [answer.no_reply ? "sağlandı" : "sağlanmadı", answer.high_ttl ? "sağlandı" : "sağlanmadı", percent(answer.probability, 1), word];
    for (const [i, text] of said.entries()) {
      light(i);
      all(".file li")[i].append(el("strong", text));
      await wait(700);
      if (!here()) return;
    }
    light();
    $("#page").classList.add("made");
    put(".out", "Çıkan", el(`div.answer.screen.${attack ? "attack" : "normal"}`, el("p.word", word), el("p", reason(answer))),
      scale(answer.probability), el("p.truth", el("b", right ? "Doğru karar. " : "Yanlış karar. "), truth(answer, attack, title)));
    tries.push({ time: now(), title, answer, right });
    drawLog();
  } catch (error) {
    if (here()) put(".out", "Hata", el("p.note", error.message));
  }
  if (here()) busy(false);
}

/** Karar neden böyle çıktı? hybrid.py'daki dört durum. */
function reason({ probability, no_reply, high_ttl }) {
  const rule = no_reply ? "cevapsız bağlantı kuralı" : high_ttl ? "yüksek TTL kuralı" : null;
  if (probability > 0.5) return "Modelin saldırı olasılığı %50'nin üzerinde.";
  if (probability >= 0.3) return rule ? `Model kararsız kaldı, ${rule} sağlandı.` : "Model kararsız kaldı, hiçbir kural sağlanmadı.";
  return rule ? "Kural sağlandı ancak modelin saldırı olasılığı düşük." : "Model ve kurallar saldırı belirtisi bulmadı.";
}

/** Karar doğru muydu? Test verisinde gerçek cevap da yazıyor. */
function truth({ actual, exam }, attack, title) {
  const wasAttack = actual === "ATTACK", right = attack === wasAttack;
  const was = wasAttack ? `Gerçek etiket: saldırı (${title}).` : "Gerçek etiket: normal.";
  return right ? was : was + (attack ? ` Testte 100 normal bağlantının ${falseAlarms(exam)} tanesinde yanlış alarm verildi.` : ` Testte 100 saldırının ${100 - caught(exam)} tanesi kaçırıldı.`);
}

// ---------- Düğmeler ve tuşlar ----------
const next = () => { if (!$("#next").disabled) open(at === TRY ? HOME : at + 1); };
const back = () => { if (at !== HOME) open(at - 1); };

$("#next").addEventListener("click", next);
$("#back").addEventListener("click", back);
$("#brand").addEventListener("click", () => open(HOME));
$("#info").addEventListener("click", () => showNotes($("#notes").hidden));
document.addEventListener("keydown", ({ key }) => {
  // Sunum kumandaları PageDown ve PageUp yolluyor.
  if ((key === "ArrowRight" || key === "PageDown") && at !== TRY) next();
  if (key === "ArrowLeft" || key === "PageUp") back();
  if (key === "Escape") showNotes(false);
});

/** Siyah tema göz yormuyor, gümüş tema ışıklı sınıfta projektörden daha iyi okunuyor. Seçim hatırlanıyor. */
function setTheme(name) {
  document.documentElement.dataset.theme = name;
  localStorage.setItem("tema", name);
  $("#theme").textContent = name === "siyah" ? "Açık tema" : "Siyah tema";
}
$("#theme").addEventListener("click", () => setTheme(document.documentElement.dataset.theme === "siyah" ? "gumus" : "siyah"));
setTheme(document.documentElement.dataset.theme);

$("#full").addEventListener("click", () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
document.addEventListener("fullscreenchange", () => { $("#full").textContent = document.fullscreenElement ? "Tam ekrandan çık" : "Tam ekran"; });

try {
  const answer = await ask("/api/yazilar");
  home = answer.home;
  pages = [answer.tree, ...answer.pages];
  modelReady = answer.model_ready;
  drawPage();
} catch (error) {
  $("#page").append(el("p.note", error.message));
}
