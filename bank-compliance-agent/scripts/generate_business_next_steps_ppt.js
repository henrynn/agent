const fs = require("fs");
const path = require("path");
const PptxGenJS = require("pptxgenjs");

const pptx = new PptxGenJS();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "OpenAI Codex";
pptx.company = "Microsoft";
pptx.subject = "BankCompliance business next steps";
pptx.title = "BankCompliance Business Next Steps";
pptx.lang = "zh-CN";
pptx.theme = {
  headFontFace: "Microsoft YaHei",
  bodyFontFace: "Microsoft YaHei",
  lang: "zh-CN"
};

const OUT = path.join(__dirname, "..", "output", "BankCompliance-Business-Next-Steps-Dark.pptx");
fs.mkdirSync(path.dirname(OUT), { recursive: true });

const W = 13.333;
const H = 7.5;

const COLORS = {
  bg: "08111F",
  bgAlt: "0E1A31",
  panel: "132443",
  panelSoft: "1B2F57",
  text: "F4F7FF",
  muted: "A8B7D7",
  faint: "6F82A8",
  line: "2A4270",
  cyan: "39D5FF",
  teal: "23D39A",
  lime: "9DDB62",
  gold: "FFBF47",
  coral: "FF8A64"
};

function addBackdrop(slide) {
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
    h: 0.22,
    line: { color: COLORS.cyan, transparency: 100 },
    fill: { color: COLORS.cyan }
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 10.2,
    y: -0.35,
    w: 3.8,
    h: 2.0,
    line: { color: COLORS.cyan, transparency: 100 },
    fill: { color: COLORS.cyan, transparency: 84 }
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: -0.8,
    y: 5.7,
    w: 3.2,
    h: 1.9,
    line: { color: COLORS.lime, transparency: 100 },
    fill: { color: COLORS.lime, transparency: 92 }
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 0.42,
    y: 0.46,
    w: 12.48,
    h: 6.58,
    rectRadius: 0.08,
    line: { color: COLORS.line, width: 1 },
    fill: { color: COLORS.bgAlt, transparency: 10 }
  });
}

function addHeader(slide) {
  slide.addText("BANKCOMPLIANCE / BUSINESS NEXT STEPS", {
    x: 0.84,
    y: 0.58,
    w: 4.2,
    h: 0.18,
    fontFace: "Aptos",
    fontSize: 9,
    bold: true,
    color: COLORS.cyan,
    charSpacing: 1.2,
    margin: 0
  });
  slide.addText("Next Focus: move from demoable MVP to controlled pilot and value proof", {
    x: 0.84,
    y: 0.86,
    w: 8.9,
    h: 0.5,
    fontFace: "Aptos",
    fontSize: 24,
    bold: true,
    color: COLORS.text,
    margin: 0,
    fit: "shrink"
  });
  slide.addText("The repository already covers Waves 1-5 and pilot readiness, so the business conversation should now shift from feature building to ROI proof, governance closure, and scalable expansion.", {
    x: 0.86,
    y: 1.38,
    w: 8.95,
    h: 0.38,
    fontFace: "Aptos",
    fontSize: 10.5,
    color: COLORS.muted,
    margin: 0,
    fit: "shrink"
  });

  slide.addShape(pptx.ShapeType.roundRect, {
    x: 10.03,
    y: 0.82,
    w: 2.1,
    h: 1.0,
    rectRadius: 0.06,
    line: { color: COLORS.line, width: 1 },
    fill: { color: COLORS.panel }
  });
  slide.addText("North Star", {
    x: 10.22,
    y: 0.98,
    w: 1.0,
    h: 0.14,
    fontFace: "Aptos",
    fontSize: 8.5,
    bold: true,
    color: COLORS.lime,
    margin: 0
  });
  slide.addText("Prove the pilot first, then scale markets, products, and portfolio lanes behind KPI gates.", {
    x: 10.22,
    y: 1.18,
    w: 1.7,
    h: 0.42,
    fontFace: "Aptos",
    fontSize: 10,
    color: COLORS.text,
    margin: 0,
    fit: "shrink"
  });
}

