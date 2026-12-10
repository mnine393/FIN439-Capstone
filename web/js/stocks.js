// Stocks: company values from the DCF, the Tesla model from Project 1, and the suggested portfolio change.
// Every number on this page comes from the Compass service. The page only formats and arranges it.
import { escapeHtml, money, percent } from "./format.js";
import { errorCard, skeleton, table } from "./ui.js";

const DEFAULT_TICKERS = ["TSLA", "NVDA", "LLY", "GOOGL", "JPM", "NKE"];
const STORE_KEY = "compass.stocks.v1";
const DISCOUNT_RULE = 0.8;

const STATUS = {
  ok: ["ok", "Valued"],
  not_suitable: ["neutral", "Not suitable"],
  data_unavailable: ["caution", "Data unavailable"],
  invalid: ["bad", "Invalid"],
};

function loadTickers() {
  try {
    const saved = JSON.parse(window.localStorage.getItem(STORE_KEY) ?? "null");
    if (Array.isArray(saved) && saved.length) return saved;
  } catch (error) { /* private window or blocked storage: use the defaults */ }
  return [...DEFAULT_TICKERS];
}

function saveTickers(tickers) {
  try {
    window.localStorage.setItem(STORE_KEY, JSON.stringify(tickers));
  } catch (error) { /* not saved; the page still works */ }
}

function parseTickers(text) {
  const tickers = String(text).toUpperCase().split(/[\s,]+/).map((part) => part.trim()).filter(Boolean);
  return [...new Set(tickers)].slice(0, 15);
}

