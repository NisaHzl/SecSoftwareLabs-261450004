/*
cizim.js - Ekrandaki küçük çizimler

NE İŞE YARAR?
    Bir adıma giren ve çıkan şeyleri çizer: veri dosyası, tablo, model skorları gibi.

RENK KURALI
    Yeşil normal, kırmızı saldırı. Başka hiçbir yerde renk yok.
    Koyu ekranların içindekiler gerçek veri, düz zemindekiler bizim açıklamamız.

data-line NE DEMEK?
    "Bu parçayı dosyadaki şu satır yaptı." Satır yanınca o parça da yanıyor.
*/

/** Eleman oluşturur: el("p.note", "yazı", başkaEleman) */
export function el(name, ...children) {
  const [tag, ...classes] = name.split(".");
  const node = document.createElement(tag);
  node.className = classes.join(" ");
  node.append(...children.flat().filter((child) => child !== null && child !== undefined));
  return node;
}

/** Parçayı onu yapan satıra bağlar. */
export const byLine = (line, node) => { if (line !== undefined) node.dataset.line = line; return node; };

/** Her cümleyi ayrı satıra koyar. */
export const inLines = (text) => text.split(/(?<=\.) /).map((sentence) => el("span.line", sentence));

/** 175341 -> 175.341 */
export const count = (number) => number.toLocaleString("tr-TR");
/** 0.9703 -> 0,97 */
export const decimal = (number) => number.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
/** 0.9195 -> %92. İkinci sayı, virgülden sonra en fazla kaç basamak olacağı. */
export const percent = (share, digits = 0) => "%" + (share * 100).toLocaleString("tr-TR", { maximumFractionDigits: digits });

/** Dosya adı. Yer darsa alt çizgiden sonra bölünür. */
export const fileName = (name) => el("code", name.split(/(?<=_)/).flatMap((piece) => [el("span", piece), el("wbr")]));

/** Büyük sayı, altında ne olduğu. */
export const big = (line, value, note) => byLine(line, el("p.big", el("b", value), note));

/** Diskteki veri dosyası. Satırlar dosyanın içinden. */
export const csv = (name, note, lines) => byLine(0, el("div.csv", el("pre.screen", lines.join("\n")), el("code", el("span.path", "data/"), name), el("p", note)));

/** Bizim kurduğumuz bir şey: model, kurallar, hibrit sistem. */
export const part = (title, note) => el("div.part", el("b", title), el("span", note));

// ---------- Tablolar ----------
const COLUMNS = { spkts: "giden paket", dbytes: "dönen bayt", sttl: "TTL", state: "durum" };
export const verdict = (attack) => el(attack ? "span.verdict.attack" : "span.verdict.normal", attack ? "saldırı" : "normal");
const cell = (value) => typeof value === "number" ? count(value) : value;

/** Tek tablo. headings: [kolon adı, Türkçesi, onu yapan satır] */
const grid = (name, note, headings, rows) => el("section", el("h3", el("code", name), note), el("table.screen",
  el("thead", el("tr", headings.map(([column, meaning, line]) => byLine(line, el("th", el("code", column), el("small", meaning)))))),
  el("tbody", rows.map((cells) => el("tr", cells.map((value, i) => byLine(headings[i][2], el("td", value))))))));

const answers = (examples, line) => grid("y", "etiket", [["label", "gerçek", line]], examples.map((row) => [verdict(row.label)]));

/** Örnek 5 satır. X bilgiler, y etiketler: koddaki X ve y ile aynı. */
export const table = (examples, lineOfX, lineOfY) => el("div.xy",
  grid("X", "bilgiler", Object.entries(COLUMNS).map((column) => [...column, lineOfX]), examples.map((row) => Object.keys(COLUMNS).map((name) => cell(row[name])))),
  answers(examples, lineOfY));

/** Kuralların tuttuğu hücreleri işaretler: ilk kural pakete ve cevaba, ikincisi TTL'ye ve duruma bakıyor. */
export const markRules = (node, { no_reply, high_ttl }) => node.querySelectorAll("section:first-child tbody tr").forEach((row, i) =>
  [...row.cells].forEach((data, column) => { if (column < 2 ? no_reply[i] : high_ttl[i]) byLine(column < 2 ? 0 : 1, data); }));

