const fs = require("fs");
const path = require("path");
const PptxGenJS = require("pptxgenjs");

const pptx = new PptxGenJS();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "GitHub Copilot";
pptx.company = "Microsoft";
pptx.subject = "BankCompliance solution design";
pptx.title = "BankCompliance Solution Design";
pptx.lang = "en-US";
pptx.theme = {
  headFontFace: "Bahnschrift",
  bodyFontFace: "Aptos",
  lang: "en-US"
};

pptx.defineSlideMaster({
  title: "BANK_MASTER",
  background: { color: "08111F" },
  objects: []
});

const W = 13.333;
const H = 7.5;
const OUT = path.join(__dirname, "..", "output", "BankCompliance-Solution-Design-Dark.pptx");

fs.mkdirSync(path.dirname(OUT), { recursive: true });

const COLORS = {
  bg: "08111F",
  bgAlt: "0C1730",
  panel: "101D37",
  panelAlt: "142447",
  panelSoft: "1A2F5F",
  text: "F3F7FF",
  muted: "A7B6D6",
  faint: "7285AD",
  line: "29406D",
  cyan: "3CCBFF",
  teal: "20D39B",
  gold: "FFBF47",
  coral: "FF7E5F",
  rose: "F36397",
  lime: "9DDB62",
  violet: "9984FF",
  ice: "DDEBFF"
};

function addBackdrop(slide, accent) {
  slide.background = { color: COLORS.bg };
  slide.addShape(pptx.ShapeType.rect, {
    x: 0,
    y: 0,
    w: W,
    h: H,
    line: { color: COLORS.bg, transparency: 100 },
    fill: { color: COLORS.bg }
  });
  slide.addShape(pptx.ShapeType.rect, {
    x: 0,
    y: 0,
    w: W,
    h: 0.3,
    line: { color: accent, transparency: 100 },
    fill: { color: accent }
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 10.3,
    y: -0.5,
    w: 3.8,
    h: 2.3,
    line: { color: accent, transparency: 100 },
    fill: { color: accent, transparency: 82 }
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: -0.9,
    y: 5.55,
    w: 3.6,
    h: 2.1,
    line: { color: COLORS.violet, transparency: 100 },
    fill: { color: COLORS.violet, transparency: 90 }
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 0.42,
    y: 0.58,
    w: 12.5,
    h: 6.42,
    rectRadius: 0.08,
    line: { color: COLORS.line, width: 1 },
    fill: { color: COLORS.bgAlt, transparency: 8 }
  });
}

function addHeader(slide, page, section, title, subtitle, accent) {
  slide.addText(section.toUpperCase(), {
    x: 0.82,
    y: 0.52,
    w: 3.4,
    h: 0.2,
    fontFace: "Aptos",
    fontSize: 9,
    bold: true,
    color: accent,
    charSpacing: 1.5,
    margin: 0
  });
  slide.addText(title, {
    x: 0.82,
    y: 0.78,
    w: 8.95,
    h: 0.54,
    fontFace: "Bahnschrift",
    fontSize: 25,
    bold: true,
    color: COLORS.text,
    margin: 0,
    fit: "shrink"
  });
  slide.addText(subtitle, {
    x: 0.84,
    y: 1.34,
    w: 9.2,
    h: 0.36,
    fontFace: "Aptos",
    fontSize: 10,
    color: COLORS.muted,
    margin: 0,
    fit: "shrink"
  });
  slide.addText(String(page).padStart(2, "0"), {
    x: 12.02,
    y: 0.68,
    w: 0.5,
    h: 0.28,
    fontFace: "Bahnschrift",
    fontSize: 18,
    bold: true,
    color: COLORS.text,
    align: "right",
    margin: 0
  });
}

function addFooter(slide, sources) {
  slide.addText(`Source docs: ${sources.join(" | ")}`, {
    x: 0.84,
    y: 6.79,
    w: 11.9,
    h: 0.16,
    fontFace: "Aptos",
    fontSize: 8,
    color: COLORS.faint,
    margin: 0,
    fit: "shrink"
  });
}

function addPanel(slide, x, y, w, h, title, accent, fillColor = COLORS.panelAlt) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x,
    y,
    w,
    h,
    rectRadius: 0.06,
    line: { color: COLORS.line, width: 1 },
    fill: { color: fillColor }
  });
  if (title) {
    slide.addText(title, {
      x: x + 0.18,
      y: y + 0.14,
      w: w - 0.36,
      h: 0.18,
      fontFace: "Bahnschrift",
      fontSize: 12,
      bold: true,
      color: accent,
      margin: 0,
      fit: "shrink"
    });
  }
}

function addBulletList(slide, x, y, w, bullets, accent, fontSize = 13, gap = 0.52) {
  bullets.forEach((bullet, index) => {
    const py = y + index * gap;
    slide.addShape(pptx.ShapeType.roundRect, {
      x,
      y: py + 0.08,
      w: 0.14,
      h: 0.14,
      rectRadius: 0.03,
      line: { color: accent, transparency: 100 },
      fill: { color: accent }
    });
    slide.addText(bullet, {
      x: x + 0.24,
      y: py,
      w,
      h: 0.34,
      fontFace: "Aptos",
      fontSize,
      color: COLORS.text,
      margin: 0,
      fit: "shrink"
    });
  });
}

function addStatCard(slide, x, y, w, h, label, value, accent, detail) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x,
    y,
    w,
    h,
    rectRadius: 0.06,
    line: { color: COLORS.line, width: 1 },
    fill: { color: COLORS.panel }
  });
  slide.addText(label, {
    x: x + 0.14,
    y: y + 0.12,
    w: w - 0.28,
    h: 0.14,
    fontFace: "Aptos",
    fontSize: 8,
    bold: true,
    color: COLORS.muted,
    charSpacing: 1.1,
    margin: 0,
    fit: "shrink"
  });
  slide.addText(value, {
    x: x + 0.14,
    y: y + 0.29,
    w: w - 0.28,
    h: 0.28,
    fontFace: "Bahnschrift",
    fontSize: 18,
    bold: true,
    color: accent,
    margin: 0,
    fit: "shrink"
  });
  if (detail) {
    slide.addText(detail, {
      x: x + 0.14,
      y: y + 0.58,
      w: w - 0.28,
      h: h - 0.66,
      fontFace: "Aptos",
      fontSize: 9,
      color: COLORS.muted,
      margin: 0,
      fit: "shrink"
    });
  }
}

function addTag(slide, x, y, w, text, accent, fill = COLORS.panelSoft) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x,
    y,
    w,
    h: 0.34,
    rectRadius: 0.05,
    line: { color: accent, width: 0.8 },
    fill: { color: fill }
  });
  slide.addText(text, {
    x: x + 0.08,
    y: y + 0.08,
    w: w - 0.16,
    h: 0.12,
    fontFace: "Aptos",
    fontSize: 8,
    color: COLORS.ice,
    bold: true,
    align: "center",
    margin: 0,
    fit: "shrink"
  });
}

