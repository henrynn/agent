const fs = require('fs');
const path = require('path');

const outDir = path.resolve(__dirname, '..', 'artifacts');
fs.mkdirSync(outDir, { recursive: true });

const W = 1440;
const H = 1024;
const GAP_X = 120;
const GAP_Y = 140;
const MARGIN_X = 100;
const MARGIN_Y = 120;
const COLS = 2;
const TOTAL_W = MARGIN_X * 2 + W * COLS + GAP_X;
const TOTAL_H = MARGIN_Y * 2 + H * 3 + GAP_Y * 2 + 120;

const C = {
  bg: '#F4F6F8',
  canvas: '#E9EEF3',
  surface: '#FFFFFF',
  surface2: '#F8FAFC',
  text: '#142033',
  muted: '#667085',
  primary: '#0F4C81',
  primaryDark: '#0C3B64',
  accent: '#137C72',
  accentSoft: '#E8F6F4',
  warning: '#C88900',
  warningSoft: '#FFF5D6',
  danger: '#B42318',
  dangerSoft: '#FEECEB',
  info: '#175CD3',
  infoSoft: '#EFF4FF',
  success: '#117A37',
  successSoft: '#EAF7EE',
  border: '#D7DEE7',
  borderStrong: '#B8C4D3',
  slate: '#475467',
  shadow: 'rgba(16,24,40,0.08)'
};

function esc(v) {
  return String(v)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function rect(x, y, w, h, fill, rx = 16, stroke = C.border, sw = 1) {
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`;
}

function text(x, y, value, size = 14, fill = C.text, weight = 400, anchor = 'start') {
  return `<text x="${x}" y="${y}" fill="${fill}" font-family="Segoe UI, Aptos, Arial, sans-serif" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}">${esc(value)}</text>`;
}

function mono(x, y, value, size = 12, fill = C.muted, weight = 500) {
  return `<text x="${x}" y="${y}" fill="${fill}" font-family="Cascadia Mono, Consolas, monospace" font-size="${size}" font-weight="${weight}">${esc(value)}</text>`;
}

function pill(x, y, label, bg, fg, w = null) {
  const width = w || Math.max(72, label.length * 7 + 24);
  return `
    <rect x="${x}" y="${y}" width="${width}" height="28" rx="14" fill="${bg}" stroke="none"/>
    <text x="${x + width / 2}" y="${y + 19}" fill="${fg}" font-family="Segoe UI, Aptos, Arial, sans-serif" font-size="12" font-weight="700" text-anchor="middle">${esc(label)}</text>
  `;
}

function line(x1, y1, x2, y2, stroke = C.border, sw = 1) {
  return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${sw}"/>`;
}

function card(x, y, w, h, title, body, tone = 'primary') {
  const map = {
    primary: [C.infoSoft, C.primary],
    warning: [C.warningSoft, C.warning],
    danger: [C.dangerSoft, C.danger],
    success: [C.successSoft, C.success]
  };
  const [soft, strong] = map[tone];
  return `
    ${rect(x, y, w, h, C.surface)}
    <rect x="${x}" y="${y}" width="${w}" height="6" rx="16" fill="${strong}" stroke="none"/>
    ${text(x + 20, y + 38, title, 14, C.muted, 600)}
    ${text(x + 20, y + 84, body, 34, C.text, 700)}
    ${pill(x + 20, y + h - 46, tone === 'danger' ? 'Needs action' : 'Operational', soft, strong, 116)}
  `;
}

