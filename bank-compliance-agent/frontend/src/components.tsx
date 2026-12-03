import { NavLink, useLocation } from "react-router-dom";
import { useEffect, useMemo, useRef, useState } from "react";
import type { PropsWithChildren, ReactNode } from "react";
import type { AuthSessionResponse, WorkflowGraphEdge, WorkflowGraphNode } from "./types";

const GRAPH_NODE_WIDTH = 248;
const GRAPH_NODE_MIN_HEIGHT = 156;
const GRAPH_COLUMN_GAP = 92;
const GRAPH_ROW_GAP = 104;
const GRAPH_PADDING_X = 40;
const GRAPH_PADDING_Y = 36;

type PositionedWorkflowNode = WorkflowGraphNode & {
  left: number;
  top: number;
  row: number;
};

type PositionedWorkflowEdge = WorkflowGraphEdge & {
  path: string;
  labelX: number;
  labelY: number;
};

function compareGraphNodes(a: WorkflowGraphNode, b: WorkflowGraphNode) {
  if (a.y !== b.y) return a.y - b.y;
  if (a.x !== b.x) return a.x - b.x;
  return a.node_id.localeCompare(b.node_id);
}

function buildWorkflowGraphLayout(nodes: WorkflowGraphNode[], edges: WorkflowGraphEdge[], availableWidth?: number) {
  const sortedNodes = [...nodes].sort(compareGraphNodes);
  const nodeMap = new Map(sortedNodes.map((node) => [node.node_id, node]));
  const incoming = new Map<string, string[]>();
  const outgoing = new Map<string, string[]>();
  const indegree = new Map<string, number>();

  for (const node of sortedNodes) {
    incoming.set(node.node_id, []);
    outgoing.set(node.node_id, []);
    indegree.set(node.node_id, 0);
  }

  for (const edge of edges) {
    if (!nodeMap.has(edge.source) || !nodeMap.has(edge.target)) continue;
    outgoing.get(edge.source)?.push(edge.target);
    incoming.get(edge.target)?.push(edge.source);
    indegree.set(edge.target, (indegree.get(edge.target) ?? 0) + 1);
  }

  const queue = sortedNodes.filter((node) => (indegree.get(node.node_id) ?? 0) === 0);
  const ordered: WorkflowGraphNode[] = [];

  while (queue.length > 0) {
    queue.sort(compareGraphNodes);
    const current = queue.shift();
    if (!current) break;
    ordered.push(current);
    for (const nextId of outgoing.get(current.node_id) ?? []) {
      const nextDegree = (indegree.get(nextId) ?? 1) - 1;
      indegree.set(nextId, nextDegree);
      if (nextDegree === 0) {
        const nextNode = nodeMap.get(nextId);
        if (nextNode) queue.push(nextNode);
      }
    }
  }

  for (const node of sortedNodes) {
    if (!ordered.some((item) => item.node_id === node.node_id)) {
      ordered.push(node);
    }
  }

  const rowByNode = new Map<string, number>();
  for (const node of ordered) {
    const parents = incoming.get(node.node_id) ?? [];
    const row = parents.length
      ? Math.max(...parents.map((parentId) => (rowByNode.get(parentId) ?? 0) + 1))
      : 0;
    rowByNode.set(node.node_id, row);
  }

  const rows = new Map<number, WorkflowGraphNode[]>();
  for (const node of ordered) {
    const row = rowByNode.get(node.node_id) ?? 0;
    const group = rows.get(row) ?? [];
    group.push(node);
    rows.set(row, group);
  }

  const useCompactLayout = typeof availableWidth === "number" && availableWidth < 860;
  const uniqueColumns = [...new Set(sortedNodes.map((node) => node.x))].sort((a, b) => a - b);

  if (useCompactLayout) {
    rows.clear();
    ordered.forEach((node, index) => {
      rows.set(index, [node]);
      rowByNode.set(node.node_id, index);
    });
  }

  const maxRowWidth = useCompactLayout
    ? GRAPH_NODE_WIDTH
    : uniqueColumns.length * GRAPH_NODE_WIDTH + Math.max(uniqueColumns.length - 1, 0) * GRAPH_COLUMN_GAP;

  const compactWidth = typeof availableWidth === "number" ? Math.max(availableWidth - 2, GRAPH_NODE_WIDTH + GRAPH_PADDING_X * 2) : undefined;
  const canvasWidth = useCompactLayout && compactWidth ? compactWidth : maxRowWidth + GRAPH_PADDING_X * 2;
  const positionedNodes = new Map<string, PositionedWorkflowNode>();
  const leftByColumn = new Map(
    uniqueColumns.map((column, index) => [column, GRAPH_PADDING_X + index * (GRAPH_NODE_WIDTH + GRAPH_COLUMN_GAP)]),
  );

  for (const [row, group] of [...rows.entries()].sort((a, b) => a[0] - b[0])) {
    group.sort(compareGraphNodes);
    group.forEach((node, index) => {
      const alignedLeft = leftByColumn.get(node.x);
      positionedNodes.set(node.node_id, {
        ...node,
        left: Math.round(
          useCompactLayout
            ? GRAPH_PADDING_X + index * (GRAPH_NODE_WIDTH + GRAPH_COLUMN_GAP)
            : alignedLeft ?? GRAPH_PADDING_X,
        ),
        top: GRAPH_PADDING_Y + row * (GRAPH_NODE_MIN_HEIGHT + GRAPH_ROW_GAP),
        row,
      });
    });
  }

  const canvasHeight =
    Math.max(...[...positionedNodes.values()].map((node) => node.top + GRAPH_NODE_MIN_HEIGHT), GRAPH_NODE_MIN_HEIGHT) +
    GRAPH_PADDING_Y;

  const incomingEdgesByTarget = new Map<string, WorkflowGraphEdge[]>();
  for (const edge of edges) {
    const group = incomingEdgesByTarget.get(edge.target) ?? [];
    group.push(edge);
    incomingEdgesByTarget.set(edge.target, group);
  }

  const positionedEdges: PositionedWorkflowEdge[] = edges.flatMap((edge) => {
    const source = positionedNodes.get(edge.source);
    const target = positionedNodes.get(edge.target);
    if (!source || !target) return [];

    const sourceX = source.left + GRAPH_NODE_WIDTH / 2;
    const sourceY = source.top + GRAPH_NODE_MIN_HEIGHT;
    const targetX = target.left + GRAPH_NODE_WIDTH / 2;
    const targetY = target.top;
    const incomingEdges = incomingEdgesByTarget.get(edge.target) ?? [];
    const midY = incomingEdges.length > 1 ? targetY - GRAPH_ROW_GAP / 2 : sourceY + (targetY - sourceY) / 2;
    const path = `M ${sourceX} ${sourceY} L ${sourceX} ${midY} L ${targetX} ${midY} L ${targetX} ${targetY}`;
    const labelX = sourceX === targetX ? sourceX + 12 : Math.min(sourceX, targetX) + Math.abs(targetX - sourceX) / 2;

    return [
      {
        ...edge,
        path,
        labelX,
        labelY: midY - 10,
      },
    ];
  });

  return {
    nodes: [...positionedNodes.values()],
    edges: positionedEdges,
    width: canvasWidth,
    height: canvasHeight,
  };
}