function addNode(slide, x, y, w, h, text, accent, fill = COLORS.panel, fs = 10) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x,
    y,
    w,
    h,
    rectRadius: 0.05,
    line: { color: accent, width: 1 },
    fill: { color: fill }
  });
  slide.addText(text, {
    x: x + 0.08,
    y: y + 0.12,
    w: w - 0.16,
    h: h - 0.18,
    fontFace: "Aptos",
    fontSize: fs,
    bold: true,
    color: COLORS.text,
    align: "center",
    valign: "mid",
    margin: 0,
    fit: "shrink"
  });
}

function addArrow(slide, x1, y1, x2, y2, color) {
  const startX = Math.min(x1, x2);
  const startY = Math.min(y1, y2);
  const width = Math.abs(x2 - x1);
  const height = Math.abs(y2 - y1);

  addSimpleLine(slide, startX, startY + 0.06, width, height, color, 1.4);
  slide.addText(x2 >= x1 ? ">" : "<", {
    x: x2 >= x1 ? x2 - 0.05 : x2 - 0.03,
    y: y2 - 0.04,
    w: 0.12,
    h: 0.12,
    fontFace: "Bahnschrift",
    fontSize: 10,
    bold: true,
    color,
    margin: 0,
    align: "center"
  });
}

function addSimpleLine(slide, x, y, w, h, color, width = 1.2) {
  const nx = w < 0 ? x + w : x;
  const ny = h < 0 ? y + h : y;
  const nw = Math.abs(w);
  const nh = Math.abs(h);

  slide.addShape(pptx.ShapeType.line, {
    x: nx,
    y: ny,
    w: nw,
    h: nh,
    line: { color, width }
  });
}

function addTitleSlide() {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.cyan);

  slide.addText("BankCompliance", {
    x: 0.9,
    y: 0.96,
    w: 3.8,
    h: 0.32,
    fontFace: "Bahnschrift",
    fontSize: 19,
    bold: true,
    color: COLORS.cyan,
    margin: 0
  });
  slide.addText("Solution Design", {
    x: 0.9,
    y: 1.35,
    w: 5.7,
    h: 0.62,
    fontFace: "Bahnschrift",
    fontSize: 30,
    bold: true,
    color: COLORS.text,
    margin: 0
  });
  slide.addText("Technical summary deck generated from the repository architecture, requirements, UX, observability, CI/CD, operations, and execution-plan documents.", {
    x: 0.92,
    y: 2.12,
    w: 5.35,
    h: 0.74,
    fontFace: "Aptos",
    fontSize: 15,
    color: COLORS.muted,
    margin: 0,
    fit: "shrink"
  });

  [
    { x: 0.92, y: 3.32, w: 2.58, title: "Technical depth", detail: "Architecture, MAF orchestration, monitoring, security, CI/CD, and run operations." },
    { x: 3.7, y: 3.32, w: 2.58, title: "Governed AI", detail: "Multi-agent reasoning bounded by human approval, audit lineage, and runtime kill switches." },
    { x: 0.92, y: 4.88, w: 2.58, title: "Dark visual system", detail: "Diagram-first slides with executive technical framing for review and design alignment." },
    { x: 3.7, y: 4.88, w: 2.58, title: "Delivery-ready", detail: "Five-wave plan, dev-to-prod promotion path, and day-2 control procedures." }
  ].forEach((card, index) => {
    addPanel(slide, card.x, card.y, card.w, 1.18, "", COLORS.cyan, index % 2 === 0 ? COLORS.panel : COLORS.panelAlt);
    slide.addText(card.title, {
      x: card.x + 0.16,
      y: card.y + 0.16,
      w: card.w - 0.32,
      h: 0.16,
      fontFace: "Bahnschrift",
      fontSize: 13,
      bold: true,
      color: COLORS.text,
      margin: 0,
      fit: "shrink"
    });
    slide.addText(card.detail, {
      x: card.x + 0.16,
      y: card.y + 0.42,
      w: card.w - 0.32,
      h: 0.56,
      fontFace: "Aptos",
      fontSize: 10,
      color: COLORS.muted,
      margin: 0,
      fit: "shrink"
    });
  });

  addPanel(slide, 7.15, 0.98, 5.12, 5.88, "Target operating model", COLORS.cyan);
  addNode(slide, 7.58, 1.65, 1.25, 0.58, "Sources", COLORS.cyan);
  addNode(slide, 9.02, 1.65, 1.28, 0.58, "Ingestion", COLORS.cyan);
  addNode(slide, 10.5, 1.65, 1.3, 0.58, "Foundry IQ", COLORS.cyan);
  addArrow(slide, 8.86, 1.86, 9.0, 1.86, COLORS.cyan);
  addArrow(slide, 10.34, 1.86, 10.48, 1.86, COLORS.cyan);
  addNode(slide, 8.25, 2.75, 2.8, 0.68, "Microsoft Agent Framework", COLORS.violet, COLORS.panelSoft, 12);
  addNode(slide, 7.7, 3.82, 1.72, 0.6, "Governance", COLORS.gold);
  addNode(slide, 9.18, 3.82, 1.72, 0.6, "Case Review", COLORS.teal);
  addNode(slide, 10.66, 3.82, 1.18, 0.6, "Alerts", COLORS.coral);
  addSimpleLine(slide, 9.65, 2.24, 0, 0.5, COLORS.line);
  addSimpleLine(slide, 9.65, 3.43, 0, 0.39, COLORS.line);
  addSimpleLine(slide, 8.55, 3.43, 1.1, 0, COLORS.line);
  addSimpleLine(slide, 9.65, 3.43, 1.62, 0, COLORS.line);
  addSimpleLine(slide, 11.27, 3.43, 0, 0.39, COLORS.line);
  addNode(slide, 7.78, 4.95, 1.62, 0.56, "AG-UI", COLORS.teal);
  addNode(slide, 9.22, 4.95, 1.92, 0.56, "REST fallback", COLORS.rose);
  addNode(slide, 11.0, 4.95, 1.04, 0.56, "Audit", COLORS.gold);
  addSimpleLine(slide, 8.52, 4.42, 0, 0.53, COLORS.line);
  addSimpleLine(slide, 10.18, 4.42, 0, 0.53, COLORS.line);
  addSimpleLine(slide, 11.2, 4.42, 0, 0.53, COLORS.line);
  slide.addText("Architecture and operations are designed as a governed compliance system, not a generic chat app.", {
    x: 7.56,
    y: 5.82,
    w: 4.3,
    h: 0.42,
    fontFace: "Aptos",
    fontSize: 11,
    color: COLORS.muted,
    align: "center",
    margin: 0,
    fit: "shrink"
  });
  addFooter(slide, [
    "Requirements-Analysis",
    "System-Architecture-Design",
    "Detailed-Technical-Design",
    "Execution-Plan"
  ]);
}

function addAgendaSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.violet);
  addHeader(slide, page, "Agenda", "Presentation Structure", "Flow from business requirements to runtime design, delivery, and operating model.", COLORS.violet);
  addPanel(slide, 0.8, 1.92, 5.92, 4.8, "Agenda map", COLORS.violet);
  const agenda = [
    "Customer requirements",
    "Solution success criteria",
    "Solution design overview",
    "Architecture, UI/UX, monitoring, security, CI/CD",
    "Performance, MAF coordination, development plan",
    "Day-2 operation and next steps"
  ];
  agenda.forEach((item, index) => {
    const y = 2.28 + index * 0.68;
    slide.addShape(pptx.ShapeType.ellipse, {
      x: 1.06,
      y,
      w: 0.34,
      h: 0.34,
      line: { color: COLORS.violet, width: 1 },
      fill: { color: COLORS.violet }
    });
    slide.addText(String(index + 1), {
      x: 1.145,
      y: y + 0.07,
      w: 0.17,
      h: 0.12,
      fontFace: "Bahnschrift",
      fontSize: 8,
      bold: true,
      color: COLORS.bg,
      align: "center",
      margin: 0
    });
    slide.addText(item, {
      x: 1.56,
      y: y + 0.03,
      w: 4.8,
      h: 0.18,
      fontFace: "Aptos",
      fontSize: 14,
      color: COLORS.text,
      margin: 0,
      fit: "shrink"
    });
  });

  addPanel(slide, 7.12, 1.92, 5.2, 4.8, "Deck navigation", COLORS.violet);
  [
    { x: 7.48, y: 2.28, w: 1.28, h: 0.68, label: "Business" },
    { x: 8.98, y: 2.28, w: 1.28, h: 0.68, label: "Success" },
    { x: 10.48, y: 2.28, w: 1.28, h: 0.68, label: "Design" },
    { x: 7.48, y: 3.28, w: 1.58, h: 0.68, label: "Monitoring" },
    { x: 9.26, y: 3.28, w: 1.38, h: 0.68, label: "Security" },
    { x: 10.84, y: 3.28, w: 1.08, h: 0.68, label: "CI/CD" },
    { x: 7.48, y: 4.28, w: 1.86, h: 0.68, label: "Reliability" },
    { x: 9.56, y: 4.28, w: 1.58, h: 0.68, label: "MAF" },
    { x: 11.36, y: 4.28, w: 0.54, h: 0.68, label: "Ops" },
    { x: 8.42, y: 5.28, w: 2.6, h: 0.76, label: "Development plan / Next steps" }
  ].forEach((box, index) => {
    addNode(slide, box.x, box.y, box.w, box.h, box.label, index < 3 ? COLORS.violet : index < 6 ? COLORS.cyan : COLORS.gold, index % 2 === 0 ? COLORS.panelSoft : COLORS.panel, 10);
  });
  addSimpleLine(slide, 8.12, 2.96, 0, 0.3, COLORS.line);
  addSimpleLine(slide, 9.62, 2.96, 0, 0.3, COLORS.line);
  addSimpleLine(slide, 11.12, 2.96, 0, 0.3, COLORS.line);
  addSimpleLine(slide, 8.24, 3.96, 0, 0.3, COLORS.line);
  addSimpleLine(slide, 10.02, 3.96, 0, 0.3, COLORS.line);
  addSimpleLine(slide, 11.38, 3.96, 0, 0.3, COLORS.line);
  addSimpleLine(slide, 9.72, 4.96, 0, 0.32, COLORS.line);
  slide.addText("The design narrative progresses from why the platform exists to how it is implemented and operated safely.", {
    x: 7.5,
    y: 6.12,
    w: 4.42,
    h: 0.34,
    fontFace: "Aptos",
    fontSize: 10,
    color: COLORS.muted,
    align: "center",
    margin: 0,
    fit: "shrink"
  });
  addFooter(slide, ["Requirements-Analysis", "Execution-Plan", "UX-UI-Design-Spec"]);
}

function addCustomerRequirementsSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.cyan);
  addHeader(slide, page, "Customer Requirement", "What The Customer Needs The Platform To Solve", "The requirements baseline is centered on explainable cross-border compliance decisions, faster throughput, and auditable controls.", COLORS.cyan);
  addPanel(slide, 0.8, 1.9, 6.0, 4.82, "Business and regulatory requirements", COLORS.cyan);
  addBulletList(slide, 1.04, 2.3, 5.4, [
    "Continuously monitor official regulatory sources across Asia-focused jurisdictions and detect material changes quickly.",
    "Interpret obligations, prohibitions, thresholds, and exceptions with citations, confidence, and original-language evidence lineage.",
    "Assess investment proposals against jurisdiction-specific rules and internal policy overlays with explainable outcomes.",
    "Generate draft memos, checklists, and evidence packages to reduce legal/compliance review effort.",
    "Enforce maker-checker governance, audit reconstruction, and data-sovereignty boundaries for confidential bank data.",
    "Stream reviewer workflow state in real time while keeping dashboards and audit retrieval available through stable REST models."
  ], COLORS.cyan, 13, 0.56);

  addPanel(slide, 7.08, 1.9, 5.25, 4.82, "Objectives and scope", COLORS.cyan);
  addStatCard(slide, 7.42, 2.24, 1.48, 1.26, "REVIEW TIME", "2 weeks -> 2 days", COLORS.cyan, "Primary business outcome documented in the scope baseline.");
  addStatCard(slide, 9.04, 2.24, 1.48, 1.26, "PHASE 1", "5+ APAC markets", COLORS.teal, "Hong Kong, Singapore, China, Japan, Australia, plus UAE financial centres where relevant.");
  addStatCard(slide, 10.66, 2.24, 1.32, 1.26, "USERS", "7 roles", COLORS.gold, "Advisor, compliance, legal, risk, ops, admin, auditor.");
  addPanel(slide, 7.42, 3.78, 4.56, 1.88, "In-scope operating capabilities", COLORS.cyan, COLORS.panel);
  [
    "Regulatory monitoring",
    "Legal reasoning and rule structuring",
    "Proposal assessment",
    "Document generation",
    "Portfolio impact and alerting",
    "Governance and live workflow control"
  ].forEach((label, index) => addTag(slide, 7.7 + (index % 2) * 2.12, 4.12 + Math.floor(index / 2) * 0.42, 1.84, label, index % 2 === 0 ? COLORS.cyan : COLORS.teal));
  addFooter(slide, ["Requirements-Analysis-Cross-Border-Investment-Compliance-Agent"]);
}

function addSuccessCriteriaSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.teal);
  addHeader(slide, page, "Success Criteria", "How The Solution Is Judged Successful", "The design prioritizes defensibility, governed activation, retrieval-backed reasoning, and full evidence reconstruction.", COLORS.teal);
  addPanel(slide, 0.8, 1.9, 5.94, 4.82, "Operational success gates", COLORS.teal);
  addBulletList(slide, 1.04, 2.28, 5.36, [
    "Defensibility over speed: when confidence or applicability is unclear, the workflow escalates instead of auto-approving.",
    "Every production rule activation requires human approval and a reconstructable evidence package.",
    "Low-confidence interpretation, translation ambiguity, or unresolved jurisdiction conflict must pause for legal/compliance review.",
    "Agents must be grounded in Foundry IQ retrieval or approved fallback retrieval rather than raw prompt-only reasoning.",
    "All workflow steps, reviewer actions, model versions, prompt versions, and rule deltas must be traceable end to end."
  ], COLORS.teal, 13, 0.58);

  addPanel(slide, 7.08, 1.9, 5.25, 4.82, "Success scorecard", COLORS.teal);
  [
    { x: 7.42, y: 2.22, w: 2.2, h: 1.18, title: "Governed automation", accent: COLORS.teal, detail: "Human gate for rule activation and high-risk recommendations." },
    { x: 9.82, y: 2.22, w: 2.16, h: 1.18, title: "Evidence lineage", accent: COLORS.gold, detail: "100% reconstructable citation and approval trail." },
    { x: 7.42, y: 3.64, w: 2.2, h: 1.18, title: "Jurisdiction fidelity", accent: COLORS.cyan, detail: "Local-law hierarchy and stricter-rule-wins policy are explicit." },
    { x: 9.82, y: 3.64, w: 2.16, h: 1.18, title: "Safe rollout", accent: COLORS.rose, detail: "Feature flags, AG-UI fallback, and retrieval fallback are preserved." }
  ].forEach((card) => {
    addPanel(slide, card.x, card.y, card.w, card.h, card.title, card.accent, COLORS.panel);
    slide.addText(card.detail, {
      x: card.x + 0.16,
      y: card.y + 0.44,
      w: card.w - 0.32,
      h: 0.48,
      fontFace: "Aptos",
      fontSize: 10,
      color: COLORS.muted,
      margin: 0,
      fit: "shrink"
    });
  });
  addFooter(slide, ["Requirements-Analysis", "System-Architecture-Design", "Detailed-Technical-Design"]);
}

function addSolutionOverviewSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.gold);
  addHeader(slide, page, "Solution Design", "Solution Design Summary", "The technical blueprint connects source ingestion, grounded reasoning, human approval, operational telemetry, and release governance.", COLORS.gold);
  addPanel(slide, 0.8, 1.9, 4.66, 4.82, "Core design pillars", COLORS.gold);
  addBulletList(slide, 1.04, 2.28, 4.06, [
    "Layered architecture with specialized agents and deterministic control services.",
    "Live reviewer interaction over AG-UI, with REST read models for list views and fallback.",
    "Azure-native observability, immutable promotion, and operational runbooks.",
    "Regional boundary controls, permission-aware retrieval, and model-governance hooks.",
    "Five-wave implementation strategy from MVP baseline to pilot hardening."
  ], COLORS.gold, 13, 0.6);

  addPanel(slide, 5.72, 1.9, 6.6, 4.82, "Design map", COLORS.gold);
  addNode(slide, 6.08, 2.35, 1.34, 0.58, "Architecture", COLORS.cyan);
  addNode(slide, 7.58, 2.35, 1.22, 0.58, "UI/UX", COLORS.teal);
  addNode(slide, 8.96, 2.35, 1.38, 0.58, "Monitoring", COLORS.coral);
  addNode(slide, 10.5, 2.35, 1.18, 0.58, "Security", COLORS.rose);
  addNode(slide, 6.08, 3.48, 1.34, 0.58, "CI/CD", COLORS.violet);
  addNode(slide, 7.58, 3.48, 1.62, 0.58, "Reliability", COLORS.gold);
  addNode(slide, 9.36, 3.48, 1.42, 0.58, "MAF", COLORS.cyan);
  addNode(slide, 10.94, 3.48, 0.74, 0.58, "Ops", COLORS.teal);
  addNode(slide, 7.1, 4.68, 1.78, 0.68, "Development plan", COLORS.gold, COLORS.panelSoft);
  addNode(slide, 9.26, 4.68, 1.68, 0.68, "Next steps", COLORS.violet, COLORS.panelSoft);
  addSimpleLine(slide, 8.18, 2.93, 0, 0.48, COLORS.line);
  addSimpleLine(slide, 9.68, 2.93, 0, 0.48, COLORS.line);
  addSimpleLine(slide, 11.08, 2.93, 0, 0.48, COLORS.line);
  addSimpleLine(slide, 8.0, 4.06, 0, 0.56, COLORS.line);
  addSimpleLine(slide, 10.1, 4.06, 0, 0.56, COLORS.line);
  slide.addText("One governed platform connects regulatory change, case decisions, impact analysis, and day-2 control loops.", {
    x: 6.12,
    y: 5.98,
    w: 5.72,
    h: 0.28,
    fontFace: "Aptos",
    fontSize: 10,
    color: COLORS.muted,
    align: "center",
    margin: 0,
    fit: "shrink"
  });
  addFooter(slide, ["System-Architecture-Design", "Detailed-Technical-Design", "Execution-Plan", "CI-CD-Strategy"]);
}

function addArchitectureSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.cyan);
  addHeader(slide, page, "Architecture Design", "Target Logical Architecture", "The architecture turns official-source change into governed rule activation, case assessment, and impact workflows with full lineage.", COLORS.cyan);
  addPanel(slide, 0.8, 1.9, 4.56, 4.82, "Architecture principles", COLORS.cyan);
  addBulletList(slide, 1.04, 2.28, 3.96, [
    "Multi-agent where interpretation is required; deterministic services where policy must be enforced.",
    "Workflow-governed execution with checkpoints, retries, approvals, and resumability.",
    "Foundry IQ as the primary grounded retrieval substrate for legal reasoning and case assessment.",
    "AG-UI on the FastAPI edge for live interaction, with REST list/detail APIs kept as durable read models.",
    "Regional deployment boundaries for confidential case and portfolio data."
  ], COLORS.cyan, 12, 0.6);

  addPanel(slide, 5.58, 1.9, 6.74, 4.82, "Architecture flow", COLORS.cyan);
  addNode(slide, 5.96, 2.2, 1.28, 0.58, "Official\nSources", COLORS.cyan);
  addNode(slide, 7.4, 2.2, 1.1, 0.58, "Registry", COLORS.cyan);
  addNode(slide, 8.66, 2.2, 1.34, 0.58, "Ingestion\nWorkflow", COLORS.cyan);
  addNode(slide, 10.16, 2.2, 1.2, 0.58, "Evidence\nStore", COLORS.teal);
  addNode(slide, 11.5, 2.2, 0.48, 0.58, "KB", COLORS.teal);
  addArrow(slide, 7.26, 2.42, 7.38, 2.42, COLORS.cyan);
  addArrow(slide, 8.52, 2.42, 8.64, 2.42, COLORS.cyan);
  addArrow(slide, 10.02, 2.42, 10.14, 2.42, COLORS.teal);
  addArrow(slide, 11.34, 2.42, 11.48, 2.42, COLORS.teal);

  addNode(slide, 6.62, 3.28, 3.2, 0.7, "Foundry IQ Retrieval Gateway", COLORS.violet, COLORS.panelSoft, 12);
  addNode(slide, 6.0, 4.28, 1.3, 0.6, "Watch Agent", COLORS.violet);
  addNode(slide, 7.5, 4.28, 1.3, 0.6, "Legal Agent", COLORS.violet);
  addNode(slide, 9.0, 4.28, 1.38, 0.6, "Conflict Agent", COLORS.violet);
  addNode(slide, 10.58, 4.28, 1.3, 0.6, "Rule Mapping", COLORS.violet);
  addSimpleLine(slide, 8.2, 2.8, 0, 0.44, COLORS.line);
  addSimpleLine(slide, 8.2, 3.98, 0, 0.3, COLORS.line);
  addSimpleLine(slide, 6.64, 3.98, 3.94, 0, COLORS.line);

  addNode(slide, 6.24, 5.42, 1.58, 0.58, "Rule Governance", COLORS.gold);
  addNode(slide, 8.12, 5.42, 1.72, 0.58, "Assessment WF", COLORS.teal);
  addNode(slide, 10.14, 5.42, 1.54, 0.58, "Impact WF", COLORS.coral);
  addSimpleLine(slide, 6.64, 4.88, 0.4, 0.54, COLORS.line);
  addSimpleLine(slide, 8.14, 4.88, 0.48, 0.54, COLORS.line);
  addSimpleLine(slide, 10.84, 4.88, -0.02, 0.54, COLORS.line);
  addFooter(slide, ["System-Architecture-Design", "Detailed-Technical-Design"]);
}

function addUiUxSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.teal);
  addHeader(slide, page, "UI/UX Design", "Reviewer-Centric Interaction Model", "The UX is built to keep live workflow state, evidence, and approvals visible at the point of decision.", COLORS.teal);
  addPanel(slide, 0.8, 1.9, 4.54, 4.82, "UX design principles", COLORS.teal);
  addBulletList(slide, 1.04, 2.28, 3.96, [
    "Separate operations mode and case mode while sharing the same evidence, alerts, and audit language.",
    "Show workflow stage, agent handoff, tool activity, citations, and approval interrupts as first-class UI events.",
    "Keep approval controls sticky and visible while a reviewer scrolls through evidence and generated drafts.",
    "Use AG-UI for live workbench sessions, with REST snapshots for queues, dashboards, and audit retrieval.",
    "Desktop-first for approvals; mobile is only for lightweight monitoring."
  ], COLORS.teal, 12, 0.6);

  addPanel(slide, 5.56, 1.9, 6.76, 4.82, "Screen architecture", COLORS.teal);
  addNode(slide, 5.94, 2.2, 1.28, 0.54, "Overview", COLORS.teal);
  addNode(slide, 7.4, 2.2, 1.42, 0.54, "Reg Watch", COLORS.teal);
  addNode(slide, 9.02, 2.2, 1.26, 0.54, "Rule Review", COLORS.teal);
  addNode(slide, 10.46, 2.2, 1.22, 0.54, "Case Queue", COLORS.teal);
  addNode(slide, 6.44, 3.08, 1.64, 0.54, "Case Workspace", COLORS.cyan);
  addNode(slide, 8.38, 3.08, 1.72, 0.54, "Impact & Alerts", COLORS.coral);
  addNode(slide, 10.4, 3.08, 1.16, 0.54, "Audit", COLORS.gold);
  addNode(slide, 7.36, 4.02, 2.98, 0.62, "Live AG-UI Session Surface", COLORS.violet, COLORS.panelSoft, 12);
  addNode(slide, 5.98, 5.0, 1.96, 0.56, "Evidence + citations", COLORS.gold);
  addNode(slide, 8.14, 5.0, 1.96, 0.56, "Interrupt + resume", COLORS.rose);
  addNode(slide, 10.3, 5.0, 1.56, 0.56, "REST snapshots", COLORS.cyan);
  addSimpleLine(slide, 7.22, 2.74, 0.08, 0.3, COLORS.line);
  addSimpleLine(slide, 8.62, 2.74, 0.08, 0.3, COLORS.line);
  addSimpleLine(slide, 10.12, 2.74, 0.08, 0.3, COLORS.line);
  addSimpleLine(slide, 8.84, 3.62, 0, 0.38, COLORS.line);
  addSimpleLine(slide, 8.84, 4.64, 0, 0.34, COLORS.line);
  addFooter(slide, ["UX-UI-Design-Spec-BankComplianceAgent", "Requirements-Analysis"]);
}

function addMonitoringSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.coral);
  addHeader(slide, page, "Monitoring Design", "Observability Stack And Signal Design", "The monitoring model separates governed audit evidence from engineering telemetry while keeping cross-component correlation intact.", COLORS.coral);
  addPanel(slide, 0.8, 1.9, 4.54, 4.82, "Monitoring design goals", COLORS.coral);
  addBulletList(slide, 1.04, 2.28, 3.96, [
    "Structured JSON logs for debugging, failure diagnosis, and degraded-path inspection.",
    "Metrics and SLO-aligned telemetry for health, throughput, latency, and workflow alarms.",
    "Distributed traces to follow one case, rule, alert, or scheduler run across service boundaries.",
    "Azure-native sinks: Application Insights, Log Analytics, and Azure Monitor dashboards and alerts.",
    "No raw documents, full prompts, or uncontrolled confidential payloads in telemetry backends."
  ], COLORS.coral, 12, 0.6);

  addPanel(slide, 5.58, 1.9, 6.74, 4.82, "Signal architecture", COLORS.coral);
  addNode(slide, 5.96, 2.16, 1.2, 0.56, "Frontend", COLORS.coral);
  addNode(slide, 7.36, 2.16, 1.16, 0.56, "FastAPI", COLORS.coral);
  addNode(slide, 8.72, 2.16, 1.46, 0.56, "Workflow runtime", COLORS.coral);
  addNode(slide, 10.38, 2.16, 1.32, 0.56, "Scheduler", COLORS.coral);
  addNode(slide, 6.34, 3.16, 1.24, 0.56, "Logs", COLORS.gold);
  addNode(slide, 7.78, 3.16, 1.24, 0.56, "Metrics", COLORS.teal);
  addNode(slide, 9.22, 3.16, 1.24, 0.56, "Traces", COLORS.cyan);
  addNode(slide, 10.66, 3.16, 1.24, 0.56, "Audit", COLORS.violet);
  addNode(slide, 7.18, 4.3, 1.78, 0.6, "Application Insights", COLORS.coral, COLORS.panelSoft);
  addNode(slide, 9.24, 4.3, 1.66, 0.6, "Log Analytics", COLORS.coral, COLORS.panelSoft);
  addNode(slide, 8.16, 5.28, 1.72, 0.6, "Azure Monitor", COLORS.coral, COLORS.panelSoft);
  addSimpleLine(slide, 8.18, 2.72, 0, 0.38, COLORS.line);
  addSimpleLine(slide, 9.62, 2.72, 0, 0.38, COLORS.line);
  addSimpleLine(slide, 11.06, 2.72, 0, 0.38, COLORS.line);
  addSimpleLine(slide, 8.12, 3.72, 0.0, 0.5, COLORS.line);
  addSimpleLine(slide, 9.8, 3.72, 0.0, 0.5, COLORS.line);
  addSimpleLine(slide, 8.06, 4.9, 1.02, 0.36, COLORS.line);
  addFooter(slide, ["Logging-Metrics-Observability-Design-BankComplianceAgent"]);
}

function addSecuritySlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.rose);
  addHeader(slide, page, "Security Design", "Identity, Residency, Retrieval, And Control Guardrails", "Security is implemented as a combination of regional boundary controls, permission-aware retrieval, RBAC, and governed operational switches.", COLORS.rose);
  addPanel(slide, 0.8, 1.9, 4.52, 4.82, "Security objectives", COLORS.rose);
  addBulletList(slide, 1.04, 2.28, 3.94, [
    "Use Azure federated identity in CI/CD and managed identity at runtime instead of long-lived secrets.",
    "Keep public regulatory content and confidential case or portfolio data in separate regional boundaries.",
    "Enforce role-based access for reviewer and admin surfaces, plus feature flags and kill switches for live capabilities.",
    "Wrap Foundry IQ retrieval in deterministic policy controls to prevent entitlement leaks across workflows.",
    "Retain immutable evidence, approval history, and audit events for regulated investigations and model review."
  ], COLORS.rose, 12, 0.6);

  addPanel(slide, 5.56, 1.9, 6.76, 4.82, "Security control domains", COLORS.rose);
  [
    { x: 5.92, y: 2.24, w: 1.42, h: 1.34, title: "Identity", accent: COLORS.rose, detail: "OIDC, managed identity, Key Vault-backed secret posture." },
    { x: 7.54, y: 2.24, w: 1.42, h: 1.34, title: "Residency", accent: COLORS.gold, detail: "Region-aware storage and confidential data handling." },
    { x: 9.16, y: 2.24, w: 1.42, h: 1.34, title: "Retrieval", accent: COLORS.cyan, detail: "Permission-aware queries and fallback controls." },
    { x: 10.78, y: 2.24, w: 1.18, h: 1.34, title: "Ops", accent: COLORS.teal, detail: "Feature flags, rollback, and drill readiness." },
    { x: 6.74, y: 4.1, w: 2.18, h: 1.28, title: "Governed approvals", accent: COLORS.rose, detail: "No production rule activation without explicit human approval." },
    { x: 9.16, y: 4.1, w: 2.42, h: 1.28, title: "Audit reconstruction", accent: COLORS.violet, detail: "Case, rule, alert, retrieval, model, and reviewer actions remain trace-linked." }
  ].forEach((card) => {
    addPanel(slide, card.x, card.y, card.w, card.h, card.title, card.accent, COLORS.panel);
    slide.addText(card.detail, {
      x: card.x + 0.14,
      y: card.y + 0.44,
      w: card.w - 0.28,
      h: card.h - 0.56,
      fontFace: "Aptos",
      fontSize: 9,
      color: COLORS.muted,
      margin: 0,
      fit: "shrink"
    });
  });
  addFooter(slide, ["System-Architecture-Design", "Detailed-Technical-Design", "CI-CD-Strategy", "Pilot-Operating-Procedure"]);
}

function addCiCdSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.violet);
  addHeader(slide, page, "CI/CD Design", "Build Once, Promote Safely", "The documented release strategy uses GitHub Actions, immutable ACR images, environment approvals, and Azure workload identity federation.", COLORS.violet);
  addPanel(slide, 0.8, 1.9, 4.5, 4.82, "Pipeline strategy", COLORS.violet);
  addBulletList(slide, 1.04, 2.28, 3.9, [
    "`ci.yml` validates backend tests, frontend production build, and Bicep syntax on PRs and main.",
    "`deploy.yml` publishes immutable backend and frontend images before any environment deployment.",
    "The same image tag is promoted from dev to staging to prod with GitHub Environment approvals.",
    "Azure OIDC replaces stored client secrets for deployment authentication.",
    "Container Apps, PostgreSQL, Key Vault, and Azure OpenAI remain the deployment contract across environments."
  ], COLORS.violet, 12, 0.6);

  addPanel(slide, 5.54, 1.9, 6.78, 4.82, "Release path", COLORS.violet);
  addNode(slide, 5.94, 2.38, 1.2, 0.58, "Feature\nbranch", COLORS.violet);
  addNode(slide, 7.36, 2.38, 1.16, 0.58, "PR + CI", COLORS.violet);
  addNode(slide, 8.74, 2.38, 1.16, 0.58, "main", COLORS.violet);
  addNode(slide, 10.12, 2.38, 1.34, 0.58, "deploy.yml", COLORS.violet);
  addNode(slide, 7.02, 3.56, 1.62, 0.58, "ACR images", COLORS.cyan);
  addNode(slide, 9.06, 3.56, 1.14, 0.58, "dev", COLORS.teal);
  addNode(slide, 10.46, 3.56, 1.14, 0.58, "stage", COLORS.gold);
  addNode(slide, 10.46, 4.72, 1.14, 0.58, "prod", COLORS.rose);
  addArrow(slide, 7.18, 2.6, 7.34, 2.6, COLORS.violet);
  addArrow(slide, 8.56, 2.6, 8.72, 2.6, COLORS.violet);
  addArrow(slide, 9.94, 2.6, 10.1, 2.6, COLORS.violet);
  addSimpleLine(slide, 10.76, 2.96, -2.94, 0.58, COLORS.line);
  addSimpleLine(slide, 8.0, 4.14, 1.06, 0, COLORS.line);
  addSimpleLine(slide, 10.2, 4.14, 0.26, 0, COLORS.line);
  addSimpleLine(slide, 11.03, 4.14, 0, 0.52, COLORS.line);
  addTag(slide, 7.04, 5.62, 1.52, "OIDC login", COLORS.violet);
  addTag(slide, 8.74, 5.62, 1.74, "sha-tag promotion", COLORS.cyan);
  addTag(slide, 10.68, 5.62, 1.18, "approvals", COLORS.gold);
  addFooter(slide, ["CI-CD-Strategy-BankComplianceAgent"]);
}

function addReliabilitySlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.gold);
  addHeader(slide, page, "Performance And Reliability", "Resilience Through Worker Isolation, Checkpoints, And Fallbacks", "The runtime design favors predictable replay, isolated background control loops, and explicit degraded-mode behavior over implicit magic.", COLORS.gold);
  addPanel(slide, 0.8, 1.9, 4.56, 4.82, "Reliability design choices", COLORS.gold);
  addBulletList(slide, 1.04, 2.28, 3.98, [
    "Scheduler and worker lanes separate ingestion, impact scans, SLA checks, and notification retry from API latency.",
    "Workflow state is resumable, approval-aware, and intended to survive process restart or transient dependency failure.",
    "Retry, timeout, fallback-search, and REST-snapshot paths are planned as deliberate runtime modes.",
    "Source degradation, stuck runs, and overdue remediation are elevated into visible operational alarms.",
    "Immutable image promotion reduces environmental drift between validation and production release."
  ], COLORS.gold, 12, 0.6);

  addPanel(slide, 5.58, 1.9, 6.74, 4.82, "Reliability model", COLORS.gold);
  addNode(slide, 6.0, 2.22, 1.36, 0.56, "API edge", COLORS.gold);
  addNode(slide, 7.58, 2.22, 1.46, 0.56, "Workflow host", COLORS.gold);
  addNode(slide, 9.28, 2.22, 1.44, 0.56, "Workers", COLORS.gold);
  addNode(slide, 10.96, 2.22, 1.0, 0.56, "Audit", COLORS.gold);
  addNode(slide, 6.36, 3.42, 1.9, 0.6, "Checkpoint + resume", COLORS.cyan);
  addNode(slide, 8.58, 3.42, 1.82, 0.6, "Retry + timeout", COLORS.teal);
  addNode(slide, 10.72, 3.42, 1.06, 0.6, "Replay", COLORS.violet);
  addNode(slide, 6.24, 4.74, 2.16, 0.62, "Foundry fallback search", COLORS.coral);
  addNode(slide, 8.7, 4.74, 2.08, 0.62, "AG-UI -> REST snapshot", COLORS.rose);
  addNode(slide, 11.08, 4.74, 0.74, 0.62, "SLA", COLORS.teal);
  addSimpleLine(slide, 7.0, 2.78, 0.32, 0.58, COLORS.line);
  addSimpleLine(slide, 8.48, 2.78, 0.32, 0.58, COLORS.line);
  addSimpleLine(slide, 10.2, 2.78, 0.32, 0.58, COLORS.line);
  addSimpleLine(slide, 7.3, 4.04, 0, 0.62, COLORS.line);
  addSimpleLine(slide, 9.5, 4.04, 0, 0.62, COLORS.line);
  addSimpleLine(slide, 11.22, 4.04, 0, 0.62, COLORS.line);
  addFooter(slide, ["Execution-Plan", "Pilot-Operating-Procedure", "Logging-Metrics-Observability-Design"]);
}

function addMafSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.violet);
  addHeader(slide, page, "MAF Coordination", "Microsoft Agent Framework Multi-Agent Coordination", "The MAF runtime is used to coordinate specialized compliance agents inside workflow-controlled, approval-aware execution paths.", COLORS.violet);
  addPanel(slide, 0.8, 1.9, 4.54, 4.82, "Coordination model", COLORS.violet);
  addBulletList(slide, 1.04, 2.28, 3.96, [
    "SupervisorAgent selects workflow branches, aggregates outputs, and carries escalation context across the run.",
    "Domain agents stay specialized: regulatory watch, legal reasoning, policy conflict, rule mapping, risk assessment, document generation, and alerting.",
    "Agents exchange stable envelopes with correlation id, workflow id, citations, confidence, model version, and prompt version.",
    "Human interrupts are part of the workflow contract, not bolted onto the UI after the fact.",
    "Deterministic services own storage writes, rule activation, notification delivery, and retrieval policy enforcement."
  ], COLORS.violet, 12, 0.6);

  addPanel(slide, 5.56, 1.9, 6.76, 4.82, "Agent coordination topology", COLORS.violet);
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 8.3,
    y: 3.06,
    w: 1.7,
    h: 0.84,
    line: { color: COLORS.violet, width: 1.4 },
    fill: { color: COLORS.panelSoft }
  });
  slide.addText("Supervisor\nAgent", {
    x: 8.56,
    y: 3.26,
    w: 1.18,
    h: 0.3,
    fontFace: "Bahnschrift",
    fontSize: 12,
    bold: true,
    color: COLORS.text,
    align: "center",
    margin: 0,
    fit: "shrink"
  });
  const satellites = [
    { x: 8.64, y: 2.02, label: "Watch" },
    { x: 10.34, y: 2.56, label: "Legal" },
    { x: 10.54, y: 4.18, label: "Risk" },
    { x: 7.02, y: 4.2, label: "Docs" },
    { x: 6.86, y: 2.56, label: "Conflict" },
    { x: 8.66, y: 5.2, label: "Alerts" }
  ];
  satellites.forEach((sat) => {
    addSimpleLine(slide, 9.15, 3.48, sat.x - 9.15, sat.y - 3.48, COLORS.line);
    addNode(slide, sat.x - 0.54, sat.y - 0.2, 1.08, 0.4, sat.label, COLORS.violet, COLORS.panel, 9);
  });
  addNode(slide, 6.04, 5.78, 2.16, 0.52, "Foundry IQ retrieval gateway", COLORS.cyan);
  addNode(slide, 8.48, 5.78, 1.92, 0.52, "Approval interrupts", COLORS.rose);
  addNode(slide, 10.66, 5.78, 1.28, 0.52, "Audit trail", COLORS.gold);
  addFooter(slide, ["Detailed-Technical-Design-Microsoft-Agent-Framework", "System-Architecture-Design"]);
}

function addDevelopmentPlanSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.teal);
  addHeader(slide, page, "Development Plan", "Five-Wave Implementation Roadmap", "The execution plan incrementally closes platform risk from persistence and retrieval through case assessment, impact analysis, and production hardening.", COLORS.teal);
  addPanel(slide, 0.8, 1.9, 4.3, 4.82, "Delivery logic", COLORS.teal);
  addBulletList(slide, 1.04, 2.28, 3.7, [
    "Wave 1 establishes persistence, workflow skeletons, AG-UI and Foundry IQ adapter boundaries.",
    "Wave 2 makes regulatory update orchestration real and introduces live candidate-rule review.",
    "Wave 3 adds case assessment, jurisdiction resolution, and draft memo generation.",
    "Wave 4 connects approved rule deltas to impact analysis, alerts, and remediation tasks.",
    "Wave 5 hardens security, observability, data boundaries, compatibility rollback, and pilot readiness."
  ], COLORS.teal, 12, 0.6);

  addPanel(slide, 5.26, 1.9, 7.06, 4.82, "Wave roadmap", COLORS.teal);
  const waves = [
    { x: 5.64, title: "W1", name: "Foundation", detail: "Persistence, workflow scaffolding, AG-UI spike, Foundry IQ gateway skeleton", accent: COLORS.teal },
    { x: 7.02, title: "W2", name: "Reg Updates", detail: "Ingestion, legal extraction, conflict resolution, candidate-rule approval", accent: COLORS.cyan },
    { x: 8.4, title: "W3", name: "Assessment", detail: "Case intake, risk scoring, memo drafting, live assessment workflow", accent: COLORS.gold },
    { x: 9.78, title: "W4", name: "Impact", detail: "Portfolio effect analysis, alerts, tasks, remediation traceability", accent: COLORS.coral },
    { x: 11.16, title: "W5", name: "Hardening", detail: "Regional controls, authZ, observability, kill switches, runbooks", accent: COLORS.rose }
  ];
  addSimpleLine(slide, 6.12, 4.98, 5.64, 0, COLORS.line, 2);
  waves.forEach((wave, index) => {
    slide.addShape(pptx.ShapeType.ellipse, {
      x: wave.x,
      y: 4.76,
      w: 0.34,
      h: 0.34,
      line: { color: wave.accent, width: 1 },
      fill: { color: wave.accent }
    });
    const cardY = 2.54 + (index % 2) * 1.0;
    addPanel(slide, wave.x - 0.38, cardY, 1.28, 1.5, wave.title, wave.accent, COLORS.panel);
    slide.addText(wave.name, {
      x: wave.x - 0.22,
      y: cardY + 0.2,
      w: 0.96,
      h: 0.24,
      fontFace: "Bahnschrift",
      fontSize: 9,
      bold: true,
      color: wave.accent,
      margin: 0,
      fit: "shrink"
    });
    slide.addText(wave.detail, {
      x: wave.x - 0.22,
      y: cardY + 0.46,
      w: 0.96,
      h: 0.7,
      fontFace: "Aptos",
      fontSize: 8,
      color: COLORS.muted,
      margin: 0,
      fit: "shrink"
    });
    addSimpleLine(slide, wave.x + 0.17, 4.76, 0, -0.68 - (index % 2) * 0.32, COLORS.line);
  });
  addFooter(slide, ["Execution-Plan-BankComplianceAgent", "Wave-1-Implementation-Baseline", "Wave-2-Validation", "Wave-3-Validation", "Wave-4-Validation", "Wave-5-Validation"]);
}