function shell(title, subtitle, activeNav) {
  const items = ['Overview', 'Regulatory Watch', 'Cases', 'Rule Governance', 'Impact & Alerts', 'Audit', 'Admin'];
  let nav = rect(0, 0, 88, H, '#F0F4F8', 0, '#E3EAF2');
  nav += rect(20, 22, 48, 48, C.primary, 14, 'none', 0);
  nav += text(44, 54, 'BC', 18, '#fff', 700, 'middle');
  items.forEach((item, i) => {
    const y = 110 + i * 94;
    const active = item === activeNav;
    nav += active ? rect(12, y - 8, 64, 72, '#EAF2FA', 16, 'none', 0) : '';
    nav += `<circle cx="44" cy="${y + 16}" r="16" fill="${active ? C.primary : '#D7E2EE'}"/>`;
    nav += text(44, y + 50, item.split(' ')[0], 10, active ? C.primary : C.muted, active ? 700 : 600, 'middle');
  });

  let top = rect(112, 20, W - 136, 64, C.surface, 18);
  top += rect(134, 34, 340, 36, C.surface2, 18);
  top += text(152, 57, 'Search case, rule, source, or alert', 13, '#98A2B3', 500);
  top += pill(W - 290, 38, 'Production', C.accentSoft, C.accent, 104);
  top += rect(W - 168, 32, 44, 44, C.surface2, 14);
  top += text(W - 146, 60, '12', 13, C.danger, 700, 'middle');
  top += `<circle cx="${W - 68}" cy="54" r="20" fill="${C.primary}"/>`;
  top += text(W - 68, 60, 'LC', 13, '#fff', 700, 'middle');

  let header = text(112, 132, title, 34, C.text, 700);
  header += text(112, 160, subtitle, 15, C.muted, 500);
  header += rect(W - 290, 112, 160, 40, C.surface, 14);
  header += text(W - 210, 138, 'Export Briefing', 13, C.text, 600, 'middle');
  header += rect(W - 120, 112, 96, 40, C.primary, 14, 'none', 0);
  header += text(W - 72, 138, 'Review', 13, '#fff', 700, 'middle');

  return `<g>${nav}${top}${header}</g>`;
}

function overviewScreen() {
  let s = shell('Overview', 'Cross-border compliance posture across jurisdictions, cases, and governed rule changes', 'Overview');
  const x0 = 112;
  const y0 = 192;
  const widths = [224, 224, 224, 224, 224];
  const labels = [
    ['Critical Alerts', '12', 'danger'],
    ['Pending Approvals', '28', 'warning'],
    ['Cases at Risk', '19', 'warning'],
    ['New Updates', '46', 'primary'],
    ['Awaiting Activation', '9', 'success']
  ];
  let curX = x0;
  labels.forEach(([a, b, t], i) => {
    s += card(curX, y0, widths[i], 126, a, b, t);
    curX += widths[i] + 16;
  });

  s += rect(112, 338, 444, 276, C.surface);
  s += text(136, 372, 'Critical Alerts', 20, C.text, 700);
  [
    ['CRITICAL', 'HKMA circular updated suitability wording', 'Hong Kong', C.dangerSoft, C.danger],
    ['HIGH', 'MAS enforcement notice affects booking path', 'Singapore', C.warningSoft, C.warning],
    ['HIGH', 'CSRC disclosure threshold change', 'Mainland China', C.warningSoft, C.warning]
  ].forEach((row, idx) => {
    const y = 392 + idx * 66;
    s += rect(136, y, 396, 52, '#FBFCFD', 14);
    s += pill(152, y + 12, row[0], row[3], row[4], 84);
    s += text(246, y + 24, row[1], 14, C.text, 600);
    s += mono(246, y + 42, row[2]);
  });

  s += rect(576, 338, 752, 276, C.surface);
  s += text(600, 372, 'Workflow Progress Board', 20, C.text, 700);
  const cols = ['Detected', 'In Review', 'Awaiting Approval', 'Scheduled', 'Published'];
  cols.forEach((col, idx) => {
    const x = 600 + idx * 146;
    s += rect(x, 394, 128, 188, '#FBFCFD', 16);
    s += text(x + 16, 420, col, 12, C.slate, 700);
    s += pill(x + 16, 432, String(3 + idx), C.infoSoft, C.info, 40);
    for (let i = 0; i < 3; i++) {
      s += rect(x + 12, 470 + i * 34, 104, 24, '#F2F6FA', 10, 'none', 0);
    }
  });

  s += rect(112, 634, 584, 278, C.surface);
  s += text(136, 668, 'Source Health by Jurisdiction', 20, C.text, 700);
  ['Hong Kong', 'Singapore', 'Mainland China', 'Luxembourg', 'United Kingdom'].forEach((j, i) => {
    const y = 708 + i * 38;
    s += line(136, y + 18, 672, y + 18);
    s += text(144, y, j, 14, C.text, 600);
    s += pill(350, y - 16, i < 3 ? 'Healthy' : i === 3 ? 'Lagging' : 'Stable', i < 3 ? C.successSoft : C.warningSoft, i < 3 ? C.success : C.warning, 88);
    s += mono(456, y, i === 3 ? '2 failures' : '0 failures');
    s += mono(576, y, '5m ago');
  });

  s += rect(716, 634, 612, 278, C.surface);
  s += text(740, 668, 'Impact Summary', 20, C.text, 700);
  s += rect(740, 700, 246, 188, '#EEF4F8', 20);
  s += text(774, 732, 'Geographic Exposure', 16, C.text, 700);
  s += '<circle cx="830" cy="794" r="52" fill="#DCE7F2"/>';
  s += '<circle cx="808" cy="778" r="14" fill="#F59E0B"/>';
  s += '<circle cx="852" cy="814" r="16" fill="#B42318"/>';
  s += rect(1006, 700, 298, 188, '#FBFCFD', 20);
  s += text(1030, 732, 'Exposure by Severity', 16, C.text, 700);
  [0, 1, 2, 3].forEach(i => {
    const y = 760 + i * 30;
    s += rect(1030, y, 220, 16, '#E8EDF3', 8, 'none', 0);
    s += rect(1030, y, 160 - i * 18, 16, [C.danger, C.warning, C.info, C.accent][i], 8, 'none', 0);
  });
  return s;
}