async function post(path, body) {
  let response;
  try {
    response = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch (error) {
    throw new Error("The Compass service is not reachable. Start it with: python run.py");
  }
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = payload?.detail;
    const message = Array.isArray(detail) ? detail.map((item) => item.msg).join("; ") : detail;
    const error = new Error(message ?? `The request failed (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  return payload;
}

function dollars(value) {
  return value == null || Number.isNaN(value) ? "not known" : money(value, true);
}

function statusBadge(status) {
  const [tone, label] = STATUS[status] ?? ["neutral", status ?? "unknown"];
  return `<span class="badge ${tone === "ok" ? "approve" : tone === "bad" ? "oppose" : tone === "caution" ? "conditions" : "neutral"}">${escapeHtml(label)}</span>`;
}

/** The base value Compass would use: Project 1 for Tesla, otherwise the basic DCF's base scenario. */
function baseValue(item) {
  if (item.ticker === "TSLA" && item.primary) return item.primary.base_fcfe_value_per_share;
  const base = item.scenarios?.base;
  return base?.status === "ok" ? base.value_per_share : null;
}

function priceOf(item) {
  if (item.ticker === "TSLA" && item.compass_basic_dcf?.price) return item.compass_basic_dcf.price;
  return item.price ?? null;
}

function scenarioValue(item, name) {
  const scenario = item.scenarios?.[name];
  if (!scenario) return "—";
  return scenario.status === "ok" ? dollars(scenario.value_per_share) : escapeHtml(scenario.status);
}

function reviewCell(item) {
  if (item.ticker === "TSLA" && item.primary) return `<span class="chip unknown"><span class="mark">i</span><span>Project 1 model</span></span>`;
  if (item.status !== "ok") return "—";
  return item.review_required
    ? `<span class="chip fail"><span class="mark">!</span><span>Needs Miles's review</span></span>`
    : `<span class="chip pass"><span class="mark">✓</span><span>No review flag</span></span>`;
}

function summaryRows(items) {
  return items.map((item) => {
    const price = priceOf(item);
    const base = baseValue(item);
    const ratio = price && base > 0 ? price.value / base : null;
    const passes = ratio != null ? ratio <= DISCOUNT_RULE : null;
    const isTesla = item.ticker === "TSLA" && item.primary;
    return [
      `<a href="#stock-${escapeHtml(item.ticker)}"><b>${escapeHtml(item.ticker)}</b></a><div class="muted" style="font-size:12.5px">${escapeHtml(item.company ?? "")}</div>`,
      statusBadge(item.status),
      price ? `${dollars(price.value)}<div class="muted" style="font-size:12px">${escapeHtml(price.date ?? "")}</div>` : "—",
      isTesla ? "—" : scenarioValue(item, "low"),
      base != null ? `<b>${dollars(base)}</b>${isTesla ? `<div class="muted" style="font-size:12px">Project 1, FCFE</div>` : ""}` : "—",
      isTesla ? "—" : scenarioValue(item, "high"),
      ratio != null ? percent(ratio, 0) : "—",
      passes == null ? "—" : passes ? `<span class="chip pass"><span class="mark">✓</span><span>Passes</span></span>` : `<span class="chip fail"><span class="mark">✕</span><span>Fails</span></span>`,
      reviewCell(item),
    ];
  });
}

function sourcesTable(item) {
  const latest = item.inputs?.latest ?? {};
  const rows = [];
  const add = (label, source) => {
    if (!source) return;
    const accession = source.accession_number ?? "";
    const cik = (item.inputs?.cik ?? "").replace(/^0+/, "");
    const link = accession && cik
      ? `<a href="https://www.sec.gov/Archives/edgar/data/${cik}/${accession.replace(/-/g, "")}/" target="_blank" rel="noopener">${escapeHtml(accession)}</a>`
      : escapeHtml(accession || "—");
    const value = source.unit === "shares" ? Number(source.value).toLocaleString("en-US") : dollars(source.value);
    rows.push([escapeHtml(label), value, escapeHtml(source.tag ?? ""), escapeHtml(source.period_end ?? ""), escapeHtml(source.filing_date ?? ""), link]);
  };
  add("Revenue", latest.revenue);
  add("Operating income", latest.operating_income);
  add("Pretax income", latest.pretax_income);
  add("Income tax", latest.income_tax);
  add("Diluted shares", latest.diluted_shares);
  (item.inputs?.cash?.parts ?? []).forEach((part) => add(`Cash: ${part.tag}`, part));
  (item.inputs?.debt?.parts ?? []).forEach((part) => add(`Debt: ${part.tag}`, part));
  if (item.inputs?.equity?.equity) add("Equity", item.inputs.equity.equity);
  if (item.inputs?.equity?.noncontrolling_interest?.tag !== "not_reported") add("Noncontrolling interest", item.inputs?.equity?.noncontrolling_interest);
  if (!rows.length) return `<p class="muted">No source records were returned.</p>`;
  return table([{ label: "Input" }, { label: "Value", num: true }, { label: "SEC label" }, { label: "Period" }, { label: "Filed" }, { label: "Filing" }], rows);
}

function assumptionsTable(item) {
  const a = item.assumptions ?? {};
  const w = item.wacc_components ?? {};
  const overrides = new Set(a.user_overrides ?? []);
  const label = (key) => (overrides.has(key) ? " (your override)" : "");
  const rows = [
    ["Starting revenue growth (years 1-5)", percent(a.starting_growth, 1) + label("starting_growth"), "History, limited to 0% to 15%"],
    ["Operating margin", percent(a.margin, 1) + label("margin"), "History: average of up to 5 years"],
    ["Tax rate", percent(a.tax_rate, 1) + label("tax_rate"), `History, limited to 15% to 30% (reported ${percent(w.tax_rate_raw, 1)})`],
    ["Sales to invested capital", a.sales_to_capital?.toFixed(2) ?? "—", "History: latest year"],
    ["Long-term growth", percent(a.terminal_growth, 1) + label("terminal_growth"), "Judgment"],
    ["Long-run return on new investment", percent(a.terminal_return_on_capital, 1), "Miles's rule: halfway between today's return on capital and WACC, so part of the company's edge lasts"],
    ["Beta (adjusted)", `${w.adjusted_beta?.toFixed(2) ?? "—"} (raw ${w.raw_beta?.toFixed(2) ?? "—"}, ${w.beta_history?.months ?? "?"} months)`, "History against VT, adjusted toward 1"],
    ["10-year Treasury yield", `${percent(w.risk_free, 2)} (${escapeHtml(w.yield_dates?.GS10 ?? "")})`, "FRED, as known on the date"],
    ["Equity risk premium", percent(w.equity_risk_premium, 1), "Judgment, shared with Compass"],
    ["Cost of equity", percent(w.cost_of_equity, 2), "Treasury yield + beta × premium"],
    ["After-tax cost of debt", percent(w.cost_of_debt_after_tax, 2), `Baa yield (${escapeHtml(w.yield_dates?.BAA ?? "")}) after tax`],
    ["WACC", `<b>${percent(w.wacc, 2)}</b>`, "Mixed history and judgment"],
  ];
  return table([{ label: "Assumption" }, { label: "Value", num: true }, { label: "Where it comes from" }],
    rows.map(([name, value, basis]) => [escapeHtml(name), value, escapeHtml(basis)]));
}

function bridgeTable(item) {
  const bridge = item.scenarios?.base?.bridge;
  if (!bridge) return "";
  return table([{ label: "Base case, $ millions" }, { label: "Value", num: true }], [
    ["Enterprise value", Math.round(bridge.enterprise_value_millions).toLocaleString("en-US")],
    ["Less debt", `−${Math.round(bridge.debt_millions).toLocaleString("en-US")}`],
    ["Less noncontrolling interest", `−${Math.round(bridge.noncontrolling_interest_millions).toLocaleString("en-US")}`],
    ["Plus cash and short-term investments", `+${Math.round(bridge.cash_millions).toLocaleString("en-US")}`],
    ["<b>Equity value</b>", `<b>${Math.round(bridge.equity_value_millions).toLocaleString("en-US")}</b>`],
  ]);
}

function sensitivityTable(item) {
  const grid = item.wacc_terminal_growth_table;
  if (!grid?.cells?.length) return "";
  const lookup = new Map(grid.cells.map((cell) => [`${cell.wacc}|${cell.terminal_growth}`, cell.value_per_share]));
  const headers = [{ label: "WACC" }, ...grid.terminal_growth_values.map((g) => ({ label: `Growth ${percent(g, 1)}`, num: true }))];
  const rows = grid.wacc_values.map((wacc) => [
    `<b>${percent(wacc, 0)}</b>`,
    ...grid.terminal_growth_values.map((growth) => {
      const value = lookup.get(`${wacc}|${growth}`);
      return typeof value === "number" ? dollars(value) : escapeHtml(value ?? "—");
    }),
  ]);
  return `${table(headers, rows)}<p class="caption">Base-case value per share. Long-run return on new investment:
    ${escapeHtml(grid.terminal_return_on_capital_rule ?? "")}. "invalid" means WACC is less than 2 points above growth.</p>`;
}

function impliedGrowthLine(item) {
  const implied = item.market_implied_starting_growth;
  if (implied === undefined) return "";
  const text = typeof implied === "number"
    ? `To justify today's price with everything else unchanged, revenue would need to grow about ${percent(implied, 1)} a year for five years.`
    : (Number(item.price_relative_to_value?.base) > 1)
      ? "To justify today's price, revenue would need to grow more than 30% a year for five years (the highest rate tested)."
      : `Growth rate implied by today's price: ${implied}.`;
  return `<p class="muted">${escapeHtml(text)}</p>`;
}

function missingOutputs(item) {
  const missing = [];
  if (!item.price_relative_to_value) missing.push("price compared with each value");
  if (!item.wacc_terminal_growth_table) missing.push("the WACC and long-term growth table");
  if (item.market_implied_starting_growth === undefined) missing.push("the growth rate the market price implies");
  return missing.length
    ? `<div class="banner caution" style="margin-top:12px"><span>!</span><span>Not available yet: ${escapeHtml(missing.join(", "))}.</span></div>` : "";
}

// Show large raw amounts in messages (for example 26302000000.0) as "$26.3 billion".
function readableNumbers(line) {
  return String(line).replace(/-?\b\d{7,}(?:\.\d+)?\b/g, (text) => {
    const n = Number(text);
    return Math.abs(n) >= 1e9 ? `$${(n / 1e9).toFixed(1)} billion` : `$${(n / 1e6).toFixed(1)} million`;
  });
}

function listBox(title, lines, tone) {
  if (!lines?.length) return "";
  return `<div class="banner ${tone}" style="margin-top:12px"><span>${tone === "caution" ? "!" : "i"}</span><span><b>${escapeHtml(title)}</b>
    <ul style="margin:6px 0 0;padding-left:18px">${lines.map((line) => `<li>${escapeHtml(readableNumbers(line))}</li>`).join("")}</ul></span></div>`;
}

const COMPARE_PERCENT = new Set(["risk_free", "equity_risk_premium", "cost_of_equity", "wacc"]);

function compareValue(name, value) {
  if (typeof value === "number") {
    if (COMPARE_PERCENT.has(name)) return `${(value * 100).toFixed(2)}%`;
    if (name === "price") return dollars(value);
    if (name.endsWith("_millions")) return `${value.toLocaleString("en-US")} million`;
    return value.toLocaleString("en-US");
  }
  if (Array.isArray(value)) return value.length ? value.join(", ") : "none";
  return value === null || value === undefined ? "—" : String(value);
}

function compareCell(name, side) {
  if (side === null || side === undefined) return "—";
  if (typeof side !== "object" || Array.isArray(side)) return escapeHtml(compareValue(name, side));
  const main = escapeHtml(compareValue(name, side.value));
  const date = side.as_of ?? side.date;
  const notes = [date ? `as of ${date}` : "", side.reason ?? "", side.source ?? "", side.method ?? side.basis ?? ""].filter(Boolean);
  return `<b>${main}</b>${notes.length ? `<br><span class="muted" style="font-size:13px">${escapeHtml(notes.join(" · "))}</span>` : ""}`;
}

function teslaCard(item) {
  const p = item.primary;
  const scenarios = Object.entries(p.scenarios ?? {}).map(([name, value]) => [escapeHtml(name), dollars(value)]);
  const comparison = Object.entries(item.comparison ?? {}).map(([name, row]) => [
    escapeHtml(name.replace(/_/g, " ").replace(/\bwacc\b/, "weighted average cost of capital")), compareCell(name, row.project_one), compareCell(name, row.compass),
    row.material ? `<span class="chip fail"><span class="mark">!</span><span>Material</span></span>` : "—",
  ]);
  const basic = item.compass_basic_dcf ?? {};
  return `<div class="card stack" id="stock-TSLA">
    <div class="card-head"><h3>TSLA · Tesla</h3>${statusBadge(item.status)}</div>
    <p>The Tesla value comes from the detailed <b>Project 1 model</b>, valued on ${escapeHtml(p.valuation_date)}.
      Base value per share: <b>${dollars(p.base_fcfe_value_per_share)}</b> (FCFE) and ${dollars(p.base_fcff_value_per_share)} (FCFF).</p>
    ${table([{ label: "Project 1 case" }, { label: "Value per share", num: true }], scenarios)}
    <p class="muted">Basic DCF for Tesla: ${escapeHtml(basic.status ?? "—")}${basic.reason ? ` (${escapeHtml(basic.reason)})` : ""}.</p>
    <details class="more"><summary>Compare the Project 1 model with Compass (${item.compatible ? "compatible" : "not compatible"})</summary>
      <p class="muted" style="margin-top:8px">The two components use different inputs. Rows marked "Material" are differences big
        enough to matter. Neither side's values are changed.</p>
      ${comparison.length ? table([{ label: "Input" }, { label: "Project 1" }, { label: "Compass" }, { label: "" }], comparison) : "<p>No comparison was returned.</p>"}
    </details>
  </div>`;
}

function companyCard(item) {
  if (item.ticker === "TSLA" && item.primary) return teslaCard(item);
  if (item.status !== "ok") {
    return `<div class="card" id="stock-${escapeHtml(item.ticker)}"><div class="card-head"><h3>${escapeHtml(item.ticker)}</h3>${statusBadge(item.status)}</div>
      <p>${escapeHtml(item.reason ?? "No reason was returned.")}</p></div>`;
  }
  return `<div class="card stack" id="stock-${escapeHtml(item.ticker)}">
    <div class="card-head"><h3>${escapeHtml(item.ticker)} · ${escapeHtml(item.company ?? "")}</h3>${statusBadge(item.status)}</div>
    <p class="muted">Fiscal year ended ${escapeHtml(item.fiscal_year_end ?? "")}. Price ${dollars(item.price?.value)} on ${escapeHtml(item.price?.date ?? "")}
      (${escapeHtml(item.price?.basis ?? "")}).</p>
    ${table([{ label: "Scenario" }, { label: "Value per share", num: true }, { label: "Terminal value share of enterprise value", num: true }],
      ["low", "base", "high"].map((name) => {
        const s = item.scenarios?.[name] ?? {};
        return [escapeHtml(name), s.status === "ok" ? dollars(s.value_per_share) : escapeHtml(s.status ?? "—"),
          s.terminal_value_share_of_enterprise_value != null ? percent(s.terminal_value_share_of_enterprise_value, 0) : "—"];
      }))}
    ${listBox("Needs Miles's review before Compass can use this value", item.review_reasons, "caution")}
    ${listBox("Warnings", item.warnings, "info")}
    ${missingOutputs(item)}
    ${impliedGrowthLine(item)}
    <details class="more"><summary>Assumptions</summary>${assumptionsTable(item)}</details>
    <details class="more"><summary>How the base value changes with WACC and long-term growth</summary>${sensitivityTable(item)}</details>
    <details class="more"><summary>From enterprise value to equity value</summary>${bridgeTable(item)}</details>
    <details class="more"><summary>Where each number comes from (SEC filings)</summary>${sourcesTable(item)}</details>
  </div>`;
}

function allocationText(weights) {
  return Object.entries(weights ?? {}).filter(([, w]) => w > 0).map(([t, w]) => `${t} ${percent(w, 1)}`).join(" · ");
}

function suggestionHtml(result) {
  const addNothing = String(result.action ?? "").toLowerCase() === "add nothing";
  const rows = (result.assessments ?? []).map((row) => [
    `<b>${escapeHtml(row.ticker)}</b>`,
    row.price_value_ratio != null ? percent(row.price_value_ratio, 0) : "—",
    escapeHtml(row.review_status ?? "—"),
    escapeHtml(String(row.ai_check_status ?? "—").replace(/_/g, " ")),
    `<b>${row.limit != null ? percent(row.limit, 1) : "—"}</b>`,
    escapeHtml((row.reasons_below_5_percent ?? []).join("; ") || "—"),
  ]);
  const checks = (result.rule_checks ?? []).map((check) => (
    `<span class="chip ${check.pass ? "pass" : "fail"}"><span class="mark">${check.pass ? "✓" : "✕"}</span><span>${escapeHtml(check.rule)}</span></span>`)).join("");
  const backtest = result.backtest ?? {};
  const backtestRows = ["current", "proposed"].filter((key) => backtest[key]).map((key) => [
    key === "current" ? "Current portfolio" : "Suggested portfolio",
    dollars(backtest[key].ending_value), percent(backtest[key].worst_drop, 1),
  ]);
  return `<div class="card stack">
    <div class="card-head"><h3>${addNothing ? "Suggestion: add nothing" : `Suggestion: ${escapeHtml(result.action ?? "")}`}</h3>
      <span class="badge ${addNothing ? "neutral" : "approve"}">${escapeHtml(result.action ?? "")}</span></div>
    ${addNothing ? `<p>${escapeHtml(result.add_nothing_reason ?? "")} The portfolio stays as it is.</p>` : ""}
    <div class="grid cols-2">
      <div><p class="group-title">Current</p><p>${escapeHtml(allocationText(result.current_allocation))}</p></div>
      <div><p class="group-title">Suggested</p><p>${escapeHtml(allocationText(result.proposed_allocation))}</p></div>
    </div>
    ${rows.length ? table([{ label: "Ticker" }, { label: "Price ÷ base", num: true }, { label: "Filing review" }, { label: "AI filing check" },
      { label: "Limit", num: true }, { label: "Why the limit is below 5%" }], rows) : ""}
    ${backtestRows.length ? table([{ label: "Backtest" }, { label: "Ending value of $100 million", num: true }, { label: "Worst drop", num: true }], backtestRows) : ""}
    <details class="more"><summary>Rule checks</summary><div class="chips row" style="margin-top:8px">${checks}</div></details>
    <p class="muted">${escapeHtml(result.statement ?? "Model results under the rules Miles adopted for testing; education, not investment advice.")}</p>
  </div>`;
}

async function loadSuggestion(target, tickers) {
  target.innerHTML = skeleton("Applying your portfolio rules…", 120);
  try {
    const result = await post("/api/suggestion", { tickers, as_of: "2026-09-30" });
    target.innerHTML = suggestionHtml(result);
  } catch (error) {
    target.innerHTML = error.status === 404 || error.status === 405
      ? `<div class="banner info"><span>i</span><span>The portfolio suggestion step is still being built.</span></div>`
      : errorCard(error.message);
  }
}

export function renderStocks(root) {
  const tickers = loadTickers();
  root.innerHTML = `<div class="page">
    <span class="eyebrow">FIN 439 capstone · as of September 30, 2026</span>
    <h1 style="font-size:40px">Should the foundation own these stocks?</h1>
    <p class="lede" style="max-width:760px;margin-top:10px">Compass values each company with a discounted cash flow model built
      from its SEC filings, as known on September 30, 2026. Tesla uses the detailed Project 1 model. A stock can enter the
      portfolio only if it passes every rule Miles adopted for testing, and adding nothing is always allowed.</p>
    <div class="banner caution" style="margin-top:14px"><span>!</span><span>System status: deferred. The values are not yet
      tested against later returns, and values marked "Needs Miles's review" use estimated filing figures, so they get 0%.</span></div>
    <form class="card stack" id="stock-form" style="margin-top:18px">
      <label class="field">Tickers (up to 15)
        <input class="input" id="stock-tickers" value="${escapeHtml(tickers.join(", "))}" autocomplete="off" spellcheck="false">
        <span class="hint">Separate with commas. Funds, banks and insurers are reported as not suitable for this method.</span>
      </label>
      <button class="button" type="submit">Value these companies</button>
    </form>
    <div id="stock-results"></div>
  </div>`;
  const form = root.querySelector("#stock-form");
  const results = root.querySelector("#stock-results");
  const run = async () => {
    const list = parseTickers(form.querySelector("#stock-tickers").value);
    if (!list.length) {
      results.innerHTML = errorCard("Enter at least one ticker.");
      return;
    }
    saveTickers(list);
    results.innerHTML = `<div class="section">${skeleton("Reading SEC filings and prices for each company…", 220)}</div>`;
    try {
      const payload = await post("/api/valuations", { tickers: list, as_of: "2026-09-30" });
      const items = payload.valuations ?? [];
      results.innerHTML = `
        <section class="section"><h2>Values</h2>
          <p class="lede">The price must be at most ${percent(DISCOUNT_RULE, 0)} of the base value (at least 20% below it) to pass the discount rule.</p>
          <div class="card">${table([{ label: "Ticker" }, { label: "Status" }, { label: "Price", num: true }, { label: "Low", num: true },
            { label: "Base", num: true }, { label: "High", num: true }, { label: "Price ÷ base", num: true }, { label: "Discount rule" }, { label: "Review" }],
            summaryRows(items))}</div></section>
        <section class="section"><h2>Suggested portfolio change</h2><div id="suggestion"></div></section>
        <section class="section"><h2>Details</h2><div class="stack">${items.map(companyCard).join("")}</div></section>`;
      loadSuggestion(results.querySelector("#suggestion"), list);
    } catch (error) {
      results.innerHTML = `<div class="section">${errorCard(error.message)}</div>`;
    }
  };
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    run();
  });
  run();
}
