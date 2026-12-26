"use strict";
const $ = id => document.getElementById(id);
const { panels, display, cases, probe } = JSON.parse($("evidence").textContent);
const hard = "hard-pilot-local";
const familiar = "familiar-pilot-local";
const bridge = "bridge-pilot-local";
const format = n => n.toLocaleString("en-US");
const pct = n => n == null ? "n/a" : (n * 100).toFixed(2) + "%";
const shift = n => (n > 0 ? "+" : "") + (100 * n).toFixed(2) + " pp";
const frac = n => Number.isFinite(n) ? (n / 1000000).toFixed(6) : "∞";
const element = (name, text, cls) => {
  const el = document.createElement(name);
  if (text != null) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
function options(id, pairs) {
  const current = $(id).value;
  $(id).replaceChildren(...pairs.map(([key, label]) => new Option(label, key)));
  if (pairs.some(([key]) => key === current)) $(id).value = current;
}
function stat(caption, value, detail, cls) {
  const box = element("div", null, "measure");
  box.append(element("small", caption), element("strong", value, cls), element("small", detail));
  return box;
}
const descriptions = {
  [hard]: "Two reports and one precedence rule. Every complete layout is new. Individual sentences can recur within the calibration and test pool.",
  [familiar]: "The same facts, source identities, report order and fitted models as unseen wording. Each layout here appeared in training. Calibration is separate.",
  [bridge]: "The original generator on the new graphs and hidden states. The shorter notices require a fresh reader fit and calibration.",
  "pilot-local": "The historical sample uses different workflows. Read it as context. Only the fresh arms support matched language comparisons.",
  "hard-pilot-sim": "Fixed simulated errors on the new graphs. The readings ignore the wording. Timing is for lookup and planning.",
  "hard-pilot-encoder": "The local cheap reader and a frozen embedding encoder. The same pretrained weights serve all seeds."
};
function results() {
  const key = $("arm").value;
  const run = panels[key], data = run.seeds[$("seed").value];
  options("other", Object.keys(data.comparisons).map(p => [p,display[p]]));
  const other = $("other").value, c = data.comparisons[other];
  const a = data.policies.pair, b = data.policies[other];
  $("context").textContent = descriptions[key];
  $("contrast").replaceChildren(
    stat("Pair’s price saving", pct(c.saving), "95% interval " + c.interval.map(pct).join(" to ")),
    stat("Answered by pair", a.answers + " / " + run.n, "Coverage " + shift(c.coverage), c.coverage >= 0 ? "positive" : "negative"),
    stat("Wrong returns", a.bad + " vs " + b.bad, "Error rate " + shift(c.error), c.error > 0 ? "negative" : "positive"),
    stat("Paid reader accuracy", pct(data.reader.paid), "Cheap reader " + pct(data.reader.cheap))
  );
  $("caution").textContent = "Differences in percentage points (pp) subtract " + display[other].toLowerCase() +
    " from pair. A negative saving means pair spent more. Reader accuracy is per notice.";
  $("sample").textContent = run.n + " held-out workflows";
  const order = $("sort").value;
  const rows = Object.entries(data.policies);
  if (order !== "default") rows.sort(([,x],[,y]) => (x[order]-y[order])*(order === "coverage" ? -1 : 1));
  $("operating").replaceChildren(...rows.map(([name, row]) => {
    const tr = element("tr", null, name === "pair" ? "focus" : name === other ? "comp" : "");
    const cover = element("td", null, "cover");
    const bg = element("span", null, "bar");
    const bar = element("i");
    bar.style.width = (row.coverage * 100) + "%";
    bg.append(bar);
    cover.append(bg, element("span", (row.coverage * 100).toFixed(1) + "%"));
    tr.append(element("td",display[name]), element("td",format(row.price_sum)), cover,
      element("td",row.bad), element("td",pct(row.conditional)), element("td",row.reads.toFixed(2)),
      element("td",row.paid_calls.toFixed(2)), element("td",row.time.toFixed(3)));
    return tr;
  }));
  $("units").textContent = "Items, paid calls and time are means per request, including abstentions. " +
    (key === "hard-pilot-sim" ? "Timing excludes model inference." : "One batch can read several items in one call.");
  $("matchCaption").textContent = "Seed " + $("seed").value +
    " · Each fit is evaluated on the same 256 fresh graphs and hidden states, with 1,149 test notices.";
  $("matched").replaceChildren(...[bridge, familiar, hard].map(arm => {
    const tr = element("tr", null, arm === key ? "focus" : "");
    const fit = panels[arm].seeds[$("seed").value], row = fit.policies.pair;
    tr.append(...[panels[arm].name,fit.reader_errors,row.price_sum,row.answers,row.bad,
      fit.policies.entropy.price_sum].map(v => element("td",typeof v === "number" ? format(v) : v)));
    return tr;
  }));
  $("source").replaceChildren("Run ",element("code",run.id),"  ·  Dataset root " + run.root +
    "  ·  Decision margin, zero tolerance. Intervals condition on one fitted pipeline.");
}

const nameOf = answer => answer.kind === "PATH" ? answer.path.join(" → ") : answer.kind;
function formatLiterals(literals, joiner) {
  return literals.map(x => x.startsWith("-") ? "¬" + x.slice(1) : x).join(joiner);
}
function routes(data, reveal) {
  const condition = data.cnf.map(c => "(" + formatLiterals(c, " or ") + ")").join(" and ");
  $("clauses").textContent = (condition ? "Valid worlds require " + condition + ". " : "Every assignment is allowed. ") +
    "¬ means disabled. Each route needs every listed condition.";
  $("availability").textContent = reveal ? "In truth" : "";
  $("routes").replaceChildren(...data.paths.map(path => {
    const tr = element("tr");
    const status = path.valid ? "optimal" : path.feasible ? "costlier" : "blocked";
    tr.append(element("td",path.name.join(" → ")),element("td",path.cost),
      element("td",formatLiterals(path.guards," + ") || "none"),element("td",reveal ? status : ""));
    return tr;
  }));
}
let step = 0;
function updateCase(reset = true) {
  const key = $("case").value;
  const run = $("variant").value;
  const policy = $("policy").value;
  const data = cases[key];
  const arm = data.arms[run];
  const result = arm.policies[policy];
  const points = result.points;
  const exit = result.stop ?? points.length - 1;
  if (reset) {
    step = exit;
    $("truth").checked = false;
  }
  const reveal = $("truth").checked;
  const pt = points[step];
  const charges = points.slice(0,step+1).flatMap(x => x.add);
  const spent = charges.reduce((v,[,a]) => v + a, 0);
  $("key").textContent = key;
  $("factNote").textContent = "Probability enabled";
  $("notices").replaceChildren(...data.facts.map((fact,j) => {
    const article = element("article");
    const title = element("div",null,"row");
    const paid = charges.some(([id]) => fact === id);
    title.append(element("strong",fact + " · price " + data.prices[j]),
      element("span",(paid ? "Paid " : "Cheap ") + pct(pt.p[j]/1000000),paid ? "pill paid" : "pill"));
    article.append(title,element("p",arm.text[j]));
    if (reveal) {
      const correct = (pt.p[j] >= 500000) === (data.truth[j] === "1");
      article.append(element("div","Actual state " + (data.truth[j] === "1" ? "enabled" : "disabled") +
        (correct ? " · estimate agrees" : " · estimate disagrees"),correct ? "positive" : "negative"));
    }
    return article;
  }));
  $("steps").replaceChildren(...points.map((p,i) => {
    const label = i === 0 ? "Start" : p.add.length > 1 ? "Batch" : p.add[0][0];
    const node = element("button",label,i > exit ? "later" : "");
    node.setAttribute("aria-current",String(i === step));
    node.onclick = () => {
      step = i;
      updateCase(false);
      $("steps").children[i].focus({preventScroll:true});
    };
    return node;
  }));
  const future = step > exit;
  const final = step === exit;
  const current = step === 0 ? "Initial estimates" : (future ? "Hypothetical" : "Paid") + " reading";
  $("current").textContent = current;
  $("cursor").textContent = "Step " + step + " of " + (points.length - 1);
  $("charge").textContent = future ? "Live exit at step " + exit + " · " + result.price + " credits charged" :
    charges.length + " of " + data.facts.length + " facts read again · " + spent + " credits spent";
  $("path").textContent = "Candidate " + nameOf(pt.candidate);
  $("fill").style.width = (Number.isFinite(pt.margin) ? pt.margin/10000 : 100) + "%";
  $("tick").style.left = (Number.isFinite(result.cutoff) ? result.cutoff/10000 : 100) + "%";
  $("margin").textContent = "Margin " + frac(pt.margin);
  $("cutoff").textContent = "Cutoff " + frac(result.cutoff);
  const earlyBatch = policy === "read_all" && step === 0;
  const info = future ? "After exit. The deployed policy never saw this response." :
    earlyBatch ? "Batch reading requires every paid estimate before a decision." :
    !final ? "Continue. The margin must be strictly greater than the cutoff." :
    result.stop === null ? "Abstain. All available readings have been used without crossing the cutoff." :
    "Return " + nameOf(result.decision) + ". The margin exceeds the cutoff.";
  $("decision").textContent = info;
  $("decision").className = final && result.stop === null ? "warning" : "";
  $("verdict").textContent = "";
  $("scope").textContent = pt.witness ? "A closest rejecting world is " + pt.witness + ". Bits follow the fact order shown." :
    "Every allowed world accepts the candidate.";
  if (reveal) {
    const status = data.truth;
    const one = pt.candidate.kind === "NO_PLAN" ? !data.paths.some(p => p.feasible) :
      data.paths.some(p => p.valid && p.name.join(",") === pt.candidate.path.join(","));
    $("verdict").textContent = "World " + status + (one ? " accepts the candidate." : " rejects the candidate.") +
      (final && result.error ? " Returned error " + result.error + "." : "");
    $("verdict").className = one ? "positive" : "negative";
  }
  routes(data,reveal);
  $("command").textContent = "python -m aletheia replay --run runs/" + run + " --case " + key +
    " --system 11/base/" + policy + " --json";
}
options("arm",Object.entries(panels).map(([key,v])=>[key,v.name]));
options("case",Object.entries(cases).map(([key,v])=>[key,v.name]));
options("variant",[hard,familiar,bridge].map(id => [id,panels[id].name]));
options("policy",["pair","entropy","voi","voi2","margin","read_all"].map(id=>[id,display[id]]));
for (const id of ["arm","seed","other","sort"]) $(id).onchange = results;
for (const id of ["case","variant","policy"]) $(id).onchange = () => updateCase();
$("truth").onchange = () => updateCase(false);
results();
updateCase();

function showEdit(selected) {
  const reading = probe[selected];
  const state = reading.label ? "enabled" : "disabled";
  const sentences = reading.text.split(". ");
  $("probeWords").replaceChildren(sentences[0] + ". " + sentences[1] + ". ", element("mark",sentences[2]));
  $("probeVerdict").textContent = "The " + reading.authority + " wins. The correct answer is " + state + ".";
  $("readings").replaceChildren(...[["cheap","Cheap"],["bigram","Bigram"],["paid","Paid"]].map(([key,name])=>{
    const v = reading.values[key] / 1000000;
    const block = element("div");
    const label = element("div",null,"row");
    const correct = (v >= .5) === Boolean(reading.label);
    label.append(element("strong",name),element("small",pct(v) + (correct ? " · correct" : " · wrong"),correct ? "positive" : "negative"));
    const bar = element("div",null,"gauge");
    const fill = element("i");
    fill.style.width = v*100 + "%";
    fill.style.backgroundColor = correct ? "var(--teal)" : "var(--rust)";
    bar.append(fill);
    block.append(label,bar);
    return block;
  }));
  Array.from($("probeButtons").children).forEach((node,i) => {
    node.setAttribute("aria-pressed",String(i===selected));
    node.onclick = () => showEdit(i);
  });
}
showEdit(0);