function regulatoryWatchScreen() {
  let s = shell('Regulatory Watch', 'Monitor official regulatory changes, assess relevance, and route governed actions', 'Regulatory Watch');
  s += rect(112, 192, 1216, 52, C.surface, 18);
  ['Jurisdiction', 'Regulator', 'Severity', 'Update Type', 'Date', 'Confidence', 'Saved View'].forEach((f, i) => {
    s += rect(132 + i * 170, 202, i === 6 ? 144 : 150, 32, C.surface2, 12);
    s += text(148 + i * 170, 223, f, 12, C.slate, 600);
  });

  s += rect(112, 264, 320, 648, C.surface);
  s += text(136, 298, 'Incoming Updates', 20, C.text, 700);
  const updates = [
    'SFC revised disclosure guidance for structured note distribution',
    'MAS notice on accredited investor suitability controls',
    'HKMA circular on client risk acknowledgement wording',
    'CSRC update to cross-border marketing restrictions',
    'FCA consultation affecting investor communications',
    'CSSF reminder on documentation retention obligations'
  ];
  updates.forEach((u, i) => {
    const y = 326 + i * 94;
    s += rect(132, y, 280, 78, i === 0 ? '#EEF4FF' : '#FBFCFD', 16, i === 0 ? C.info : C.border);
    s += text(148, y + 24, i % 2 === 0 ? 'SFC / HK' : 'MAS / SG', 11, C.muted, 700);
    s += text(148, y + 46, u.slice(0, 34), 13, C.text, 700);
    s += mono(148, y + 66, 'confidence 0.' + (82 - i * 4) + '   2 attachments');
  });

  s += rect(452, 264, 492, 648, C.surface);
  s += text(476, 298, 'Selected Update', 20, C.text, 700);
  s += text(476, 334, 'SFC issues revised guidance on distribution disclosures for cross-border structured notes', 18, C.text, 700);
  s += pill(476, 354, 'High Severity', C.warningSoft, C.warning, 104);
  s += pill(590, 354, 'HK', C.infoSoft, C.info, 46);
  s += pill(646, 354, 'Effective 2026-05-15', C.accentSoft, C.accent, 150);
  const sections = [
    ['AI Summary', 'Disclosure wording requirements tightened for retail distribution. Existing memo templates no longer satisfy the new explicit acknowledgement language.'],
    ['Potential Obligation Changes', 'Enhanced disclosure wording required before execution. Investor acknowledgement evidence must be retained. Legacy memo template is insufficient for new issuance.'],
    ['Affected Products', 'Structured notes, discretionary distribution packs, retail cross-border product memos.'],
    ['Open Questions', 'Does the wording change apply to transitional offers launched before the effective date?']
  ];
  let yy = 408;
  sections.forEach(([title, body]) => {
    s += text(476, yy, title, 15, C.primary, 700);
    s += rect(476, yy + 12, 444, 86, '#FBFCFD', 14);
    s += text(492, yy + 40, body, 13, C.text, 500);
    yy += 118;
  });
  s += rect(476, 848, 444, 44, C.primary, 14, 'none', 0);
  s += text(698, 876, 'Create Candidate Rule', 14, '#fff', 700, 'middle');

  s += rect(964, 264, 364, 648, C.surface);
  s += text(988, 298, 'Evidence Rail', 20, C.text, 700);
  ['Evidence', 'Source Metadata', 'Attachments', 'Workflow', 'Related Versions'].forEach((h, i) => {
    const y = 326 + i * 112;
    s += text(988, y, h, 15, C.primary, 700);
    s += rect(988, y + 12, 316, 74, '#FBFCFD', 14);
    s += mono(1004, y + 36, 'CIT-' + (1024 + i));
    s += text(1004, y + 58, h === 'Workflow' ? 'Detected -> Reviewed -> Escalated' : 'Source-backed detail and linked evidence passage', 12, C.text, 500);
  });
  return s;
}