function addRoadmap(slide) {
  const lineY = 4.14;
  const left = 1.15;
  const right = 11.95;
  const centers = [1.7, 4.25, 6.8, 9.35];
  const titles = ["Pilot Launch", "Value Proof", "Governance Lock-In", "Scaled Rollout"];
  const bodies = [
    "Lock 1-2 business units and high-value use cases first, with priority on HK/SG and selected cross-border investment products.",
    "Track real-case TAT, escalation rate, reviewer effort, and alert adoption to create credible business value evidence.",
    "Operationalize the pilot SOP, maker-checker controls, exception handling, audit evidence, and feature flags.",
    "Expand to more jurisdictions, products, and portfolio lanes only after KPI thresholds are met."
  ];
  const accents = [COLORS.cyan, COLORS.teal, COLORS.gold, COLORS.lime];

  slide.addText("Business path forward", {
    x: 0.88,
    y: 2.0,
    w: 2.2,
    h: 0.2,
    fontFace: "Aptos",
    fontSize: 13,
    bold: true,
    color: COLORS.text,
    margin: 0
  });
  slide.addText("The core logic is not to keep adding features, but to prove pilot value and governance readiness first.", {
    x: 0.88,
    y: 2.24,
    w: 5.8,
    h: 0.2,
    fontFace: "Aptos",
    fontSize: 9.5,
    color: COLORS.faint,
    margin: 0
  });

  slide.addShape(pptx.ShapeType.line, {
    x: left,
    y: lineY,
    w: right - left,
    h: 0,
    line: { color: COLORS.line, width: 2.2 }
  });

  centers.forEach((x, index) => {
    slide.addShape(pptx.ShapeType.ellipse, {
      x: x - 0.17,
      y: lineY - 0.17,
      w: 0.34,
      h: 0.34,
      line: { color: accents[index], width: 1.2 },
      fill: { color: accents[index] }
    });

    slide.addText(`0${index + 1}`, {
      x: x - 0.2,
      y: 2.6,
      w: 0.42,
      h: 0.24,
      fontFace: "Aptos",
      fontSize: 18,
      bold: true,
      color: accents[index],
      align: "center",
      margin: 0
    });

    slide.addText(titles[index], {
      x: x - 0.62,
      y: 2.98,
      w: 1.5,
      h: 0.24,
      fontFace: "Aptos",
      fontSize: 12,
      bold: true,
      color: COLORS.text,
      align: "center",
      margin: 0,
      fit: "shrink"
    });

    slide.addText(bodies[index], {
      x: x - 0.92,
      y: 4.42,
      w: 1.88,
      h: 1.05,
      fontFace: "Aptos",
      fontSize: 9.3,
      color: COLORS.muted,
      align: "left",
      valign: "top",
      margin: 0,
      breakLine: false,
      fit: "shrink"
    });
  });
}

function addMetrics(slide) {
  const cards = [
    {
      x: 0.88,
      label: "Efficiency Goal",
      value: "2 weeks -> 2 days",
      detail: "Target first-pass compliance review cycle time",
      accent: COLORS.cyan
    },
    {
      x: 4.45,
      label: "Scale Gate",
      value: "5+ markets",
      detail: "Prove repeatability inside Phase 1 before expansion",
      accent: COLORS.gold
    },
    {
      x: 8.02,
      label: "Business Value",
      value: "No linear HC",
      detail: "Avoid linear legal and compliance headcount growth",
      accent: COLORS.lime
    }
  ];

  cards.forEach((card) => {
    slide.addShape(pptx.ShapeType.roundRect, {
      x: card.x,
      y: 5.75,
      w: 3.0,
      h: 0.98,
      rectRadius: 0.05,
      line: { color: COLORS.line, width: 1 },
      fill: { color: COLORS.panel }
    });
    slide.addText(card.label, {
      x: card.x + 0.16,
      y: 5.91,
      w: 0.95,
      h: 0.12,
      fontFace: "Aptos",
      fontSize: 8.5,
      bold: true,
      color: COLORS.muted,
      margin: 0
    });
    slide.addText(card.value, {
      x: card.x + 0.16,
      y: 6.12,
      w: 2.45,
      h: 0.22,
      fontFace: "Aptos",
      fontSize: 18,
      bold: true,
      color: card.accent,
      margin: 0,
      fit: "shrink"
    });
    slide.addText(card.detail, {
      x: card.x + 0.16,
      y: 6.42,
      w: 2.56,
      h: 0.14,
      fontFace: "Aptos",
      fontSize: 8.8,
      color: COLORS.muted,
      margin: 0,
      fit: "shrink"
    });
  });
}

function addFooter(slide) {
  slide.addText("Source docs: README | Requirements Analysis | Execution Plan | Pilot Operating Procedure | Wave-5 Validation", {
    x: 0.88,
    y: 6.92,
    w: 11.65,
    h: 0.12,
    fontFace: "Aptos",
    fontSize: 7.8,
    color: COLORS.faint,
    margin: 0,
    fit: "shrink"
  });
}

function buildDeck() {
  const slide = pptx.addSlide();
  addBackdrop(slide);
  addHeader(slide);
  addRoadmap(slide);
  addMetrics(slide);
  addFooter(slide);
}

async function main() {
  buildDeck();
  await pptx.writeFile({ fileName: OUT });
  console.log(OUT);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