type NavModuleKey = "overview" | "regulatory" | "cases" | "impact" | "admin" | "audit";

function OverviewIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4.5 5.5H10.5V10.5H4.5V5.5Z" />
      <path d="M13.5 5.5H19.5V8.5H13.5V5.5Z" />
      <path d="M13.5 11.5H19.5V18.5H13.5V11.5Z" />
      <path d="M4.5 13.5H10.5V18.5H4.5V13.5Z" />
    </svg>
  );
}

function RegulatoryIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3.5L18.5 6V10.5C18.5 14.4 15.9 17.9 12 19.5C8.1 17.9 5.5 14.4 5.5 10.5V6L12 3.5Z" />
      <path d="M9 10.5L11.2 12.7L15 8.9" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function CasesIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 6.5C5 5.4 5.9 4.5 7 4.5H17C18.1 4.5 19 5.4 19 6.5V17.5C19 18.6 18.1 19.5 17 19.5H7C5.9 19.5 5 18.6 5 17.5V6.5Z" />
      <path d="M8 8.5H16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M8 12H16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M8 15.5H13" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function ImpactIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M6 16.5L10 12.5L13 14.8L18 8.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M15 8.5H18V11.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M5 19.5H19" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function AdminIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 5.5L18 8.8V15.2L12 18.5L6 15.2V8.8L12 5.5Z" />
      <path d="M12 9V15" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M9.5 11.2H14.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function RuleReviewIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M7 5.5H14.5L18 9V18C18 19.1 17.1 20 16 20H7C5.9 20 5 19.1 5 18V7.5C5 6.4 5.9 5.5 7 5.5Z" />
      <path d="M14 5.5V9.5H18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M8.5 13H14.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M8.5 16H12.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function AuditIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 5.5C8.4 5.5 5.4 8.1 4.8 11.5C5.4 14.9 8.4 17.5 12 17.5C15.6 17.5 18.6 14.9 19.2 11.5C18.6 8.1 15.6 5.5 12 5.5Z" />
      <path d="M12 9.5C13.1 9.5 14 10.4 14 11.5C14 12.6 13.1 13.5 12 13.5C10.9 13.5 10 12.6 10 11.5C10 10.4 10.9 9.5 12 9.5Z" fill="currentColor" />
      <path d="M7 19.5H17" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function getAuditParent(pathname: string): NavModuleKey {
  const entityType = pathname.split("/")[2] ?? "";
  if (["candidate-rule", "regulatory-update", "source"].includes(entityType)) {
    return "regulatory";
  }
  if (["case", "proposal", "proposal-assessment"].includes(entityType)) {
    return "cases";
  }
  if (["alert", "impact-alert", "portfolio", "portfolio-impact"].includes(entityType)) {
    return "impact";
  }
  if (["feature-flag", "workflow", "boundary", "pilot-readiness"].includes(entityType)) {
    return "admin";
  }
  return "overview";
}