function casesQueueScreen() {
  let s = shell('Cases', 'Cross-border investment proposals requiring review, action, or monitoring', 'Cases');
  s += rect(112, 192, 1216, 56, C.surface, 18);
  ['All Active', 'High Risk', 'Awaiting Legal', 'SLA Breach Today', 'My Queue'].forEach((t, i) => {
    s += pill(132 + i * 128, 206, t, i === 0 ? C.infoSoft : '#EEF2F6', i === 0 ? C.info : C.slate, 112);
  });
  s += rect(112, 268, 930, 644, C.surface);
  s += text(136, 304, 'Case Queue', 20, C.text, 700);
  const cols = ['Case ID', 'Client / Product', 'Jurisdictions', 'Risk', 'Stage', 'SLA', 'Owner', 'Recommendation'];
  let cx = 136;
  const widths = [110, 210, 120, 70, 150, 90, 90, 150];
  cols.forEach((c, i) => {
    s += text(cx, 340, c, 12, C.slate, 700);
    cx += widths[i];
  });
  for (let r = 0; r < 9; r++) {
    const y = 360 + r * 56;
    s += line(136, y, 1018, y);
    const vals = [
      `CASE-${20481 + r}`,
      r % 2 ? 'NorthBridge / Note' : 'Aurora / Fund',
      r % 2 ? 'HK, SG, LU' : 'CN, HK',
      String(82 - r * 4),
      r % 3 ? 'Awaiting Legal' : 'Analyst Review',
      `${3 + r}h`,
      r % 2 ? 'A. Chen' : 'M. Lin',
      r % 2 ? 'Escalate' : 'Proceed w/ conditions'
    ];
    let x = 136;
    vals.forEach((v, i) => {
      if (i === 3) s += pill(x, y + 10, v, Number(v) > 75 ? C.dangerSoft : C.warningSoft, Number(v) > 75 ? C.danger : C.warning, 48);
      else s += text(x, y + 28, v, 12, C.text, i === 0 ? 700 : 500);
      x += widths[i];
    });
  }
  s += rect(1062, 268, 266, 644, C.surface);
  s += text(1086, 304, 'Quick Detail', 20, C.text, 700);
  ['Case Snapshot', 'Missing Documents', 'Top Rule Conflicts', 'Last Activity', 'Quick Actions'].forEach((t, i) => {
    const y = 334 + i * 108;
    s += text(1086, y, t, 15, C.primary, 700);
    s += rect(1086, y + 12, 218, 70, '#FBFCFD', 14);
  });
  return s;
}

