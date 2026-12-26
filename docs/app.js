"use strict";

const language = new URLSearchParams(location.search).get("lang") || navigator.language;
const fr = /^fr(-|$)/i.test(language);
const locale = fr ? "fr-FR" : "en-US";
const byId = id => document.getElementById(id);
const number = (value, digits = 0) => value.toLocaleString(locale, {
  minimumFractionDigits: digits, maximumFractionDigits: digits
});
const percent = (value, digits = 2) => number(value * 100, digits) + (fr ? " %" : "%");
const copy = {
  skip: "Essayer l’exemple",
  explorer: "Résultats",
  kicker: "Étude pilote · Planification",
  title: "À quelle consigne se fier ?",
  lead: "Pour exporter un fichier, il faut savoir si le format snow est autorisé. Deux sources se contredisent. Lisez la règle, faites votre choix et comparez votre réponse à celle du modèle.",
  cost: "Combien coûtent les vérifications ? ↓",
  example: "Peut-on utiliser le format snow ?",
  original: "Original",
  reverse: "Inverser la priorité",
  rename: "Échanger les noms",
  allow: "Autoriser",
  block: "Bloquer",
  flipped: "réponses du modèle ont changé après inversion de la priorité",
  sample: "256 scénarios synthétiques · Modèle local · Graine 11",
  resultTitle: "Moins de vérifications, plus d’erreurs ?",
  design: "Chaque stratégie part des mêmes estimations et peut payer pour relire une consigne. Elle peut proposer un plan, conclure qu’aucun plan ne convient ou s’abstenir. Même en cas d’abstention, chaque relecture compte.",
  metric: "Comparer les stratégies selon",
  credits: "Le coût total en crédits",
  answers: "Le nombre de réponses",
  bad: "Le nombre d’erreurs",
  conditional: "Le taux d’erreur parmi les réponses",
  time: "Le temps moyen par requête",
  limit: "Sur cet essai, anticiper une étape a coûté un peu moins cher que séparer les scénarios. L’ordre change selon la graine. Parmi ces six stratégies, la lecture en un seul lot a été la plus rapide sur ce processeur. Aucune stratégie ne l’emporte systématiquement.",
  replay: "Rejouer une décision en anglais →",
  report: "Lire le rapport en anglais ↗",
  offline: "Résultats enregistrés · Aucun appel à un modèle ou à une API externe",
  reproduce: "Reproduire l’étude ↗"
};

document.documentElement.lang = fr ? "fr" : "en";
document.querySelector(".languages a[lang=" + document.documentElement.lang + "]").setAttribute("aria-current", "page");
if (fr) {
  document.title = "Selective Reading · " + copy.title;
  document.querySelectorAll("[data-copy]").forEach(node => { node.textContent = copy[node.dataset.copy]; });
  byId("edits").setAttribute("aria-label", "Consigne");
}

const edits = Array.from(document.querySelectorAll("#edits button"));
const answers = Array.from(document.querySelectorAll(".actions button"));
const hints = fr ? [
  "Consigne d’origine, en anglais.",
  "Seul l’ordre de priorité de la dernière phrase change.",
  "Les deux noms sont échangés partout dans le texte d’origine."
] : [
  "The original notice from the pilot.",
  "Only the priority rule in the last sentence changes.",
  "Both source names are swapped throughout the original."
];
let current;
function showNotice(index) {
  current = observations.probe[index];
  edits.forEach((button, i) => button.setAttribute("aria-pressed", String(index === i)));
  answers.forEach(button => button.setAttribute("aria-pressed", "false"));
  byId("feedback").hidden = true;
  byId("hint").textContent = hints[index];
  byId("notice").textContent = current.text;
}

function reveal(button) {
  answers.forEach(option => option.setAttribute("aria-pressed", String(option === button)));
  const correct = Number(button.dataset.label) === current.label;
  const list = current.authority === "list";
  const probability = current.values.paid / 1000000;
  const allowed = probability >= 0.5;
  const result = fr ? (correct ? "Exact. " : "Pas cette fois. ") : (correct ? "Correct. " : "Try again. ");
  const source = fr ? (list ? "La liste" : "Le mémo") : (list ? "The list" : "The memo");
  const label = fr ? (current.label ? "autorise" : "interdit") : (current.label ? "allows" : "blocks");
  byId("answer").textContent = result + source + (fr ? " fait foi et " : " takes priority and ")
    + label + (fr ? " ce format." : " this format.");
  byId("prediction").textContent = fr
    ? "Après relecture, le modèle " + (allowed ? "autorise" : "bloque") + " le format. Il estime à " + percent(probability, 1) + " la probabilité que le format soit autorisé."
    : "After the paid reading, the model " + (allowed ? "allows" : "blocks") + " the format. It estimates a " + percent(probability, 1) + " chance that the format is allowed.";
  byId("feedback").hidden = false;
}

