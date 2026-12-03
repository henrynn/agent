const fs = require("fs");
const path = require("path");
const PptxGenJS = require("pptxgenjs");

const pptx = new PptxGenJS();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "OpenAI Codex";
pptx.company = "Microsoft";
pptx.subject = "BankCompliance architecture diagrams rebuilt from reference images";
pptx.title = "BankCompliance Architecture Reconstruction";
pptx.lang = "en-US";
pptx.theme = {
  headFontFace: "Aptos",
  bodyFontFace: "Aptos",
  lang: "en-US"
};

const W = 13.333;
const H = 7.5;
const OUT = path.join(
  __dirname,
  "..",
  "outputs",
  "BankCompliance_Architecture_Rebuilt_From_Images_20260515.pptx"
);

const C = {
  bg: "F3F3F5",
  nodeFill: "E8E8F6",
  nodeLine: "C7C9F1",
  nodeText: "40404A",
  line: "303030",
  dbFill: "DFE0F6",
  dbTop: "ECECFA",
  dbBottom: "CDD0F2"
};

fs.mkdirSync(path.dirname(OUT), { recursive: true });

function addSlideBase(slide) {
  slide.background = { color: C.bg };
  slide.addShape(pptx.ShapeType.rect, {
    x: 0,
    y: 0,
    w: W,
    h: H,
    line: { color: C.bg, transparency: 100 },
    fill: { color: C.bg }
  });
}

function addNode(slide, x, y, w, h, text, opts = {}) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x,
    y,
    w,
    h,
    rectRadius: 0.04,
    line: { color: opts.line || C.nodeLine, width: opts.lineWidth || 1 },
    fill: { color: opts.fill || C.nodeFill }
  });

  slide.addText(text, {
    x: x + 0.08,
    y: y + 0.08,
    w: w - 0.16,
    h: h - 0.16,
    fontFace: "Aptos",
    fontSize: opts.fontSize || 8.5,
    color: opts.color || C.nodeText,
    bold: opts.bold || false,
    align: "center",
    valign: "mid",
    margin: 0,
    fit: "shrink"
  });
}

function addDatabase(slide, x, y, w, h, text) {
  const ellipseH = Math.min(0.28, h * 0.24);
  slide.addShape(pptx.ShapeType.rect, {
    x,
    y: y + ellipseH / 2,
    w,
    h: h - ellipseH,
    line: { color: C.nodeLine, width: 1 },
    fill: { color: C.dbFill }
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x,
    y,
    w,
    h: ellipseH,
    line: { color: C.nodeLine, width: 1 },
    fill: { color: C.dbTop }
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x,
    y: y + h - ellipseH,
    w,
    h: ellipseH,
    line: { color: C.nodeLine, width: 1 },
    fill: { color: C.dbBottom }
  });
  slide.addText(text, {
    x: x + 0.1,
    y: y + 0.18,
    w: w - 0.2,
    h: h - 0.36,
    fontFace: "Aptos",
    fontSize: 8.5,
    color: C.nodeText,
    align: "center",
    valign: "mid",
    margin: 0,
    fit: "shrink"
  });
}

function drawLine(slide, x1, y1, x2, y2, arrow = false, width = 1) {
  slide.addShape(pptx.ShapeType.line, {
    x: Math.min(x1, x2),
    y: Math.min(y1, y2),
    w: Math.abs(x2 - x1),
    h: Math.abs(y2 - y1),
    line: {
      color: C.line,
      width,
      beginArrowType: "none",
      endArrowType: arrow ? "triangle" : "none"
    },
    flipH: x2 < x1,
    flipV: y2 < y1
  });
}

function drawPolyline(slide, points, arrowAtEnd = true, width = 1) {
  for (let i = 0; i < points.length - 1; i += 1) {
    const start = points[i];
    const end = points[i + 1];
    drawLine(slide, start[0], start[1], end[0], end[1], arrowAtEnd && i === points.length - 2, width);
  }
}