function caseWorkspaceScreen() {
  let s = shell('Case Workspace', 'One-case decision workspace with recommendation, evidence, and approval history', 'Cases');
  s += mono(112, 196, 'CASE-CBI-20481');
  s += text(112, 232, 'NorthBridge Family Office / Structured Note Distribution Review', 20, C.text, 700);

  s += rect(112, 268, 292, 644, C.surface);
  ['Case Facts', 'Client Classification', 'Jurisdiction Map', 'Attached Documents'].forEach((t, i) => {
    const y = 300 + i * 148;
    s += text(136, y, t, 16, C.primary, 700);
    s += rect(136, y + 14, 244, 104, '#FBFCFD', 14);
  });

  s += rect(424, 268, 516, 644, C.surface);
  s += rect(448, 292, 468, 104, '#EAF7EE', 18, 'none', 0);
  s += text(472, 330, 'Proceed with Conditions', 24, C.success, 700);
  s += text(472, 358, 'Distribution may proceed only if enhanced disclosure wording and investor classification evidence are attached before execution.', 13, C.text, 500);
  ['Risk Factor Breakdown', 'Conditions to Proceed', 'Missing Documents', 'Next Actions'].forEach((t, i) => {
    const y = 432 + i * 112;
    s += text(448, y, t, 16, C.primary, 700);
    s += rect(448, y + 14, 468, 74, '#FBFCFD', 14);
  });

  s += rect(960, 268, 368, 644, C.surface);
  ['Cited Regulation Snippets', 'Active Rule Versions', 'Agent Reasoning Summary', 'Approval History'].forEach((t, i) => {
    const y = 300 + i * 148;
    s += text(984, y, t, 16, C.primary, 700);
    s += rect(984, y + 14, 320, 104, '#FBFCFD', 14);
  });
  s += rect(448, 854, 142, 40, C.surface2, 14);
  s += text(519, 880, 'Submit Review', 13, C.text, 700, 'middle');
  s += rect(602, 854, 160, 40, C.surface2, 14);
  s += text(682, 880, 'Legal Opinion', 13, C.text, 700, 'middle');
  s += rect(774, 854, 142, 40, C.primary, 14, 'none', 0);
  s += text(845, 880, 'Approve', 13, '#fff', 700, 'middle');
  return s;
}