function addDay2OpsSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.coral);
  addHeader(slide, page, "Day 2 Operation", "Pilot Operating Rhythm And Exception Handling", "The runbook defines a concrete control loop for daily checks, fallback drills, degraded-mode handling, and reviewer continuation paths.", COLORS.coral);
  addPanel(slide, 0.8, 1.9, 4.48, 4.82, "Daily operating rhythm", COLORS.coral);
  addBulletList(slide, 1.04, 2.28, 3.9, [
    "Start of day: review source-health lag, workflow alarms, feature flags, and residency status before opening reviewer lanes.",
    "Midday: review SLA alarms, stuck runs, fallback-search drill evidence, and one AG-UI plus one REST fallback surface.",
    "End of day: ensure critical alerts are owned, export fallback-backed approval evidence, and capture exceptions in the pilot log.",
    "Preserve workflow id, session id, and interrupt metadata through rollback to REST snapshot mode.",
    "Pause confidential workflows during regional boundary degradation while allowing metadata-level control-plane updates."
  ], COLORS.coral, 12, 0.6);

  addPanel(slide, 5.5, 1.9, 6.82, 4.82, "Exception and control map", COLORS.coral);
  addPanel(slide, 5.9, 2.28, 1.92, 1.22, "Foundry IQ issue", COLORS.coral, COLORS.panel);
  addPanel(slide, 8.04, 2.28, 1.92, 1.22, "AG-UI failure", COLORS.rose, COLORS.panel);
  addPanel(slide, 10.18, 2.28, 1.74, 1.22, "Region issue", COLORS.gold, COLORS.panel);
  slide.addText("Fallback search\nGoverned queue\nAudit log", {
    x: 6.1,
    y: 2.68,
    w: 1.52,
    h: 0.5,
    fontFace: "Aptos",
    fontSize: 9,
    color: COLORS.muted,
    align: "center",
    margin: 0,
    fit: "shrink"
  });
  slide.addText("REST snapshot\nPreserve run ids\nRe-enable after check", {
    x: 8.22,
    y: 2.66,
    w: 1.56,
    h: 0.52,
    fontFace: "Aptos",
    fontSize: 9,
    color: COLORS.muted,
    align: "center",
    margin: 0,
    fit: "shrink"
  });
  slide.addText("Pause confidential\nKeep public ingestion\nResume on recovery", {
    x: 10.34,
    y: 2.66,
    w: 1.42,
    h: 0.52,
    fontFace: "Aptos",
    fontSize: 9,
    color: COLORS.muted,
    align: "center",
    margin: 0,
    fit: "shrink"
  });
  addPanel(slide, 6.18, 4.1, 5.46, 1.58, "Operating guardrails", COLORS.coral, COLORS.panelSoft);
  [
    "No production rule activation without reviewer approval",
    "No confidential cross-region replication beyond metadata pointers",
    "No fallback-backed approval without explicit audit evidence",
    "No bypass of disabled feature flags through direct API calls"
  ].forEach((item, index) => addTag(slide, 6.42 + (index % 2) * 2.46, 4.44 + Math.floor(index / 2) * 0.44, 2.18, item, index % 2 === 0 ? COLORS.coral : COLORS.rose));
  addFooter(slide, ["Pilot-Operating-Procedure-BankComplianceAgent", "Execution-Plan-BankComplianceAgent"]);
}

function addNextStepSlide(page) {
  const slide = pptx.addSlide("BANK_MASTER");
  addBackdrop(slide, COLORS.cyan);
  addHeader(slide, page, "Next Step", "Recommended Next Steps", "The documented design is pilot-ready in structure; the next move is to convert the blueprint into validated runtime slices and controlled rollout evidence.", COLORS.cyan);
  addPanel(slide, 0.8, 1.9, 4.5, 4.82, "Immediate next actions", COLORS.cyan);
  addBulletList(slide, 1.04, 2.28, 3.92, [
    "Confirm the deck with stakeholders and lock the Phase 1 market, product, and approval policy assumptions.",
    "Stand up or harden the target runtime slices: Foundry IQ gateway, AG-UI session edge, and workflow persistence.",
    "Validate the CI/CD environment configuration and produce one dev-to-staging promotion rehearsal with immutable image tags.",
    "Run pilot operating drills for fallback search, AG-UI rollback, and regional-boundary degradation.",
    "Translate this design into implementation backlog items by wave, with acceptance evidence attached to each slice."
  ], COLORS.cyan, 12, 0.6);

  addPanel(slide, 5.54, 1.9, 6.78, 4.82, "Roadmap after alignment", COLORS.cyan);
  addNode(slide, 5.94, 2.32, 1.52, 0.64, "Design sign-off", COLORS.cyan);
  addNode(slide, 7.74, 2.32, 1.72, 0.64, "Wave execution", COLORS.teal);
  addNode(slide, 9.76, 2.32, 1.72, 0.64, "Pilot hardening", COLORS.gold);
  addNode(slide, 6.84, 3.7, 1.72, 0.64, "Controlled pilot", COLORS.coral);
  addNode(slide, 8.96, 3.7, 1.86, 0.64, "Scale to more markets", COLORS.violet);
  addSimpleLine(slide, 7.46, 2.64, 0.26, 0, COLORS.line);
  addSimpleLine(slide, 9.48, 2.64, 0.26, 0, COLORS.line);
  addSimpleLine(slide, 10.62, 2.96, -2.02, 0.74, COLORS.line);
  addSimpleLine(slide, 10.62, 2.96, -0.72, 0.74, COLORS.line);
  addTag(slide, 6.14, 5.04, 1.78, "Architecture locked", COLORS.cyan);
  addTag(slide, 8.12, 5.04, 1.68, "Evidence validated", COLORS.teal);
  addTag(slide, 10.0, 5.04, 1.72, "Ops-ready rollout", COLORS.gold);
  addFooter(slide, ["Execution-Plan-BankComplianceAgent", "Pilot-Operating-Procedure-BankComplianceAgent", "CI-CD-Strategy-BankComplianceAgent"]);
}

addTitleSlide();
addAgendaSlide(2);
addCustomerRequirementsSlide(3);
addSuccessCriteriaSlide(4);
addSolutionOverviewSlide(5);
addArchitectureSlide(6);
addUiUxSlide(7);
addMonitoringSlide(8);
addSecuritySlide(9);
addCiCdSlide(10);
addReliabilitySlide(11);
addMafSlide(12);
addDevelopmentPlanSlide(13);
addDay2OpsSlide(14);
addNextStepSlide(15);

pptx.writeFile({ fileName: OUT });