function buildSlide1() {
  const slide = pptx.addSlide();
  addSlideBase(slide);

  addNode(slide, 0.15, 1.9, 1.4, 0.56, "Official Sources and Source\nRegistry");
  addNode(slide, 1.85, 1.92, 1.28, 0.5, "Regulatory Update Workflow");
  addDatabase(slide, 3.45, 1.7, 1.02, 0.78, "Persistence Repository");

  addNode(slide, 8.15, 1.18, 0.68, 0.42, "Audit Service", { fontSize: 7.8 });
  addNode(slide, 9.25, 0.88, 1.0, 0.42, "FastAPI API Gateway", { fontSize: 7.5 });
  addNode(slide, 11.93, 0.86, 1.02, 0.42, "React Reviewer Workbench", { fontSize: 7.5 });
  addNode(slide, 10.55, 1.28, 0.92, 0.42, "AG-UI Session Endpoints", { fontSize: 7.5 });
  addNode(slide, 7.95, 2.72, 0.95, 0.42, "Foundry IQ Gateway", { fontSize: 7.8 });

  addNode(slide, 0.25, 3.82, 1.24, 0.46, "Case Intake and Case APIs", { fontSize: 7.6 });
  addNode(slide, 1.8, 3.82, 1.36, 0.52, "Proposal Assessment Workflow");
  addNode(slide, 4.8, 4.18, 1.4, 0.62, "Candidate Rules and Approved\nRules", { fontSize: 7.6 });
  addNode(slide, 5.05, 5.55, 0.88, 0.46, "Scheduler Service", { fontSize: 7.8 });
  addNode(slide, 6.45, 5.68, 1.15, 0.46, "Portfolio Impact Workflow", { fontSize: 7.8 });

  drawLine(slide, 1.56, 2.18, 1.84, 2.18, true);
  drawLine(slide, 1.5, 4.05, 1.8, 4.05, true);
  drawLine(slide, 3.15, 2.15, 3.45, 2.02, true);
  drawLine(slide, 3.15, 4.1, 3.45, 2.45, true);

  drawPolyline(slide, [
    [2.62, 1.92],
    [3.05, 1.15],
    [8.12, 1.15]
  ]);
  drawPolyline(slide, [
    [4.1, 1.72],
    [4.1, 0.72],
    [9.25, 0.72]
  ]);
  drawPolyline(slide, [
    [4.28, 1.72],
    [4.28, 0.3],
    [11.93, 0.3]
  ]);

  drawLine(slide, 4.47, 1.39, 8.15, 1.39, true);
  drawLine(slide, 8.83, 1.39, 9.25, 1.09, true);
  drawLine(slide, 10.25, 1.09, 11.93, 1.09, true);
  drawLine(slide, 10.24, 1.1, 10.55, 1.49, true);
  drawLine(slide, 11.47, 1.49, 11.93, 1.09, true);

  drawPolyline(slide, [
    [4.45, 2.12],
    [7.95, 2.12],
    [7.95, 2.93]
  ]);
  drawLine(slide, 8.9, 2.93, 9.25, 1.3, true);
  drawPolyline(slide, [
    [4.2, 2.28],
    [7.6, 2.28],
    [8.25, 2.93]
  ]);

  drawPolyline(slide, [
    [2.45, 4.34],
    [2.45, 5.92],
    [5.05, 5.78]
  ]);
  drawLine(slide, 4.47, 2.28, 5.05, 5.55, true);
  drawLine(slide, 5.93, 5.78, 6.45, 5.91, true);
  drawLine(slide, 6.2, 4.8, 6.82, 5.68, true);
  drawPolyline(slide, [
    [7.6, 5.9],
    [8.1, 5.0],
    [8.3, 3.14]
  ]);
  drawPolyline(slide, [
    [4.15, 2.45],
    [4.55, 5.95],
    [6.92, 5.95]
  ]);
}