/** Aynı 5 satırın sayıya dönmüş hali. */
export const numbers = (rows, examples, [scaled, split] = []) => el("div.xy",
  grid("X", "bilgiler", [["dbytes", "ölçekli", scaled], ["sttl", "ölçekli", scaled], ["FIN", "0/1", split], ["INT", "0/1", split], ["CON", "0/1", split]],
    rows.map((row) => [decimal(row.dbytes), decimal(row.sttl),
      ...["state_FIN", "state_INT", "state_CON"].map((name) => el(row[name] ? "b" : "span.zero", String(row[name])))])),
  answers(examples));

/** Kuralların aynı 5 satır için verdiği karar. */
export const ruleAnswers = (decisions, examples) => el("div.xy",
  grid("kurallar", "sonucu", [["karar", "kurallara göre", 2], ["sonuç", "etikete göre", 2]], decisions.map((attack, i) =>
    [verdict(attack), attack === examples[i].label ? "doğru" : el("b", "yanlış")])));

// ---------- Sonuçlar ----------
/** Verinin ne kadarı eğitime, ne kadarı doğrulamaya ayrıldı? */
export function split(train, validation) {
  const bar = el("div.bar", el("i"), el("i"));
  bar.firstChild.style.flexGrow = train;
  bar.lastChild.style.flexGrow = validation;
  return byLine(0, el("div.split", bar, el("p", el("b", count(train)), "eğitim"), el("p", el("b", count(validation)), "doğrulama")));
}

export const MODELS = {
  logistic_regression: ["Logistic Regression", "kolonların ağırlıklı toplamı"],
  decision_tree: ["Decision Tree", "ardışık evet/hayır soruları"],
  random_forest: ["Random Forest", "100 ağacın ortak kararı"],
};

/** Üç modelin F1 skoru. working: o an eğitilen modelin adı. Hepsi bitince en iyisi seçilmiş görünür. */
export function models(results, working) {
  const names = Object.keys(MODELS);
  const best = !working && names.reduce((a, b) => (results[b].f1 > results[a].f1 ? b : a));
  const sentence = best ? `F1 skoru, en fazla 1. En yüksek: ${MODELS[best][0]}.` : "F1 skoru, en fazla 1.";
  return el("div.models", el("ul.screen", names.map((name) => {
    const [title, note] = MODELS[name], state = name === best ? ".best" : results[name] ? "" : name === working ? ".working" : ".waiting";
    return el("li" + state, el("b", title), el("span", name === working ? "eğitiliyor" : note), el("strong", results[name] ? decimal(results[name].f1) : ""));
  })), el("p.note", inLines(sentence)));
}

/** Doğrulamada model tek başınayken ve kurallarla birlikteyken yapılan hatalar. */
export const trade = ({ alone, together }) => byLine(2, el("div.trade", el("table.screen",
  el("thead", el("tr", el("th", "Doğrulamada"), el("th", "sadece model"), el("th", "hibrit"))),
  el("tbody", [["Kaçan saldırı", "missed"], ["Yanlış alarm", "false_alarm"]].map(([title, key]) =>
    el("tr", el("td", title), el("td", count(alone[key])), el("td", el("b", count(together[key])))))))));

/** 100 lamba, her biri bir bağlantı. Yanan lamba: sistem alarm verdi. */
export const lamps = (attacks, before, after) => byLine(1, el("section.lamps", el("p", before, el("b", String(attacks)), after),
  el("div.screen", Array.from({ length: 100 }, (_, i) => el(i < attacks ? "i.on" : "i")))));

/** Denenen bağlantının değerleri. Projedeki "-" servisi tanınmadı demek. */
export const connection = (values) => el("dl.connection.screen", Object.entries({ service: "servis", ...COLUMNS }).map(([name, meaning]) =>
  el("div", el("dt", meaning), el("dd", values[name] === "-" ? "tanınmadı" : cell(values[name])))));