function ruleGovernanceScreen() {
  let s = shell('Candidate Rule Review', 'Governed review of AI-proposed rule changes before draft or production activation', 'Rule Governance');
  s += rect(112, 194, 1216, 46, C.surface, 18);
  s += pill(132, 203, 'AI Proposed', C.infoSoft, C.info, 100);
  s += pill(242, 203, 'High Severity', C.warningSoft, C.warning, 108);
  s += pill(360, 203, 'Effective 2026-05-15', C.accentSoft, C.accent, 150);
  s += pill(522, 203, 'Confidence 0.83', C.surface2, C.text, 122);

  s += rect(112, 260, 280, 652, C.surface);
  ['Decision Panel', 'Reviewer Notes', 'Approval Policy Checks'].forEach((t, i) => {
    const y = 292 + i * 190;
    s += text(136, y, t, 16, C.primary, 700);
    s += rect(136, y + 14, 232, 134, '#FBFCFD', 14);
  });
  ['Approve', 'Reject', 'Request Changes', 'Approve as Draft', 'Schedule Activation'].forEach((t, i) => {
    s += rect(136, 820 + (i > 2 ? 46 : 0), 104 + (i % 2) * 20, 36, i === 0 ? C.primary : C.surface2, 12, 'none', 0);
    s += text(188 + (i % 2) * 10, 844 + (i > 2 ? 46 : 0), t, 12, i === 0 ? '#fff' : C.text, 700, 'middle');
  });

  s += rect(412, 260, 420, 652, C.surface);
  s += text(436, 294, 'Source Text and Citations', 18, C.text, 700);
  for (let i = 0; i < 6; i++) {
    const y = 326 + i * 92;
    s += rect(436, y, 372, 74, i === 1 ? '#EEF4FF' : '#FBFCFD', 14, i === 1 ? C.info : C.border);
    s += mono(452, y + 24, 'CIT-' + (2101 + i));
    s += text(452, y + 48, 'Linked source passage with highlighted obligation language', 12, C.text, 500);
  }

  s += rect(852, 260, 476, 308, C.surface);
  s += text(876, 294, 'AI Extraction and Normalized Rule Logic', 18, C.text, 700);
  s += rect(876, 320, 428, 220, '#FBFCFD', 14);
  s += pill(896, 338, 'AI Proposed', C.infoSoft, C.info, 92);
  s += text(896, 380, 'Enhanced retail distribution disclosure wording is mandatory before execution.', 14, C.text, 600);
  s += text(896, 412, 'Investor acknowledgement evidence must be retained for audit reconstruction.', 14, C.text, 600);

  s += rect(852, 584, 476, 328, C.surface);
  s += text(876, 618, 'Version Comparison', 18, C.text, 700);
  s += pill(876, 640, 'Current Active', C.surface2, C.text, 108);
  s += pill(994, 640, 'Candidate', C.infoSoft, C.info, 88);
  s += pill(1092, 640, 'Net Delta', C.warningSoft, C.warning, 84);
  for (let i = 0; i < 5; i++) {
    const y = 680 + i * 40;
    s += rect(876, y, 428, 28, '#FBFCFD', 10);
    s += rect(884, y + 6, 8, 16, i % 2 ? C.danger : C.accent, 4, 'none', 0);
  }
  return s;
}

function impactAlertsScreen() {
  let s = shell('Impact & Alerts', 'Operational exposure generated by newly published or amended compliance rules', 'Impact & Alerts');
  const cards = [
    ['Active Alerts', '37', 'danger'],
    ['Impacted Cases', '54', 'warning'],
    ['Impacted Portfolios', '18', 'primary'],
    ['Overdue Remediation', '7', 'danger']
  ];
  cards.forEach((c, i) => {
    s += card(112 + i * 306, 192, 290, 126, c[0], c[1], c[2]);
  });
  s += rect(112, 338, 490, 256, C.surface);
  s += text(136, 372, 'Severity Trend', 20, C.text, 700);
  for (let i = 0; i < 6; i++) {
    const x = 156 + i * 56;
    s += rect(x, 500 - i * 10, 28, 54 + i * 10, C.warning, 8, 'none', 0);
    s += rect(x + 28, 468 - i * 8, 28, 86 + i * 8, C.danger, 8, 'none', 0);
  }

  s += rect(622, 338, 706, 256, C.surface);
  s += text(646, 372, 'Geographic Exposure', 20, C.text, 700);
  s += rect(646, 398, 300, 172, '#EEF4F8', 18);
  s += '<circle cx="760" cy="486" r="56" fill="#DCE7F2"/>';
  s += '<circle cx="736" cy="470" r="18" fill="#F59E0B"/>';
  s += '<circle cx="786" cy="514" r="22" fill="#B42318"/>';
  s += rect(966, 398, 338, 172, '#FBFCFD', 18);
  s += text(990, 430, 'Exposure by Region', 15, C.text, 700);
  ['HK', 'SG', 'CN', 'LU', 'UK'].forEach((r, i) => {
    const y = 456 + i * 24;
    s += text(990, y, r, 12, C.slate, 700);
    s += rect(1022, y - 12, 200, 14, '#E8EDF3', 7, 'none', 0);
    s += rect(1022, y - 12, 160 - i * 18, 14, i < 2 ? C.danger : C.warning, 7, 'none', 0);
  });

  s += rect(112, 614, 726, 298, C.surface);
  s += text(136, 648, 'Impacted Cases', 20, C.text, 700);
  ['CASE-CBI-20481', 'CASE-CBI-20482', 'CASE-CBI-20490', 'CASE-CBI-20502'].forEach((id, i) => {
    const y = 688 + i * 50;
    s += line(136, y, 814, y);
    s += mono(144, y + 22, id);
    s += text(276, y + 22, 'Disclosure wording change', 12, C.text, 500);
    s += pill(528, y + 6, i < 2 ? 'High' : 'Medium', i < 2 ? C.warningSoft : C.infoSoft, i < 2 ? C.warning : C.info, 70);
    s += mono(620, y + 22, i % 2 ? 'A. Chen' : 'M. Lin');
    s += mono(722, y + 22, '2026-05-05');
  });

  s += rect(858, 614, 470, 298, C.surface);
  s += text(882, 648, 'Remediation Aging', 20, C.text, 700);
  ['Amend memo before approval', 'Collect investor acknowledgement', 'Refresh template wording'].forEach((task, i) => {
    const y = 680 + i * 74;
    s += rect(882, y, 422, 58, '#FBFCFD', 14);
    s += text(900, y + 26, task, 13, C.text, 700);
    s += mono(900, y + 44, i === 0 ? 'Owner A. Chen   Due 2026-05-05' : 'Owner M. Lin   Due 2026-05-07');
    s += pill(1188, y + 15, i === 0 ? 'Overdue' : 'Open', i === 0 ? C.dangerSoft : C.warningSoft, i === 0 ? C.danger : C.warning, 88);
  });
  return s;
}