function getActiveModule(pathname: string): NavModuleKey {
  if (pathname === "/") {
    return "overview";
  }
  if (pathname.startsWith("/regulatory") || pathname.startsWith("/rules/")) {
    return "regulatory";
  }
  if (pathname.startsWith("/cases")) {
    return "cases";
  }
  if (pathname.startsWith("/impact")) {
    return "impact";
  }
  if (pathname.startsWith("/admin")) {
    return "admin";
  }
  if (pathname.startsWith("/audit")) {
    return "audit";
  }
  return "overview";
}

function getContextWorkspace(pathname: string): { label: string; detail: string; icon: ReactNode } | null {
  if (pathname.startsWith("/rules/")) {
    return {
      label: "Rule Review",
      detail: "Secondary workspace under Regulatory",
      icon: <RuleReviewIcon />,
    };
  }

  if (pathname.startsWith("/audit/")) {
    return {
      label: "Audit Result",
      detail: `Entity trace linked from ${getAuditParent(pathname)}`,
      icon: <AuditIcon />,
    };
  }

  return null;
}

export function AppShell({
  children,
  session,
  onLogout,
}: PropsWithChildren<{ session: AuthSessionResponse; onLogout: () => void }>) {
  const location = useLocation();
  const activeModule = getActiveModule(location.pathname);
  const isRuleReview = location.pathname.startsWith("/rules/");
  const isCaseWorkspace = /^\/cases\/[^/]+/.test(location.pathname);
  const isAuditWorkspace = location.pathname.startsWith("/audit/");
  const isLiveSession = isRuleReview || isCaseWorkspace;
  const contextWorkspace = getContextWorkspace(location.pathname);
  const modeLabel = isLiveSession ? "AG-UI Live Session" : "REST Snapshot";
  const modeTone = isLiveSession ? "info" : "neutral";
  const fallbackLabel = isLiveSession ? "Fallback Ready" : "Polling View";
  const contextLabel = isRuleReview ? "Rule Review Workspace" : isAuditWorkspace ? "Audit Result View" : null;
  const operations = [
    { key: "overview", label: "Overview", to: "/", icon: <OverviewIcon />, hint: "Global posture", tone: "neutral" },
    { key: "regulatory", label: "Regulatory Intelligence", to: "/regulatory", icon: <RegulatoryIcon />, hint: "Rule intake", tone: "warning" },
    { key: "cases", label: "Case Operations", to: "/cases", icon: <CasesIcon />, hint: "Live queue", tone: "info" },
    { key: "impact", label: "Impact Management", to: "/impact", icon: <ImpactIcon />, hint: "Operational impact", tone: "danger" },
  ] as const;
  const governance = [
    { key: "admin", label: "Governance", to: "/admin", icon: <AdminIcon />, hint: "Controls", tone: "success" },
    { key: "audit", label: "Audit / Trace", to: "/audit", icon: <AuditIcon />, hint: "Evidence center", tone: "primary" },
  ] as const;
  const avatarLabel = session.user.display_name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((item) => item[0]?.toUpperCase() ?? "")
    .join("");

  return (
    <div className="app-shell">
      <aside className="rail">
        <div className="brand">BC</div>
        <nav className="rail-nav">
          <div className="rail-section">
            <div className="rail-section__title">Operations</div>
            {operations.map((item) => (
              <NavLink key={item.to} to={item.to} className={`rail-item ${activeModule === item.key ? "active" : ""}`}>
                <span className="rail-item__icon" aria-hidden="true">{item.icon}</span>
                <span className="rail-item__content">
                  <span className="rail-item__title-row">
                    <span className="rail-item__label">{item.label}</span>
                    <span className={`rail-item__status rail-item__status--${item.tone}`} />
                  </span>
                  <span className="rail-item__meta">{item.hint}</span>
                </span>
              </NavLink>
            ))}
          </div>
          <div className="rail-divider" />
          <div className="rail-section rail-section--governance">
            <div className="rail-section__title">Governance</div>
            {governance.map((item) => (
              <NavLink key={item.to} to={item.to} className={`rail-item ${activeModule === item.key ? "active" : ""}`}>
                <span className="rail-item__icon" aria-hidden="true">{item.icon}</span>
                <span className="rail-item__content">
                  <span className="rail-item__title-row">
                    <span className="rail-item__label">{item.label}</span>
                    <span className={`rail-item__status rail-item__status--${item.tone}`} />
                  </span>
                  <span className="rail-item__meta">{item.hint}</span>
                </span>
              </NavLink>
            ))}
          </div>
          {contextWorkspace ? (
            <div className="rail-context-card">
              <span className="rail-context-card__icon" aria-hidden="true">{contextWorkspace.icon}</span>
              <div>
                <strong>{contextWorkspace.label}</strong>
                <p>{contextWorkspace.detail}</p>
              </div>
            </div>
          ) : null}
        </nav>
      </aside>
      <main className="workspace">
        <header className="topbar">
          <div className="search-box">Search across cases, rules, alerts, evidence, control events, or threads</div>
          <div className="topbar-actions">
            {contextLabel ? <span className="chip tone-primary">{contextLabel}</span> : null}
            <span className={`chip tone-${modeTone}`}>{modeLabel}</span>
            <span className="chip tone-success">{fallbackLabel}</span>
            <span className="chip tone-neutral">{session.user.auth_mode}</span>
            <div className="topbar-user">
              <strong>{session.user.display_name}</strong>
              <span>{session.user.roles.join(" / ")}</span>
            </div>
            <button className="ghost-button ghost-button--compact" onClick={onLogout} type="button">Sign Out</button>
            <span className="notification-badge">12</span>
            <span className="avatar">{avatarLabel || "BC"}</span>
          </div>
        </header>
        <div className="workspace-body">{children}</div>
      </main>
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  actions,
  eyebrow,
  className = "",
}: {
  title: string;
  subtitle: string;
  actions?: ReactNode;
  eyebrow?: string;
  className?: string;
}) {
  return (
    <section className={`page-header ${className}`.trim()}>
      <div>
        {eyebrow ? <div className="eyebrow">{eyebrow}</div> : null}
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
      {actions ? <div className="page-header__actions">{actions}</div> : null}
    </section>
  );
}