function buildSlide2() {
  const slide = pptx.addSlide();
  addSlideBase(slide);

  addNode(slide, 6.85, 0.45, 1.02, 0.42, "Reviewer Browser", { fontSize: 8 });
  addNode(slide, 6.8, 1.38, 1.16, 0.56, "Azure Container App\nFrontend");
  addNode(slide, 6.8, 2.38, 1.16, 0.62, "Azure Container App\nBackend FastAPI");

  addNode(slide, 0.6, 4.1, 1.65, 0.58, "Public Regulatory Storage\nAccount");
  addNode(slide, 2.55, 4.08, 1.5, 0.58, "Confidential Storage Accounts\nper allowed region");
  addNode(slide, 4.4, 4.12, 1.35, 0.54, "Log Analytics Workspace");
  addNode(slide, 6.0, 4.18, 1.42, 0.5, "Scheduler Sidecar Container");
  addNode(slide, 10.9, 4.08, 1.62, 0.58, "User Assigned Managed\nIdentity");

  addDatabase(slide, 2.8, 5.72, 1.5, 0.92, "Azure Database for\nPostgreSQL");
  addNode(slide, 8.05, 6.0, 0.9, 0.46, "Application Insights", { fontSize: 7.8 });
  addNode(slide, 9.38, 6.0, 0.9, 0.46, "Azure Key Vault", { fontSize: 7.8 });
  addNode(slide, 10.8, 6.0, 1.1, 0.46, "Azure Container Registry", { fontSize: 7.6 });
  addNode(slide, 12.46, 5.9, 0.9, 0.58, "Azure OpenAI\noptional", { fontSize: 7.8 });

  drawLine(slide, 7.36, 0.87, 7.36, 1.38, true);
  drawLine(slide, 7.38, 1.94, 7.38, 2.38, true);

  drawPolyline(slide, [
    [6.9, 2.78],
    [0.35, 3.78],
    [0.35, 4.1],
    [1.42, 4.1]
  ]);
  drawPolyline(slide, [
    [6.95, 2.74],
    [3.3, 3.66],
    [3.3, 4.08]
  ]);
  drawPolyline(slide, [
    [7.1, 2.7],
    [5.08, 3.76],
    [5.08, 4.12]
  ]);
  drawLine(slide, 7.38, 3.0, 7.38, 4.18, true);
  drawPolyline(slide, [
    [7.62, 2.74],
    [11.72, 3.75],
    [11.72, 4.08]
  ]);

  drawPolyline(slide, [
    [7.04, 3.0],
    [7.04, 5.96],
    [8.05, 5.96]
  ]);
  drawPolyline(slide, [
    [7.55, 3.0],
    [7.9, 5.96],
    [9.38, 5.96]
  ]);
  drawPolyline(slide, [
    [8.1, 2.92],
    [8.9, 5.96],
    [10.8, 5.96]
  ]);
  drawPolyline(slide, [
    [7.95, 2.88],
    [12.9, 3.78],
    [12.9, 5.9]
  ]);

  drawPolyline(slide, [
    [1.0, 4.68],
    [1.0, 5.42],
    [2.8, 6.12]
  ]);
  drawPolyline(slide, [
    [6.95, 4.68],
    [6.95, 5.34],
    [4.3, 6.1]
  ]);
  drawPolyline(slide, [
    [7.36, 3.0],
    [7.36, 5.42],
    [4.3, 6.1]
  ]);

  drawPolyline(slide, [
    [11.72, 4.66],
    [11.72, 5.96],
    [9.83, 5.96]
  ]);
  drawPolyline(slide, [
    [11.9, 4.66],
    [11.9, 5.96],
    [11.2, 5.96]
  ]);
  drawPolyline(slide, [
    [12.52, 4.48],
    [12.98, 5.35],
    [12.98, 5.9]
  ]);
}

buildSlide1();
buildSlide2();

pptx.writeFile({ fileName: OUT }).then(() => {
  console.log(OUT);
});