edits.forEach((button, i) => button.addEventListener("click", () => showNotice(i)));
answers.forEach(button => button.addEventListener("click", () => reveal(button)));
showNotice(0);
const { changes, conflicts, correct, methods, comparison, requests } = observations;
byId("fraction").textContent = number(changes) + (fr ? " sur " : " of ") + number(conflicts);
byId("binding").textContent = fr
  ? "Pour ces consignes contradictoires sans indication de date, la bonne réponse changeait à chaque fois. Le modèle n’a donné les deux bonnes réponses que dans " + correct + " cas. Ce diagnostic a été conçu après le pilote."
  : "For these conflicting notices without time labels, the right answer always flipped. The reader got both versions right just " + correct + " times. This diagnostic was designed after the pilot.";

const labels = fr ? {
  entropy: "Incertitude par crédit", pair: "Séparation des scénarios",
  voi: "Anticiper une étape", voi2: "Anticiper deux étapes",
  margin: "Gain de marge attendu", read_all: "Tout lire en un lot"
} : {
  entropy: "Uncertainty per credit", pair: "Pair separation",
  voi: "One-step lookahead", voi2: "Two-step lookahead",
  margin: "Expected margin gain", read_all: "Read all in one batch"
};
const notes = fr ? {
  price_sum: "Les crédits représentent un coût de lecture simulé. Chaque relecture coûte de 1 à 3 crédits.",
  answers: "Nombre de décisions rendues, correctes ou non, sur " + requests + " requêtes.",
  bad: "Nombre de mauvaises décisions sur " + requests + " requêtes. Les abstentions ne sont pas des erreurs.",
  conditional: "Nombre de mauvaises décisions divisé par le nombre de réponses. Les abstentions sont exclues.",
  time: "Temps moyen mesuré en millisecondes sur un seul processeur, abstentions comprises."
} : {
  price_sum: "Reading credits are synthetic. Each extra reading costs 1 to 3 credits.",
  answers: "Decisions returned out of " + requests + " requests, including wrong answers.",
  bad: "Wrong decisions out of " + requests + " requests. Abstentions do not count as errors.",
  conditional: "Wrong decisions divided by the number of answers. Abstentions are excluded.",
  time: "Mean measured milliseconds per request on one CPU, including abstentions."
};
function draw() {
  const metric = byId("metric").value;
  const max = Math.max(...Object.values(methods).map(row => row[metric]));
  const fragment = document.createDocumentFragment();
  for (const [method, name] of Object.entries(labels)) {
    const value = methods[method][metric];
    const line = document.createElement("li");
    line.className = method;
    const bar = document.createElement("span");
    bar.setAttribute("aria-hidden", "true");
    const fill = document.createElement("i");
    fill.style.width = (100 * value / max) + "%";
    bar.append(fill);
    const result = document.createElement("strong");
    result.textContent = metric === "time" ? number(value, 3) + " ms"
      : metric === "conditional" ? percent(value) : number(value);
    line.append(name, bar, result);
    fragment.append(line);
  }
  byId("bars").replaceChildren(fragment);
  byId("units").textContent = notes[metric];
}
byId("metric").addEventListener("change", draw);
draw();
const delta = key => number(methods.pair[key] - methods.entropy[key]);
const range = comparison.interval.map(value => percent(value)).join(fr ? " à " : " to ");
byId("comparison").textContent = fr
  ? "En distinguant les scénarios qui conduisent à des décisions différentes, on a dépensé " + percent(comparison.saving) + " de moins qu’en ciblant l’incertitude par crédit. L’intervalle bootstrap apparié à 95 % va de " + range + ". On obtient " + delta("answers") + " réponses et " + delta("bad") + " erreurs de plus."
  : "Separating scenarios that disagree on the plan saved " + percent(comparison.saving) + " against uncertainty per credit. The paired 95% bootstrap interval spans " + range + ". It returned " + delta("answers") + " more answers and made " + delta("bad") + " more mistakes.";