/**
 * Karar cetveli: modelin verdiği saldırı olasılığına göre ne oluyor? hybrid.py bundan ibaret.
 * Olasılık verilirse ibre oraya gider. Sondaki sayı, o bölgeye karar veren satır.
 */
export function scale(probability) {
  const zones = [["normal", 30, "NORMAL", 2], ["unsure", 20, "Kurallar", 1], ["attack", 50, "SALDIRI", 0]];
  const node = el("div.scale", el("div.zones", zones.map(([name, width, title, line]) => {
    const zone = byLine(line, el("p." + name, el("span", title), el("i")));
    zone.style.flexBasis = width + "%";
    return zone;
  })), el("div.ticks", [0, 30, 50, 100].map((value) => { const tick = el("span", "%" + value); tick.style.left = value + "%"; return tick; })));
  if (probability === undefined) return node;
  const pointer = el("div.pointer", el("b", percent(probability, 1)));
  pointer.style.setProperty("--at", probability * 100 + "%");
  node.classList.add(probability > 0.5 ? "in-attack" : probability >= 0.3 ? "in-unsure" : "in-normal");
  node.prepend(pointer);
  return node;
}

/** Açılıştaki çizim: sistemimiz ağın neresinde duruyor? */
export function network() {
  const node = el("figure.network");
  const computer = (y) => `<g transform="translate(700 ${y})"><rect width="78" height="50" rx="4"/><path d="M39 50V62M22 62H56"/></g>`;
  const ports = Array.from({ length: 9 }, (_, i) => `<path class="full" d="M${352 + i * 20} 112h13v14h-3v3h-7v-3h-3z"/>`).join("");
  node.innerHTML = `<svg viewBox="0 0 860 470" role="img" aria-label="İnternetten gelen trafik ağ cihazından geçip bilgisayarlara gidiyor. Kopyası hibrit IDS'e geliyor. Sistem saldırı görürse uyarı veriyor.">
    <g class="wire">
      <circle cx="74" cy="121" r="50"/><ellipse cx="74" cy="121" rx="21" ry="50"/><path d="M24 121H124M32 93H116M32 149H116"/>
      <path d="M124 121H334M550 121H700M640 36V206M640 36H700M640 206H700"/>
      <rect x="334" y="92" width="216" height="58" rx="5"/>${computer(11)}${computer(96)}${computer(181)}
      <path class="copy" d="M442 150V288"/>
      <path d="M582 357H650"/>
    </g>
    <pattern id="mixed" width="9" height="10" patternUnits="userSpaceOnUse" patternTransform="skewX(-25)"><path class="normal" d="M0 0h4.5v10H0z"/><path class="attack" d="M4.500 0H9v10H4.500z"/></pattern>
    ${ports}
    <path class="full" d="M433 284h18l-9 16zM646 348v18l16-9z"/>
    <rect class="ours" x="302" y="302" width="280" height="112" rx="6"/>
    <g class="zones"><rect class="glass" x="322" y="366" width="240" height="30" rx="3"/><path class="normal" d="M328 380h66v10h-66z"/><path fill="url(#mixed)" d="M397 380h43v10h-43z"/><path class="attack" d="M443 380h113v10H443z"/><path class="needle" d="M-6 0H6L0 9Z"/></g>
    <g class="alarm"><rect x="664" y="326" width="172" height="62" rx="4"/><text x="750" y="366">SALDIRI</text></g>
    <rect class="packet" x="-7" y="-7" width="14" height="14" rx="2"/><rect class="packet second" x="-7" y="-7" width="14" height="14" rx="2"/>
    <g class="names"><text x="74" y="200">İnternet</text><text x="442" y="74">Ağ cihazı</text><text x="739" y="276">Bilgisayarlar</text><text x="750" y="416">Engellemez, uyarı verir</text>
      <text class="left" x="460" y="228">trafiğin kopyası</text><text class="title" x="322" y="346">Hibrit IDS</text>
      <text class="left" x="24" y="352">Canlı ağ yerine</text><text class="left" x="24" y="376">kaydedilmiş trafik</text><text class="left" x="24" y="400">kullanıyoruz.</text></g>
  </svg>`;
  return node;
}