export function Panel({
  title,
  action,
  children,
  className = "",
}: PropsWithChildren<{ title: string; action?: ReactNode; className?: string }>) {
  return (
    <section className={`panel ${className}`.trim()}>
      <div className="panel-header">
        <h2>{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

export function MetricTile({
  title,
  value,
  delta,
  tone,
  onClick,
}: {
  title: string;
  value: number;
  delta: string;
  tone: string;
  onClick?: () => void;
}) {
  const className = `metric-tile tone-${tone} ${onClick ? "metric-tile--interactive" : ""}`.trim();

  if (onClick) {
    return (
      <button className={className} onClick={onClick} type="button">
        <div className="metric-tile__accent" />
        <div className="metric-tile__label">{title}</div>
        <div className="metric-tile__value">{value}</div>
        <div className="metric-tile__delta">{delta}</div>
      </button>
    );
  }

  return (
    <article className={className}>
      <div className="metric-tile__accent" />
      <div className="metric-tile__label">{title}</div>
      <div className="metric-tile__value">{value}</div>
      <div className="metric-tile__delta">{delta}</div>
    </article>
  );
}

export function StatusChip({ tone, children }: PropsWithChildren<{ tone: string }>) {
  return <span className={`chip tone-${tone}`}>{children}</span>;
}

export function LiveEventList({
  items,
  compact = false,
}: {
  items: Array<{
    id: string;
    title: string;
    meta: string;
    detail: string;
    tone: string;
  }>;
  compact?: boolean;
}) {
  return (
    <div className={`event-list ${compact ? "event-list--compact" : ""}`.trim()}>
      {items.map((item) => (
        <article key={item.id} className="event-card">
          <div className="event-card__header">
            <StatusChip tone={item.tone}>{item.meta}</StatusChip>
          </div>
          <strong>{item.title}</strong>
          <p>{item.detail}</p>
        </article>
      ))}
    </div>
  );
}

export function LoadingState() {
  return <div className="empty-state">Loading workspace...</div>;
}

export function ErrorState({ message }: { message: string }) {
  return <div className="empty-state empty-state--error">{message}</div>;
}

export function EmptyPage({ title, body }: { title: string; body: string }) {
  return (
    <section className="placeholder-page">
      <h1>{title}</h1>
      <p>{body}</p>
    </section>
  );
}

export function WorkflowGraph({
  nodes,
  edges,
}: {
  nodes: WorkflowGraphNode[];
  edges: WorkflowGraphEdge[];
}) {
  const statusTone = (status: string) => {
    switch (status) {
      case "completed":
        return "success";
      case "completed_with_gap":
      case "paused":
      case "pending":
        return "warning";
      case "running":
        return "info";
      case "failed":
        return "danger";
      default:
        return "neutral";
    }
  };

  const statusLabel = (status: string) => status.replaceAll("_", " ");

  const graphRef = useRef<HTMLDivElement | null>(null);
  const [availableWidth, setAvailableWidth] = useState<number | undefined>(undefined);

  useEffect(() => {
    const element = graphRef.current;
    if (!element) return;

    const updateWidth = () => {
      const parentWidth = element.parentElement?.clientWidth ?? element.clientWidth;
      setAvailableWidth(Math.min(parentWidth, window.innerWidth));
    };
    updateWidth();

    const observer = new ResizeObserver(() => updateWidth());
    observer.observe(element);

    return () => observer.disconnect();
  }, []);

  const layout = useMemo(
    () => buildWorkflowGraphLayout(nodes, edges, availableWidth),
    [availableWidth, edges, nodes],
  );

  return (
    <div className="workflow-graph" ref={graphRef}>
      <div className="workflow-graph__canvas" style={{ width: layout.width, height: layout.height }}>
        <svg className="workflow-graph__edges" width={layout.width} height={layout.height} viewBox={`0 0 ${layout.width} ${layout.height}`} aria-hidden="true">
          {layout.edges.map((edge) => (
            <g key={edge.edge_id} className={`workflow-graph__edge tone-${edge.status}`.trim()}>
              <path className="workflow-graph__edge-path" d={edge.path} />
            </g>
          ))}
        </svg>
        {layout.edges.map((edge) =>
          edge.label ? (
            <span
              key={`${edge.edge_id}-label`}
              className="workflow-graph__edge-label"
              style={{ left: edge.labelX, top: edge.labelY }}
            >
              {edge.label}
            </span>
          ) : null,
        )}
        {layout.nodes.map((node) => (
          <article
            key={node.node_id}
            className={`workflow-node workflow-node--${node.node_type} workflow-node--${node.status}`.trim()}
            style={{ left: node.left, top: node.top }}
          >
            <div className="workflow-node__header">
              <strong>{node.label}</strong>
              <span className={`chip tone-${statusTone(node.status)}`}>
                {statusLabel(node.status)}
              </span>
            </div>
            <div className="workflow-node__meta">{node.executor_name}</div>
            <p>{node.detail}</p>
          </article>
        ))}
      </div>
    </div>
  );
}