const screens = [
  ['Overview Dashboard', 'Overview-Desktop-1440', overviewScreen()],
  ['Regulatory Watch Console', 'Regulatory-Watch-Desktop-1440', regulatoryWatchScreen()],
  ['Case Queue', 'Cases-Queue-Desktop-1440', casesQueueScreen()],
  ['Case Workspace', 'Cases-Workspace-Desktop-1440', caseWorkspaceScreen()],
  ['Candidate Rule Review', 'Rule-Governance-Review-Desktop-1440', ruleGovernanceScreen()],
  ['Impact & Alerts Dashboard', 'Impact-Alerts-Desktop-1440', impactAlertsScreen()]
];

let svg = `
<svg xmlns="http://www.w3.org/2000/svg" width="${TOTAL_W}" height="${TOTAL_H}" viewBox="0 0 ${TOTAL_W} ${TOTAL_H}">
  <rect width="${TOTAL_W}" height="${TOTAL_H}" fill="${C.canvas}"/>
  <defs>
    <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="${C.shadow}"/>
    </filter>
  </defs>
  ${text(MARGIN_X, 70, 'BankComplianceAgent / Figma MVP Board', 34, C.text, 700)}
  ${text(MARGIN_X, 102, 'Evidence Mission Control theme for a cross-border investment compliance platform', 16, C.muted, 500)}
`;

screens.forEach(([label, slug, content], idx) => {
  const col = idx % COLS;
  const row = Math.floor(idx / COLS);
  const x = MARGIN_X + col * (W + GAP_X);
  const y = MARGIN_Y + row * (H + GAP_Y);
  svg += `
    <g transform="translate(${x}, ${y})" filter="url(#shadow)">
      <rect x="-2" y="-2" width="${W + 4}" height="${H + 4}" rx="28" fill="#D8E1EA" opacity="0.22"/>
      <rect x="0" y="0" width="${W}" height="${H}" rx="28" fill="${C.bg}" stroke="#E1E8EF"/>
      ${content}
    </g>
    ${text(x, y - 24, label, 22, C.text, 700)}
    ${text(x + 340, y - 24, '1440 x 1024', 12, C.muted, 600)}
  `;

  const single = `
<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
  <rect width="${W}" height="${H}" fill="${C.bg}"/>
  ${content}
</svg>`;
  fs.writeFileSync(path.join(outDir, `${slug}.svg`), single, 'utf8');
});

svg += `</svg>`;

const outPath = path.join(outDir, 'BankComplianceAgent-Figma-MVP-Board.svg');
fs.writeFileSync(outPath, svg, 'utf8');
console.log(outPath);
