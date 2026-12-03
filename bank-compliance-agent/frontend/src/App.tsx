import { useEffect, useRef, useState, useTransition, type FormEvent } from "react";
import { Navigate, Route, Routes, useNavigate, useParams } from "react-router-dom";

import { ApiRequestError, ApiTimeoutError, ApiUnauthorizedError, apiGet, apiGetWithRetry, apiPost } from "./api";
import { AppShell, ErrorState, LiveEventList, LoadingState, MetricTile, PageHeader, Panel, StatusChip, WorkflowGraph } from "./components";
import type {
  AgUiRollbackResponse,
  AssessmentInterruptSummary,
  AgUiSession,
  AuthSessionResponse,
  AuditPayload,
  CandidateRuleListItem,
  CandidateRuleReviewPayload,
  CaseQueueItem,
  CaseWorkspacePayload,
  ExposureBar,
  FallbackDrillResponse,
  FeatureFlagSummary,
  FeatureFlagUpdateResponse,
  ImpactPayload,
  OverviewPayload,
  PilotReadinessPayload,
  ProposalSubmissionRequest,
  ProposalSubmissionResponse,
  RegulatoryUpdateDetail,
  RegulatoryUpdateListItem,
  SlaAlarmSummary,
  WorkflowSummary,
} from "./types";

type LiveEventTone = "danger" | "warning" | "info" | "primary" | "success" | "neutral";
type CaseDecisionAction = "provide_information" | "approve_with_conditions" | "escalate_to_legal" | "reject_case";

const CASE_GRAPH_PLAYBACK_STAGES = [
  {
    nodes: ["load_case_facts"],
    edges: [],
  },
  {
    nodes: ["resolve_jurisdictions"],
    edges: ["facts_to_jurisdictions"],
  },
  {
    nodes: ["assessment_router"],
    edges: ["jurisdictions_to_router"],
  },
  {
    nodes: ["policy_conflict_agent", "evidence_sufficiency_agent", "risk_assessment_agent"],
    edges: ["router_to_policy_conflict", "router_to_evidence", "router_to_risk"],
  },
  {
    nodes: ["recommendation_aggregator"],
    edges: ["policy_to_aggregator", "evidence_to_aggregator", "risk_to_aggregator"],
  },
  {
    nodes: ["generate_draft_memo"],
    edges: ["aggregator_to_memo"],
  },
  {
    nodes: ["approval_policy_gate"],
    edges: ["memo_to_gate"],
  },
  {
    nodes: ["review_gateway"],
    edges: ["gate_to_review"],
  },
  {
    nodes: ["analyst_review"],
    edges: ["review_to_analyst", "analyst_to_persist"],
  },
] as const;

const CASE_GRAPH_PLAYBACK_INTERVAL_MS = 1800;

type RegionalExposureMapEntry = {
  displayLabel: string;
  shortLabel: string;
  latitude?: number;
  longitude?: number;
};

const REGIONAL_EXPOSURE_MAP_CONFIG: Record<string, RegionalExposureMapEntry> = {
  "HONG KONG": { displayLabel: "Hong Kong", shortLabel: "HK", latitude: 22.3193, longitude: 114.1694 },
  "SINGAPORE": { displayLabel: "Singapore", shortLabel: "SG", latitude: 1.3521, longitude: 103.8198 },
  "MAINLAND CHINA": { displayLabel: "Mainland China", shortLabel: "CN", latitude: 35.8617, longitude: 104.1954 },
  "JAPAN": { displayLabel: "Japan", shortLabel: "JP", latitude: 36.2048, longitude: 138.2529 },
  "AUSTRALIA": { displayLabel: "Australia", shortLabel: "AU", latitude: -25.2744, longitude: 133.7751 },
  "INDIA": { displayLabel: "India", shortLabel: "IN", latitude: 20.5937, longitude: 78.9629 },
  "UNITED KINGDOM": { displayLabel: "United Kingdom", shortLabel: "UK", latitude: 55.3781, longitude: -3.4360 },
  "LUXEMBOURG": { displayLabel: "Luxembourg", shortLabel: "LU", latitude: 49.8153, longitude: 6.1296 },
  "UAE DIFC": { displayLabel: "UAE DIFC", shortLabel: "DIFC", latitude: 25.2136, longitude: 55.2797 },
  "UAE ADGM": { displayLabel: "UAE ADGM", shortLabel: "ADGM", latitude: 24.4539, longitude: 54.3773 },
  "GLOBAL": { displayLabel: "Global", shortLabel: "GLB" },
  "HK": { displayLabel: "Hong Kong", shortLabel: "HK", latitude: 22.3193, longitude: 114.1694 },
  "SG": { displayLabel: "Singapore", shortLabel: "SG", latitude: 1.3521, longitude: 103.8198 },
  "CN": { displayLabel: "Mainland China", shortLabel: "CN", latitude: 35.8617, longitude: 104.1954 },
  "JP": { displayLabel: "Japan", shortLabel: "JP", latitude: 36.2048, longitude: 138.2529 },
  "AU": { displayLabel: "Australia", shortLabel: "AU", latitude: -25.2744, longitude: 133.7751 },
  "IN": { displayLabel: "India", shortLabel: "IN", latitude: 20.5937, longitude: 78.9629 },
  "UK": { displayLabel: "United Kingdom", shortLabel: "UK", latitude: 55.3781, longitude: -3.4360 },
  "LU": { displayLabel: "Luxembourg", shortLabel: "LU", latitude: 49.8153, longitude: 6.1296 },
  "DIFC": { displayLabel: "UAE DIFC", shortLabel: "DIFC", latitude: 25.2136, longitude: 55.2797 },
  "ADGM": { displayLabel: "UAE ADGM", shortLabel: "ADGM", latitude: 24.4539, longitude: 54.3773 },
};

const REGIONAL_EXPOSURE_MAP_ZOOM_LEVEL = 3;

function statusTone(status: string): LiveEventTone {
  switch (status) {
    case "failed":
      return "danger";
    case "paused":
      return "warning";
    case "completed":
      return "success";
    case "running":
      return "info";
    default:
      return "neutral";
  }
}

function riskTone(score: number): LiveEventTone {
  if (score >= 75) {
    return "danger";
  }
  if (score >= 50) {
    return "warning";
  }
  return "success";
}

function formatStageLabel(value: string): string {
  return value
    .replaceAll("_", " ")
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .replace(/\s+/g, " ")
    .trim();
}

function formatApprovalModeLabel(value: string): string {
  if (value === "evidence_hold") {
    return "Pause Until Evidence Package Is Complete";
  }
  return formatStageLabel(value);
}

function resolveRegionalExposureMeta(label: string): RegionalExposureMapEntry {
  const normalized = label.trim().toUpperCase();
  return REGIONAL_EXPOSURE_MAP_CONFIG[normalized] ?? {
    displayLabel: label,
    shortLabel: label.length <= 10 ? label : `${label.slice(0, 9)}…`,
  };
}

function buildRegionalExposureMapUrl(exposures: ExposureBar[], width: number, height: number): string {
  const mappedExposures = exposures
    .map((item) => {
      const region = resolveRegionalExposureMeta(item.label);
      return typeof region.latitude === "number" && typeof region.longitude === "number" ? { exposure: item, region } : null;
    })
    .filter((item): item is { exposure: ExposureBar; region: Required<Pick<RegionalExposureMapEntry, "latitude" | "longitude">> & RegionalExposureMapEntry } => item !== null);

  const resolvedWidth = Math.max(Math.round(width) || 0, 420);
  const resolvedHeight = Math.max(Math.round(height) || 0, 220);

  if (!mappedExposures.length) {
    return `https://www.bing.com/maps/embed?h=${resolvedHeight}&w=${resolvedWidth}&cp=20~120&lvl=${REGIONAL_EXPOSURE_MAP_ZOOM_LEVEL}&typ=d&sty=r&src=SHELL&FORM=MBEDV8`;
  }

  const totalWeight = mappedExposures.reduce((sum, item) => sum + Math.max(item.exposure.value, 1), 0);
  const latitude = mappedExposures.reduce((sum, item) => sum + item.region.latitude * Math.max(item.exposure.value, 1), 0) / totalWeight;
  const longitude = mappedExposures.reduce((sum, item) => sum + item.region.longitude * Math.max(item.exposure.value, 1), 0) / totalWeight;

  return `https://www.bing.com/maps/embed?h=${resolvedHeight}&w=${resolvedWidth}&cp=${latitude.toFixed(4)}~${longitude.toFixed(4)}&lvl=${REGIONAL_EXPOSURE_MAP_ZOOM_LEVEL}&typ=d&sty=r&src=SHELL&FORM=MBEDV8`;
}

function resolveRegionalExposureMapCenter(exposures: ExposureBar[]): { latitude: number; longitude: number } {
  const mappedExposures = exposures
    .map((item) => {
      const region = resolveRegionalExposureMeta(item.label);
      return typeof region.latitude === "number" && typeof region.longitude === "number" ? { exposure: item, region } : null;
    })
    .filter((item): item is { exposure: ExposureBar; region: Required<Pick<RegionalExposureMapEntry, "latitude" | "longitude">> & RegionalExposureMapEntry } => item !== null);

  if (!mappedExposures.length) {
    return { latitude: 20, longitude: 120 };
  }

  const totalWeight = mappedExposures.reduce((sum, item) => sum + Math.max(item.exposure.value, 1), 0);

  return {
    latitude: mappedExposures.reduce((sum, item) => sum + item.region.latitude * Math.max(item.exposure.value, 1), 0) / totalWeight,
    longitude: mappedExposures.reduce((sum, item) => sum + item.region.longitude * Math.max(item.exposure.value, 1), 0) / totalWeight,
  };
}

function latitudeToMercatorY(latitude: number): number {
  const clampedLatitude = Math.min(Math.max(latitude, -85.05112878), 85.05112878);
  const latitudeRadians = (clampedLatitude * Math.PI) / 180;
  return 0.5 - Math.log((1 + Math.sin(latitudeRadians)) / (1 - Math.sin(latitudeRadians))) / (4 * Math.PI);
}

function longitudeToMercatorX(longitude: number): number {
  return (longitude + 180) / 360;
}

function projectRegionalExposureMarker(
  latitude: number,
  longitude: number,
  centerLatitude: number,
  centerLongitude: number,
  zoomLevel: number,
  width: number,
  height: number,
): { left: string; top: string } {
  const scale = 256 * Math.pow(2, zoomLevel);
  const centerX = longitudeToMercatorX(centerLongitude) * scale;
  const centerY = latitudeToMercatorY(centerLatitude) * scale;
  const pointX = longitudeToMercatorX(longitude) * scale;
  const pointY = latitudeToMercatorY(latitude) * scale;

  const pixelLeft = width / 2 + (pointX - centerX);
  const pixelTop = height / 2 + (pointY - centerY);

  const clampedLeft = Math.min(Math.max(pixelLeft, 32), Math.max(width - 32, 32));
  const clampedTop = Math.min(Math.max(pixelTop, 32), Math.max(height - 32, 32));

  return {
    left: `${(clampedLeft / Math.max(width, 1)) * 100}%`,
    top: `${(clampedTop / Math.max(height, 1)) * 100}%`,
  };
}

function buildRegionalExposureDeepLink(latitude: number, longitude: number, label: string): string {
  return `https://www.bing.com/maps?cp=${latitude.toFixed(4)}~${longitude.toFixed(4)}&lvl=5&style=r&q=${encodeURIComponent(label)}`;
}

function RegionalExposureMap({ exposures }: { exposures: ExposureBar[] }) {
  const mapRef = useRef<HTMLDivElement | null>(null);
  const [mapSize, setMapSize] = useState({ width: 1200, height: 380 });

  useEffect(() => {
    const element = mapRef.current;
    if (!element) {
      return undefined;
    }

    const syncSize = () => {
      const nextWidth = Math.round(element.clientWidth);
      const nextHeight = Math.round(element.clientHeight);

      setMapSize((current) => {
        if (current.width === nextWidth && current.height === nextHeight) {
          return current;
        }

        return {
          width: nextWidth,
          height: nextHeight,
        };
      });
    };

    syncSize();

    const observer = new ResizeObserver(() => {
      syncSize();
    });

    observer.observe(element);

    return () => {
      observer.disconnect();
    };
  }, []);

  const mappedExposures = exposures
    .map((item) => {
      const region = resolveRegionalExposureMeta(item.label);
      return { exposure: item, region };
    })
    .sort((left, right) => right.exposure.value - left.exposure.value);

  const markerExposures = mappedExposures.filter((item): item is { exposure: ExposureBar; region: Required<Pick<RegionalExposureMapEntry, "latitude" | "longitude">> & RegionalExposureMapEntry } => (
    typeof item.region.latitude === "number" && typeof item.region.longitude === "number"
  ));

  const peakExposure = mappedExposures[0];
  const mapCenter = resolveRegionalExposureMapCenter(exposures);

  return (
    <div ref={mapRef} className="impact-summary__map impact-summary__map--live">
      <iframe
        className="impact-summary__iframe"
        loading="lazy"
        referrerPolicy="no-referrer-when-downgrade"
        src={buildRegionalExposureMapUrl(exposures, mapSize.width, mapSize.height)}
        title="Regional exposure map powered by Bing Maps"
      />
      <div className="impact-summary__map-veil" />
      <div className="impact-summary__markers" aria-hidden="true">
        {markerExposures.map(({ exposure, region }) => (
          <a
            key={exposure.label}
            className={`impact-marker tone-${exposure.tone}`}
            href={buildRegionalExposureDeepLink(region.latitude, region.longitude, region.displayLabel)}
            rel="noreferrer"
            style={projectRegionalExposureMarker(
              region.latitude,
              region.longitude,
              mapCenter.latitude,
              mapCenter.longitude,
              REGIONAL_EXPOSURE_MAP_ZOOM_LEVEL,
              mapSize.width,
              mapSize.height,
            )}
            target="_blank"
          >
            <span className="impact-marker__pulse" />
            <span className="impact-marker__dot" />
            <span className="impact-marker__label">
              <strong>{region.shortLabel}</strong>
              <span>{exposure.value}</span>
            </span>
          </a>
        ))}
      </div>
      {peakExposure ? (
        <div className="impact-summary__caption">
          <span className="impact-summary__caption-label">Peak concentration</span>
          <strong>{peakExposure.region.displayLabel}</strong>
          <span>{peakExposure.exposure.value} monitored items</span>
        </div>
      ) : null}
    </div>
  );
}

const EVIDENCE_HOLD_COPY = {
  bannerTitle: "Pause Until Evidence Package Is Complete",
  bannerBody:
    "Evidence Sufficiency Agent remains pending until the evidence package is complete, and all downstream workflow steps stay blocked until the missing evidence is attached.",
  approvalRouteReason:
    "Approval routing is blocked until the evidence package is complete: Evidence Sufficiency Agent remains pending, and downstream workflow steps cannot continue until the missing evidence is attached.",
  evidenceDetail:
    "Pending: mandatory evidence is missing. Attach the evidence package before the workflow can continue.",
  downstreamDetail:
    "Blocked until the evidence package is complete because Evidence Sufficiency Agent has not finished yet.",
  reviewGatewayDetail:
    "Blocked until the evidence package is complete, so no reviewer interrupt is created yet.",
  analystReviewDetail:
    "Blocked until the evidence package is complete, so reviewer resume is not available yet.",
  persistRecommendationDetail:
    "Blocked until the evidence package is complete.",
  blockedEdgeLabel: "blocked by incomplete evidence package",
} as const;

function normalizeCommaSeparatedList(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim().toUpperCase())
    .filter(Boolean);
}

function formatCaseActionLabel(action: string): string {
  switch (action) {
    case "provide_information":
    case "Provide Information":
      return "Request Documents";
    case "approve_with_conditions":
    case "Approve with Conditions":
      return "Approve with Conditions";
    case "escalate_to_legal":
    case "Escalate to Legal":
      return "Escalate to Legal";
    case "reject_case":
    case "Reject Case":
      return "Reject Case";
    default:
      return formatStageLabel(action);
  }
}

function toCaseAction(value: string): CaseDecisionAction {
  switch (value) {
    case "provide_information":
    case "Provide Information":
    case "Request Documents":
      return "provide_information";
    case "approve_with_conditions":
    case "Approve with Conditions":
      return "approve_with_conditions";
    case "escalate_to_legal":
    case "Escalate to Legal":
      return "escalate_to_legal";
    default:
      return "reject_case";
  }
}

function buildWorkflowEvents(workflow: WorkflowSummary) {
  return workflow.steps.slice(-5).reverse().map((step) => ({
    id: `${workflow.workflow_run_id}-${step.name}`,
    title: formatStageLabel(step.name),
    meta: `${step.status} · ${formatStageLabel(step.executor_type)}`,
    detail: `${formatStageLabel(step.executor_name)}${step.error_message ? ` · ${step.error_message}` : ""}`,
    tone: statusTone(step.status),
  }));
}

function buildAgUiEvents(session: AgUiSession) {
  return session.events.map((event) => ({
    id: event.event_id,
    title: event.title,
    meta: `${event.kind} · ${event.status} · ${event.timestamp}`,
    detail: `${event.detail} · ${session.transport} with ${session.fallback_mode}`,
    tone:
      event.kind === "approval"
        ? event.status === "completed"
          ? "success"
          : "warning"
        : event.kind === "agent"
          ? "info"
          : "success",
  }));
}

function formatCheckpointLabel(checkpointId?: string | null) {
  if (!checkpointId) {
    return "No checkpoint";
  }
  return `Checkpoint ${checkpointId.slice(0, 8)}`;
}

function buildRealtimeCaseGraph(
  workflow: WorkflowSummary,
  workspace: CaseWorkspacePayload,
  session: AgUiSession,
  playbackStage = Number.POSITIVE_INFINITY,
): Pick<WorkflowSummary, "graph_nodes" | "graph_edges"> {
  const graphNodes = workflow.graph_nodes.map((node) => ({ ...node }));
  const graphEdges = workflow.graph_edges.map((edge) => ({ ...edge }));
  const nodeById = new Map(graphNodes.map((node) => [node.node_id, node]));
  const edgeById = new Map(graphEdges.map((edge) => [edge.edge_id, edge]));
  const interrupt =
    workspace.review_interrupt ??
    (session.interrupts.find((item) => "case_id" in item) as AssessmentInterruptSummary | undefined);
  const checkpointLabel = formatCheckpointLabel(workflow.pending_checkpoint_id ?? interrupt?.checkpoint_id);
  const requestLabel = workflow.latest_request_id ?? interrupt?.request_id ?? "awaiting external input";

  if (interrupt?.status === "pending") {
    const analystReview = nodeById.get("analyst_review");
    if (analystReview) {
      analystReview.status = "paused";
      analystReview.detail = `${interrupt.queue} paused on ${checkpointLabel} with request ${requestLabel}.`;
    }

    const persistRecommendation = nodeById.get("persist_recommendation");
    if (persistRecommendation) {
      persistRecommendation.status = "pending";
      persistRecommendation.detail = "Resume will continue from the stored checkpoint after reviewer input arrives.";
    }

    const analystToPersist = edgeById.get("analyst_to_persist");
    if (analystToPersist) {
      analystToPersist.status = "paused";
      analystToPersist.label = "resume from checkpoint";
    }
  }

  if (workspace.approval_summary?.approval_mode === "evidence_hold") {
    const evidenceSufficiency = nodeById.get("evidence_sufficiency_agent");
    if (evidenceSufficiency) {
      evidenceSufficiency.status = "pending";
      evidenceSufficiency.detail = EVIDENCE_HOLD_COPY.evidenceDetail;
    }

    const recommendationAggregator = nodeById.get("recommendation_aggregator");
    if (recommendationAggregator) {
      recommendationAggregator.status = "blocked";
      recommendationAggregator.detail = EVIDENCE_HOLD_COPY.downstreamDetail;
    }

    const generateDraftMemo = nodeById.get("generate_draft_memo");
    if (generateDraftMemo) {
      generateDraftMemo.status = "blocked";
      generateDraftMemo.detail = EVIDENCE_HOLD_COPY.downstreamDetail;
    }

    const approvalPolicyGate = nodeById.get("approval_policy_gate");
    if (approvalPolicyGate) {
      approvalPolicyGate.status = "blocked";
      approvalPolicyGate.detail = EVIDENCE_HOLD_COPY.downstreamDetail;
    }

    const autoFinalize = nodeById.get("auto_finalize");
    if (autoFinalize) {
      autoFinalize.status = "blocked";
      autoFinalize.detail = EVIDENCE_HOLD_COPY.downstreamDetail;
    }

    const reviewGateway = nodeById.get("review_gateway");
    if (reviewGateway) {
      reviewGateway.status = "blocked";
      reviewGateway.detail = EVIDENCE_HOLD_COPY.reviewGatewayDetail;
    }

    const analystReview = nodeById.get("analyst_review");
    if (analystReview) {
      analystReview.status = "blocked";
      analystReview.detail = EVIDENCE_HOLD_COPY.analystReviewDetail;
    }

    const persistRecommendation = nodeById.get("persist_recommendation");
    if (persistRecommendation) {
      persistRecommendation.status = "blocked";
      persistRecommendation.detail = EVIDENCE_HOLD_COPY.persistRecommendationDetail;
    }

    const evidenceToAggregator = edgeById.get("evidence_to_aggregator");
    if (evidenceToAggregator) {
      evidenceToAggregator.status = "blocked";
      evidenceToAggregator.label = EVIDENCE_HOLD_COPY.blockedEdgeLabel;
    }

    const aggregatorToMemo = edgeById.get("aggregator_to_memo");
    if (aggregatorToMemo) {
      aggregatorToMemo.status = "blocked";
      aggregatorToMemo.label = EVIDENCE_HOLD_COPY.blockedEdgeLabel;
    }

    const memoToGate = edgeById.get("memo_to_gate");
    if (memoToGate) {
      memoToGate.status = "blocked";
      memoToGate.label = EVIDENCE_HOLD_COPY.blockedEdgeLabel;
    }

    const gateToAuto = edgeById.get("gate_to_auto");
    if (gateToAuto) {
      gateToAuto.status = "blocked";
      gateToAuto.label = EVIDENCE_HOLD_COPY.blockedEdgeLabel;
    }

    const gateToReview = edgeById.get("gate_to_review");
    if (gateToReview) {
      gateToReview.status = "blocked";
      gateToReview.label = EVIDENCE_HOLD_COPY.blockedEdgeLabel;
    }

    const reviewToAnalyst = edgeById.get("review_to_analyst");
    if (reviewToAnalyst) {
      reviewToAnalyst.status = "blocked";
      reviewToAnalyst.label = EVIDENCE_HOLD_COPY.blockedEdgeLabel;
    }

    const autoToPersist = edgeById.get("auto_to_persist");
    if (autoToPersist) {
      autoToPersist.status = "blocked";
      autoToPersist.label = EVIDENCE_HOLD_COPY.blockedEdgeLabel;
    }

    const analystToPersist = edgeById.get("analyst_to_persist");
    if (analystToPersist) {
      analystToPersist.status = "blocked";
      analystToPersist.label = EVIDENCE_HOLD_COPY.blockedEdgeLabel;
    }
  }

  if (interrupt?.status === "resolved") {
    const analystReview = nodeById.get("analyst_review");
    if (analystReview) {
      analystReview.status = "completed";
      analystReview.detail = `Reviewer action ${interrupt.reviewer_response ?? "recorded"} resumed the checkpointed workflow.`;
    }

    const analystToPersist = edgeById.get("analyst_to_persist");
    if (analystToPersist) {
      analystToPersist.status = "completed";
      analystToPersist.label = "resumed";
    }
  }

  if (workflow.status === "completed" && session.status === "completed" && workspace.review_interrupt == null) {
    const autoFinalize = nodeById.get("auto_finalize");
    if (autoFinalize && workspace.approval_summary?.approval_mode === "auto_approved") {
      autoFinalize.status = "completed";
      autoFinalize.detail = "System finalized the recommendation without requiring reviewer input.";
    }
  }

  if (Number.isFinite(playbackStage) && playbackStage < CASE_GRAPH_PLAYBACK_STAGES.length) {
    for (const node of graphNodes) {
      node.status = "idle";
    }
    for (const edge of graphEdges) {
      edge.status = "idle";
    }

    CASE_GRAPH_PLAYBACK_STAGES.forEach((stage, index) => {
      const isPastStage = index < playbackStage;
      const isCurrentStage = index === playbackStage;
      for (const nodeId of stage.nodes) {
        const node = nodeById.get(nodeId);
        if (!node) continue;
        if (nodeId === "analyst_review") {
          node.status = isCurrentStage ? "paused" : isPastStage ? "completed" : "idle";
          if (isCurrentStage) {
            node.detail = `${interrupt?.queue ?? "Reviewer queue"} is ready for a human decision.`;
          }
          continue;
        }
        node.status = isPastStage ? "completed" : isCurrentStage ? "running" : "idle";
      }
      for (const edgeId of stage.edges) {
        const edge = edgeById.get(edgeId);
        if (!edge) continue;
        edge.status = isPastStage ? "completed" : isCurrentStage ? "running" : "idle";
        if (edgeId === "analyst_to_persist" && isCurrentStage) {
          edge.status = "paused";
          edge.label = "awaiting reviewer";
        }
      }
    });

    const persistRecommendation = nodeById.get("persist_recommendation");
    if (persistRecommendation) {
      persistRecommendation.status = playbackStage >= CASE_GRAPH_PLAYBACK_STAGES.length - 1 ? "pending" : "idle";
      if (playbackStage >= CASE_GRAPH_PLAYBACK_STAGES.length - 1) {
        persistRecommendation.detail = "The workflow will persist the recommendation after reviewer approval is recorded.";
      }
    }

    const autoFinalize = nodeById.get("auto_finalize");
    if (autoFinalize) {
      autoFinalize.status = "idle";
    }

    const gateToAuto = edgeById.get("gate_to_auto");
    if (gateToAuto) {
      gateToAuto.status = "idle";
    }
  }

  return { graph_nodes: graphNodes, graph_edges: graphEdges };
}

function shouldRetryResourceRequest(error: unknown): boolean {
  return error instanceof ApiTimeoutError || (error instanceof ApiRequestError && [502, 503, 504].includes(error.status));
}

function useApiResource<T>(path: string | null, refreshToken = 0) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const previousPathRef = useRef(path);

  useEffect(() => {
    let cancelled = false;
    const pathChanged = previousPathRef.current !== path;
    previousPathRef.current = path;
    if (pathChanged) {
      setData(null);
    }
    if (!path) {
      setError(null);
      return () => {
        cancelled = true;
      };
    }
    setError(null);
    apiGetWithRetry<T>(path, {
      attempts: 3,
      delayMs: 400,
      shouldRetry: shouldRetryResourceRequest,
    })
      .then((payload) => {
        if (!cancelled) {
          setData(payload);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) {
          setError(err.message);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [path, refreshToken]);

  return { data, error };
}

function OverviewPage() {
  const navigate = useNavigate();
  const overview = useApiResource<OverviewPayload>("/api/dashboard/overview");
  const cases = useApiResource<CaseQueueItem[]>("/api/cases");
  const rules = useApiResource<CandidateRuleListItem[]>("/api/reviews/candidate-rules");
  const impact = useApiResource<ImpactPayload>("/api/impact/summary");
  const governance = useApiResource<PilotReadinessPayload>("/api/admin/pilot-readiness");

  if (overview.error || cases.error || rules.error || impact.error || governance.error) {
    return <ErrorState message={overview.error ?? cases.error ?? rules.error ?? impact.error ?? governance.error ?? "Unknown error"} />;
  }

  if (!overview.data || !cases.data || !rules.data || !impact.data || !governance.data) {
    return <LoadingState />;
  }

  const data = overview.data;
  const caseData = cases.data;
  const ruleData = rules.data;
  const impactData = impact.data;
  const governanceData = governance.data;
  const criticalAlerts = data.alerts.filter((alert) => alert.severity === "critical" || alert.severity === "high");
  const awaitingCases = caseData.filter((item) => !item.stage.toLowerCase().includes("closed") && !item.stage.toLowerCase().includes("completed"));
  const pendingRules = ruleData.filter((item) => item.status !== "approved");
  const openRemediation = impactData.remediation_items.filter((item) => item.status !== "Closed");
  const fallbackRollbackEvents = [governanceData.retrieval_health.last_fallback_drill_at, governanceData.rollback_status.rehearsed_at].filter(Boolean).length;
  const regionalExposure = data.exposure_by_region.filter((item) => item.value > 0).length;
  const regionalExposureMaxValue = Math.max(...data.exposure_by_region.map((item) => item.value), 1);
  const metrics = [
    { title: "Critical Alerts", value: criticalAlerts.length, delta: "Open Impact Management", tone: "danger", onClick: () => navigate("/impact") },
    { title: "Cases Awaiting Review", value: awaitingCases.length, delta: "Open Case Operations", tone: "warning", onClick: () => navigate("/cases") },
    { title: "Candidate Rules Pending", value: pendingRules.length, delta: "Open Regulatory Intelligence", tone: "info", onClick: () => navigate("/regulatory") },
    { title: "Open Remediation Tasks", value: openRemediation.length, delta: "Open Impact Management", tone: "warning", onClick: () => navigate("/impact") },
    { title: "Fallback / Rollback Events", value: fallbackRollbackEvents, delta: "Open Governance", tone: "neutral", onClick: () => navigate("/admin") },
    { title: "Regional Exposure", value: regionalExposure, delta: "Open Impact Management", tone: "primary", onClick: () => navigate("/impact") },
  ] as const;
  const priorityItems = [
    ...criticalAlerts.slice(0, 2).map((alert) => ({
      id: `priority-alert-${alert.id}`,
      title: alert.title,
      meta: `${alert.jurisdiction} · ${alert.area}`,
      detail: `${alert.timestamp} · review alert handling`,
      tone: alert.severity === "critical" ? "danger" : "warning",
    })),
    ...awaitingCases.slice(0, 2).map((item) => ({
      id: `priority-case-${item.id}`,
      title: `${item.client} / ${item.product}`,
      meta: `${item.id} · ${item.stage}`,
      detail: `${item.sla} · owner ${item.owner}`,
      tone: riskTone(item.risk_score),
    })),
  ].slice(0, 4);

  const liveActivity = [
    ...data.workflow_board.flatMap((column) =>
      column.items.slice(0, 2).map((item) => ({
        id: `${column.id}-${item.id}`,
        title: item.title,
        meta: `${column.title} · ${item.jurisdiction}`,
        detail: `${item.age} · workflow visible to reviewers through board and live session`,
        tone: column.id === "blocked" ? "warning" : column.id === "completed" ? "success" : "info",
      })),
    ),
    ...data.alerts.slice(0, 2).map((alert) => ({
      id: `alert-${alert.id}`,
      title: alert.title,
      meta: `${alert.severity} · ${alert.jurisdiction}`,
      detail: `${alert.area} · ${alert.timestamp}`,
      tone: alert.severity === "critical" ? "danger" : "warning",
    })),
  ].slice(0, 6);
  const liveExceptions = [
    ...liveActivity,
    ...governanceData.sla_alarms.slice(0, 3).map((alarm) => ({
      id: `alarm-${alarm.alarm_id}`,
      title: alarm.summary,
      meta: `${alarm.scope} · ${alarm.severity}`,
      detail: `${alarm.owner} · due ${alarm.due_by}`,
      tone: alarm.severity === "critical" ? "danger" : alarm.severity === "high" ? "warning" : "info",
    })),
  ].slice(0, 6);
  const savedViews = [
    "Today’s Human Overrides",
    "High Risk Approvals",
    "Rollback / Fallback Events",
    "Jurisdiction Boundary Exceptions",
  ];
  const workflowColumnMeta = (column: OverviewPayload["workflow_board"][number]) => {
    const key = `${column.id} ${column.title}`.toLowerCase();

    if (key.includes("blocked") || key.includes("await")) {
      return {
        priority: 0,
        tone: "danger" as const,
        emphasis: "critical",
        summary: "Needs reviewer action",
      };
    }

    if (key.includes("detect") || key.includes("exception")) {
      return {
        priority: 1,
        tone: "warning" as const,
        emphasis: "attention",
        summary: "Requires grounding or triage",
      };
    }

    if (key.includes("ground")) {
      return {
        priority: 2,
        tone: "info" as const,
        emphasis: "active",
        summary: "Preparing evidence context",
      };
    }

    if (key.includes("publish") || key.includes("complete")) {
      return {
        priority: 3,
        tone: "success" as const,
        emphasis: "stable",
        summary: "Flowing without intervention",
      };
    }

    return {
      priority: 4,
      tone: "neutral" as const,
      emphasis: "default",
      summary: "Operational queue",
    };
  };
  const workflowColumns = data.workflow_board
    .filter((column) => column.count > 0 || column.items.length > 0)
    .sort((left, right) => {
      const leftMeta = workflowColumnMeta(left);
      const rightMeta = workflowColumnMeta(right);
      return leftMeta.priority - rightMeta.priority || right.count - left.count;
    });

  return (
    <>
      <PageHeader
        title="Overview"
        subtitle="Cross-border compliance posture across operations, rules, impacts, and controls"
        actions={
          <button className="primary-button" onClick={() => navigate("/impact")} type="button">Review Alerts</button>
        }
      />

      <section className="metric-grid">
        {metrics.map((metric) => (
          <MetricTile key={metric.title} {...metric} />
        ))}
      </section>

      <section className="overview-live-grid">
        <Panel title="Priority Queue" action={<div className="action-row"><button className="ghost-button" onClick={() => navigate("/impact")} type="button">Review Alerts</button><button className="ghost-button" onClick={() => navigate("/cases")} type="button">Open Cases</button></div>}>
          <div className="stack-list">
            {priorityItems.map((item) => (
              <article key={item.id} className="list-card">
                <div className="list-card__title-row">
                  <StatusChip tone={item.tone}>{item.meta}</StatusChip>
                </div>
                <strong>{item.title}</strong>
                <p>{item.detail}</p>
              </article>
            ))}
          </div>
        </Panel>

        <Panel title="Workflow Status Board" action={<button className="ghost-button" onClick={() => navigate("/cases")} type="button">View Operations</button>}>
          <div className="workflow-board">
            {workflowColumns.map((column) => {
              const meta = workflowColumnMeta(column);

              return (
              <section key={column.id} className={`workflow-column workflow-column--${meta.emphasis}`}>
                <div className="workflow-column__header">
                  <div>
                    <span>{column.title}</span>
                    <p className="workflow-column__summary">{meta.summary}</p>
                  </div>
                  <StatusChip tone={meta.tone}>{column.count}</StatusChip>
                </div>
                {column.items.map((item) => (
                  <article key={item.id} className="workflow-card">
                    <strong>{item.title}</strong>
                    <div className="muted-row">
                      <span>{item.jurisdiction}</span>
                      <span>{item.age}</span>
                    </div>
                  </article>
                ))}
              </section>
            );})}
          </div>
        </Panel>

        <Panel title="Live Exceptions" action={<button className="ghost-button" onClick={() => navigate("/audit")} type="button">Review Exceptions</button>}>
          <LiveEventList items={liveExceptions} compact />
        </Panel>
      </section>

      <section className="overview-live-grid">
        <Panel title="Regional Exposure Snapshot">
          <div className="impact-summary">
            <RegionalExposureMap exposures={data.exposure_by_region} />
            <div className="bar-stack">
              {data.exposure_by_region.map((bar) => (
                <div key={bar.label} className="bar-stack__row">
                  <span>{bar.label}</span>
                  <div className="bar-track">
                    <div className={`bar-fill tone-${bar.tone}`} style={{ width: `${(bar.value / regionalExposureMaxValue) * 100}%` }} />
                  </div>
                  <strong>{bar.value}</strong>
                </div>
              ))}
            </div>
          </div>
        </Panel>

        <Panel title="Source Health" action={<button className="ghost-button" onClick={() => navigate("/regulatory")} type="button">View Regulatory Health</button>}>
          <table className="dense-table">
            <thead>
              <tr>
                <th>Jurisdiction</th>
                <th>Status</th>
                <th>Freshness</th>
              </tr>
            </thead>
            <tbody>
              {data.source_health.slice(0, 5).map((row) => (
                <tr key={row.jurisdiction}>
                  <td>{row.jurisdiction}</td>
                  <td>
                    <StatusChip tone={row.status === "healthy" ? "success" : row.status === "lagging" ? "warning" : "info"}>
                      {row.status}
                    </StatusChip>
                  </td>
                  <td>{row.freshness}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel title="Platform Health" action={<button className="ghost-button" onClick={() => navigate("/admin")} type="button">Open Governance</button>}>
          <div className="section-stack">
            <section className="interrupt-card">
              <div className="list-card__title-row">
                <StatusChip tone={governanceData.rollback_status.rollback_ready ? "success" : "warning"}>{governanceData.rollback_status.live_transport}</StatusChip>
                <StatusChip tone={governanceData.retrieval_health.foundry_mode === "available" ? "success" : "warning"}>{governanceData.retrieval_health.foundry_mode}</StatusChip>
              </div>
              <strong>Workflow resilience and retrieval guardrails</strong>
              <p>Fallback mode {governanceData.rollback_status.fallback_mode} · identity {governanceData.retrieval_health.identity_propagation}</p>
            </section>
            <section className="info-block compact">
              <h4>Workflow Health</h4>
              <ul className="bullet-list">
                {governanceData.workflow_health.slice(0, 3).map((item) => (
                  <li key={item.workflow_name}>{item.workflow_name}: {item.healthy_runs} healthy · {item.retrying_runs} retrying · {item.stuck_runs} stuck</li>
                ))}
              </ul>
            </section>
          </div>
        </Panel>
      </section>

      <section className="overview-live-grid">
        <Panel title="Recent Critical Events" action={<button className="ghost-button" onClick={() => navigate("/audit")} type="button">Open Audit Trace</button>}>
          <div className="stack-list">
            {liveActivity.slice(0, 4).map((item) => (
              <article key={item.id} className="list-card">
                <strong>{item.title}</strong>
                <div className="muted-row">
                  <span>{item.meta}</span>
                  <span>{item.detail}</span>
                </div>
              </article>
            ))}
          </div>
        </Panel>

        <Panel title="Saved Views">
          <div className="stack-list">
            {savedViews.map((item) => (
              <article key={item} className="list-card">
                <strong>{item}</strong>
                <div className="action-row">
                  <button className="ghost-button" type="button">Open View</button>
                </div>
              </article>
            ))}
          </div>
        </Panel>

        <Panel title="Quick Actions">
          <div className="section-stack">
            <div className="action-row">
              <button className="ghost-button" onClick={() => navigate("/audit")} type="button">Open Audit Trace</button>
              <button className="ghost-button" type="button">Run Daily Review</button>
              <button className="primary-button" type="button">Export Morning Summary</button>
            </div>
            <section className="info-block compact">
              <h4>Action Notes</h4>
              <ul className="bullet-list">
                <li>Launch the daily operations review</li>
                <li>Export the morning briefing for leadership</li>
                <li>Open the current audit investigation context</li>
              </ul>
            </section>
          </div>
        </Panel>
      </section>
    </>
  );
}

function RegulatoryPage() {
  const navigate = useNavigate();
  const [selectedId, setSelectedId] = useState("upd_sfc_circulars_001");
  const list = useApiResource<RegulatoryUpdateListItem[]>("/api/regulatory/updates");
  const ruleQueue = useApiResource<CandidateRuleListItem[]>("/api/reviews/candidate-rules");
  const detail = useApiResource<RegulatoryUpdateDetail>(`/api/regulatory/updates/${selectedId}`);
  const ruleReview = useApiResource<CandidateRuleReviewPayload>(
    detail.data?.candidate_rule_ids[0]
      ? `/api/reviews/candidate-rules/${detail.data.candidate_rule_ids[0]}`
      : "/api/reviews/candidate-rules/cr_sfc_circulars_001",
  );
  const workflow = useApiResource<WorkflowSummary>(
    detail.data ? `/api/workflows/${detail.data.workflow_run_id}` : "/api/workflows/wrk_w2_sfc_20260503",
  );

  useEffect(() => {
    if (list.data?.length && !list.data.some((item) => item.id === selectedId)) {
      setSelectedId(list.data[0].id);
    }
  }, [list.data, selectedId]);

  if (list.error || ruleQueue.error || detail.error || ruleReview.error || workflow.error) {
    return <ErrorState message={list.error ?? ruleQueue.error ?? detail.error ?? ruleReview.error ?? workflow.error ?? "Unknown error"} />;
  }

  if (!list.data || !ruleQueue.data || !detail.data || !ruleReview.data || !workflow.data) {
    return <LoadingState />;
  }

  const detailData = detail.data;
  const ruleReviewData = ruleReview.data;
  const workflowEvents = buildWorkflowEvents(workflow.data);
  const regulatoryMetrics = [
    { title: "New Updates Today", value: list.data.length, delta: `${detailData.regulator} active`, tone: "warning", onClick: () => navigate(`/regulatory`) },
    { title: "High Severity Changes", value: list.data.filter((item) => item.severity === "critical" || item.severity === "high").length, delta: "Priority review", tone: "danger", onClick: () => navigate(`/regulatory`) },
    { title: "Candidate Rules Pending Review", value: ruleQueue.data.filter((item) => item.status !== "approved").length, delta: "Awaiting review", tone: "info", onClick: () => navigate(`/rules/${detailData.candidate_rule_ids[0]}`) },
    { title: "Low Confidence Extractions", value: list.data.filter((item) => item.confidence < 0.85).length, delta: "Needs analyst review", tone: "neutral", onClick: () => navigate(`/audit`) },
    { title: "Source Failures", value: list.data.filter((item) => item.status.toLowerCase().includes("failed") || item.status.toLowerCase().includes("error")).length, delta: `${detailData.source_status.retry_state} runtime`, tone: "warning", onClick: () => navigate(`/regulatory`) },
  ] as const;
  const conversionFunnel = [
    { label: "Incoming updates", value: list.data.length },
    { label: "Candidate rules", value: ruleQueue.data.length },
    { label: "Awaiting approval", value: ruleQueue.data.filter((item) => item.status !== "approved").length },
    { label: "Approved", value: ruleQueue.data.filter((item) => item.status === "approved").length },
  ];
  const reviewerDecisionItems = ruleReviewData.decision_history.length
    ? ruleReviewData.decision_history.slice(0, 4)
    : [{ decision: "awaiting_review", actor: "Compliance reviewer", decided_at: "Pending", comment: "No reviewer decision has been captured yet." }];

  return (
    <>
      <PageHeader
        title="Regulatory Intelligence"
        subtitle="Monitor regulatory changes, convert them into governed rule actions, and track source quality"
        actions={
          <>
            <button className="ghost-button">Open Source Registry</button>
            <button className="ghost-button" onClick={() => navigate("/audit")} type="button">Open Audit Trace</button>
            <button
              className="primary-button"
              onClick={() => navigate(`/rules/${detailData.candidate_rule_ids[0]}`)}
              type="button"
            >
              Create Candidate Rule
            </button>
          </>
        }
      />

      <section className="metric-grid">
        {regulatoryMetrics.map((metric) => (
          <MetricTile key={metric.title} {...metric} />
        ))}
      </section>

      <div className="filter-bar">
        {["Jurisdiction", "Regulator", "Severity", "Update Type", "Date", "Confidence", "Saved View"].map((item) => (
          <div key={item} className="filter-pill">
            {item}
          </div>
        ))}
      </div>

      <section className="three-pane-layout">
        <Panel title="Incoming Updates" action={<button className="ghost-button" onClick={() => navigate("/audit")} type="button">Open Audit Trace</button>}>
          <div className="stack-list">
            {list.data.map((item) => (
              <button
                key={item.id}
                className={`update-card ${selectedId === item.id ? "selected" : ""}`}
                onClick={() => {
                  setSelectedId(item.id);
                }}
                type="button"
              >
                <div className="muted-row">
                  <span>{item.regulator} / {item.jurisdiction}</span>
                  <span>{Math.round(item.confidence * 100)}%</span>
                </div>
                <strong>{item.title}</strong>
                <div className="muted-row">
                  <span>{item.attachments} attachments · {item.status}</span>
                  <span>{item.effective_date}</span>
                </div>
              </button>
            ))}
          </div>
        </Panel>

        <Panel title="Selected Update" action={<button className="ghost-button" onClick={() => navigate(`/audit/regulatory-update/${detailData.id}`)} type="button">Open Audit Trace</button>}>
          <div className="selected-header">
            <h3>{detail.data.title}</h3>
            <div className="chip-row">
              <StatusChip tone={detailData.severity === "critical" ? "danger" : "warning"}>
                {detailData.severity}
              </StatusChip>
              <StatusChip tone="info">{detailData.jurisdiction}</StatusChip>
              <StatusChip tone="success">Effective {detailData.effective_date}</StatusChip>
              <StatusChip tone="neutral">{detailData.source_status.cadence}</StatusChip>
            </div>
          </div>
          <div className="section-stack">
            {detailData.summary_sections.map((section) => (
              <section key={section.title} className="info-block">
                <h4>{section.title}</h4>
                <p>{section.body}</p>
              </section>
            ))}
            <section className="info-block compact">
              <h4>Source Runtime</h4>
              <p>
                {detailData.source_status.source_name} · last run {detailData.source_status.last_run_at}
                <br />
                next run {detailData.source_status.next_run_at} · fingerprint {detailData.source_status.latest_fingerprint}
              </p>
            </section>
            {detailData.conflict_flags.length ? (
              <section className="info-block compact">
                <h4>Conflict Flags</h4>
                <ul className="bullet-list">
                  {detailData.conflict_flags.map((flag) => (
                    <li key={flag}>{flag}</li>
                  ))}
                </ul>
              </section>
            ) : null}
          </div>
          <div className="action-row">
            {detailData.actions.map((action) => (
              <button
                key={action}
                className={action === "Create Candidate Rule" ? "primary-button" : "ghost-button"}
                type="button"
                onClick={() => {
                  if (action === "Create Candidate Rule" || action === "Open AG-UI Session") {
                    navigate(`/rules/${detailData.candidate_rule_ids[0]}`);
                  }
                }}
              >
                {action}
              </button>
            ))}
          </div>
        </Panel>

        <Panel title="Evidence Rail" action={<button className="ghost-button" onClick={() => navigate(`/audit/candidate-rule/${detailData.candidate_rule_ids[0]}`)} type="button">View Evidence</button>}>
          <div className="section-stack">
            {detailData.evidence_sections.map((item) => (
              <section key={item.id} className="evidence-card">
                <div className="mono">{item.id}</div>
                <h4>{item.title}</h4>
                <p>{item.body}</p>
              </section>
            ))}
            <section className="info-block compact">
              <h4>Retrieval Traces</h4>
              <ul className="bullet-list">
                {detailData.retrieval_traces.map((trace) => (
                  <li key={trace.trace_id}>{trace.knowledge_base} · {trace.query}</li>
                ))}
              </ul>
            </section>
            {detailData.translation_artifacts.length ? (
              <section className="info-block compact">
                <h4>Translation Lineage</h4>
                <ul className="bullet-list">
                  {detailData.translation_artifacts.map((artifact) => (
                    <li key={artifact.artifact_id}>{artifact.source_language} to {artifact.target_language} · {Math.round(artifact.confidence * 100)}%</li>
                  ))}
                </ul>
              </section>
            ) : null}
            <section className="workflow-progress">
              <h4>Workflow Progress</h4>
              <div className="progress-bar">
                <div className="progress-bar__fill" style={{ width: `${workflow.data.percent_complete}%` }} />
              </div>
              <div className="muted-row">
                <span>{formatStageLabel(workflow.data.current_stage)}</span>
                <span>{workflow.data.percent_complete}%</span>
              </div>
            </section>
          </div>
        </Panel>
      </section>

      <section className="overview-live-grid">
        <Panel title="Candidate Rule Queue" action={<div className="action-row"><button className="ghost-button" onClick={() => navigate(`/rules/${detailData.candidate_rule_ids[0]}`)} type="button">Review Rule</button><button className="ghost-button" onClick={() => navigate(`/rules/${detailData.candidate_rule_ids[0]}`)} type="button">Open Queue</button></div>}>
          <div className="stack-list">
            {ruleQueue.data.slice(0, 5).map((rule) => (
              <button key={rule.id} className={`update-card ${rule.id === detailData.candidate_rule_ids[0] ? "selected" : ""}`} onClick={() => navigate(`/rules/${rule.id}`)} type="button">
                <div className="muted-row">
                  <span>{rule.jurisdiction} / {rule.review_queue}</span>
                  <span>{Math.round(rule.confidence * 100)}%</span>
                </div>
                <strong>{rule.title}</strong>
                <div className="muted-row">
                  <span>{rule.status}</span>
                  <span>Effective {rule.effective_date}</span>
                </div>
              </button>
            ))}
          </div>
        </Panel>

        <Panel title="Conflict Analysis" action={<button className="ghost-button" onClick={() => navigate(`/audit/regulatory-update/${detailData.id}`)} type="button">View Conflicts</button>}>
          <div className="section-stack">
            <section className="interrupt-card">
              <div className="list-card__title-row">
                <StatusChip tone={detailData.conflict_flags.length ? "warning" : "success"}>{detailData.conflict_flags.length ? "Conflict flags" : "No conflict flags"}</StatusChip>
                <span className="mono">{detailData.source_status.source_id}</span>
              </div>
              <strong>Cross-jurisdiction and policy overlap review</strong>
              <p>Track overlapping obligations, translation risk, and jurisdiction precedence before promoting a candidate rule.</p>
            </section>
            <section className="info-block compact">
              <h4>Current Flags</h4>
              <ul className="bullet-list">
                {(detailData.conflict_flags.length ? detailData.conflict_flags : ["No active conflict flags on the selected update."]).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Extraction Quality Exceptions</h4>
              <ul className="bullet-list">
                {ruleReviewData.translation_artifacts.length ? ruleReviewData.translation_artifacts.map((artifact) => (
                  <li key={artifact.artifact_id}>{artifact.source_language} to {artifact.target_language} · {Math.round(artifact.confidence * 100)}% confidence</li>
                )) : <li>No translation or extraction exception is currently open.</li>}
              </ul>
            </section>
          </div>
        </Panel>

        <Panel title="Rule Conversion Funnel">
          <div className="stack-list">
            {conversionFunnel.map((item) => (
              <article key={item.label} className="list-card">
                <strong>{item.label}</strong>
                <div className="muted-row">
                  <span>Current volume</span>
                  <span>{item.value}</span>
                </div>
              </article>
            ))}
            <section className="info-block compact">
              <h4>Workflow Activity</h4>
              <LiveEventList items={workflowEvents} compact />
            </section>
          </div>
        </Panel>
      </section>

      <section className="overview-live-grid">
        <Panel title="Source-to-Rule Lineage" action={<button className="ghost-button" onClick={() => navigate(`/audit/regulatory-update/${detailData.id}`)} type="button">Open Audit Trace</button>}>
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Lineage Summary</h4>
              <p>{detailData.source_status.source_name} to {detailData.candidate_rule_ids[0]} · workflow {workflow.data.workflow_run_id}</p>
            </section>
            <ul className="bullet-list">
              {detailData.retrieval_traces.slice(0, 4).map((trace) => (
                <li key={trace.trace_id}>{trace.knowledge_base} · {trace.query}</li>
              ))}
            </ul>
          </div>
        </Panel>

        <Panel title="Recent Reviewer Decisions" action={<button className="ghost-button" onClick={() => navigate(`/audit/candidate-rule/${detailData.candidate_rule_ids[0]}`)} type="button">View Decision Trail</button>}>
          <div className="stack-list">
            {reviewerDecisionItems.map((entry) => (
              <article key={`${entry.decision}-${entry.decided_at}`} className="list-card">
                <strong>{entry.decision.replaceAll("_", " ")}</strong>
                <div className="muted-row">
                  <span>{entry.actor}</span>
                  <span>{entry.decided_at}</span>
                </div>
                <p>{entry.comment}</p>
              </article>
            ))}
          </div>
        </Panel>

        <Panel title="Extraction Quality Exceptions" action={<button className="ghost-button" onClick={() => navigate(`/audit/candidate-rule/${detailData.candidate_rule_ids[0]}`)} type="button">Open Audit Trace</button>}>
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Quality Notes</h4>
              <ul className="bullet-list">
                {ruleReviewData.agent_rationale.slice(0, 3).map((item) => (
                  <li key={item.title}>{item.title}: {item.body}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Normalized Rule Logic</h4>
              <ul className="bullet-list">
                {ruleReviewData.normalized_logic.slice(0, 4).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
          </div>
        </Panel>
      </section>
    </>
  );
}

function NewCasePage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    client: "Summit Ridge Treasury",
    product: "Structured Deposit",
    jurisdictions: "HK, SG, AU",
    advisor: "R. Ho",
    owner: "R. Ho",
    bookingEntity: "Hong Kong treasury desk",
    distributionRoute: "advisor-led cross-border referral",
    targetLaunchWindow: "2026-05-12",
    proposalSummary: "Treasury client requests a structured deposit with regional distribution support and reviewer coverage across Asia-Pacific jurisdictions.",
    transferRegions: "SG, AU",
    termSheetAttached: true,
    investorClassificationAttached: false,
    dataTransferMapAttached: true,
  });
  const [message, setMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const canSubmit = [
    form.client,
    form.product,
    form.jurisdictions,
    form.advisor,
    form.owner,
    form.bookingEntity,
    form.distributionRoute,
    form.targetLaunchWindow,
    form.proposalSummary,
  ].every((item) => item.trim().length > 0);

  const submitProposal = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!canSubmit || isSubmitting) {
      return;
    }

    setMessage(null);
    setIsSubmitting(true);
    const payload: ProposalSubmissionRequest = {
      client: form.client.trim(),
      product: form.product.trim(),
      jurisdictions: normalizeCommaSeparatedList(form.jurisdictions),
      advisor: form.advisor.trim(),
      owner: form.owner.trim(),
      booking_entity: form.bookingEntity.trim(),
      distribution_route: form.distributionRoute.trim(),
      target_launch_window: form.targetLaunchWindow.trim(),
      proposal_summary: form.proposalSummary.trim(),
      term_sheet_attached: form.termSheetAttached,
      investor_classification_attached: form.investorClassificationAttached,
      data_transfer_map_attached: form.dataTransferMapAttached,
      transfer_regions: normalizeCommaSeparatedList(form.transferRegions),
    };

    try {
      const response = await apiPost<ProposalSubmissionResponse>("/api/cases", payload, { timeoutMs: 60000 });
      await apiGetWithRetry<CaseWorkspacePayload>(`/api/cases/${response.case_id}`, {
        attempts: 5,
        delayMs: 750,
        shouldRetry: (error) => error instanceof ApiRequestError && error.status === 404,
      });
      navigate(`/cases/${response.case_id}`);
    } catch (error) {
      if (error instanceof ApiTimeoutError) {
        setMessage("Case creation is taking longer than expected. Please wait a moment and try again.");
      } else if (error instanceof Error) {
        setMessage(error.message);
      } else {
        setMessage("Unable to submit the proposal right now.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <>
      <PageHeader
        className="page-header--detail"
        title="New Proposal"
        subtitle="Create a cross-border investment proposal, start Wave 3 assessment, and open the live case workspace."
        actions={<button className="ghost-button" onClick={() => navigate("/cases")} type="button">Back to Cases</button>}
      />
      <form className="intake-layout" onSubmit={submitProposal}>
        <Panel title="Proposal Intake">
          <div className="intake-form">
            <label className="form-field">
              <span>Client</span>
              <input value={form.client} onChange={(event) => setForm((current) => ({ ...current, client: event.target.value }))} />
            </label>
            <label className="form-field">
              <span>Product</span>
              <input value={form.product} onChange={(event) => setForm((current) => ({ ...current, product: event.target.value }))} />
            </label>
            <label className="form-field">
              <span>Jurisdictions</span>
              <input value={form.jurisdictions} onChange={(event) => setForm((current) => ({ ...current, jurisdictions: event.target.value }))} />
            </label>
            <label className="form-field">
              <span>Advisor</span>
              <input value={form.advisor} onChange={(event) => setForm((current) => ({ ...current, advisor: event.target.value }))} />
            </label>
            <label className="form-field">
              <span>Case Owner</span>
              <input value={form.owner} onChange={(event) => setForm((current) => ({ ...current, owner: event.target.value }))} />
            </label>
            <label className="form-field">
              <span>Launch Window</span>
              <input value={form.targetLaunchWindow} onChange={(event) => setForm((current) => ({ ...current, targetLaunchWindow: event.target.value }))} />
            </label>
            <label className="form-field form-field--full">
              <span>Booking Entity</span>
              <input value={form.bookingEntity} onChange={(event) => setForm((current) => ({ ...current, bookingEntity: event.target.value }))} />
            </label>
            <label className="form-field form-field--full">
              <span>Distribution Route</span>
              <input value={form.distributionRoute} onChange={(event) => setForm((current) => ({ ...current, distributionRoute: event.target.value }))} />
            </label>
            <label className="form-field form-field--full">
              <span>Proposal Summary</span>
              <textarea value={form.proposalSummary} onChange={(event) => setForm((current) => ({ ...current, proposalSummary: event.target.value }))} rows={6} />
            </label>
          </div>
        </Panel>

        <div className="intake-side">
          <Panel title="Evidence Flags">
            <div className="section-stack">
              <label className="checkbox-field">
                <input
                  checked={form.termSheetAttached}
                  onChange={(event) => setForm((current) => ({ ...current, termSheetAttached: event.target.checked }))}
                  type="checkbox"
                />
                <span>Draft term sheet attached</span>
              </label>
              <label className="checkbox-field">
                <input
                  checked={form.investorClassificationAttached}
                  onChange={(event) => setForm((current) => ({ ...current, investorClassificationAttached: event.target.checked }))}
                  type="checkbox"
                />
                <span>Investor classification evidence attached</span>
              </label>
              <label className="checkbox-field">
                <input
                  checked={form.dataTransferMapAttached}
                  onChange={(event) => setForm((current) => ({ ...current, dataTransferMapAttached: event.target.checked }))}
                  type="checkbox"
                />
                <span>Cross-border data-transfer map attached</span>
              </label>
              <label className="form-field">
                <span>Transfer Regions</span>
                <input value={form.transferRegions} onChange={(event) => setForm((current) => ({ ...current, transferRegions: event.target.value }))} />
              </label>
            </div>
          </Panel>
          <Panel title="Submission Outcome">
            <div className="section-stack">
              <section className="info-block compact">
                <h4>What happens next</h4>
                <p>
                  Submitting creates the case, starts proposal assessment immediately, and redirects into the live Case Workspace.
                </p>
              </section>
              {message ? <div className="status-message">{message}</div> : null}
              <button className="primary-button" disabled={!canSubmit || isSubmitting} type="submit">
                {isSubmitting ? "Submitting..." : "Submit and Run Assessment"}
              </button>
            </div>
          </Panel>
        </div>
      </form>
    </>
  );
}

function CasesQueuePage() {
  const navigate = useNavigate();
  const list = useApiResource<CaseQueueItem[]>("/api/cases");
  const [focusedCaseId, setFocusedCaseId] = useState<string | null>(null);

  useEffect(() => {
    const caseList = list.data;
    if (!caseList?.length) {
      setFocusedCaseId(null);
      return;
    }

    setFocusedCaseId((current) =>
      current && caseList.some((item) => item.id === current) ? current : caseList[0].id,
    );
  }, [list.data]);

  const snapshot = useApiResource<CaseWorkspacePayload>(
    focusedCaseId ? `/api/cases/${focusedCaseId}` : null,
  );

  if (list.error || snapshot.error) {
    return <ErrorState message={list.error ?? snapshot.error ?? "Unknown error"} />;
  }

  if (!list.data || !snapshot.data) {
    return <LoadingState />;
  }

  const snapshotData = snapshot.data;

  const casesMetrics = [
    { title: "Open Cases", value: list.data.length, delta: "Across active desks", tone: "info", onClick: () => navigate("/cases") },
    { title: "Awaiting Legal Review", value: list.data.filter((item) => item.stage.toLowerCase().includes("legal")).length, delta: "Escalated cases", tone: "warning", onClick: () => navigate("/cases") },
    { title: "High Risk Cases", value: list.data.filter((item) => item.risk_score >= 75).length, delta: "Immediate review", tone: "danger", onClick: () => navigate("/cases") },
    { title: "SLA Breaches", value: list.data.filter((item) => item.sla.toLowerCase().includes("breach") || item.sla.toLowerCase().includes("overdue")).length, delta: "Requires immediate action", tone: "danger", onClick: () => navigate("/cases") },
    { title: "Evidence Gaps", value: list.data.reduce((sum, item) => sum + item.missing_evidence_count, 0), delta: "Blocking missing items", tone: "warning", onClick: () => navigate(`/cases/${snapshotData.case.id}`) },
    { title: "Auto-Approved Today", value: list.data.filter((item) => item.recommendation.toLowerCase().includes("approve")).length, delta: "Fast-path recommendations", tone: "success", onClick: () => navigate("/cases") },
  ] as const;
  const myQueue = list.data.filter((item) => item.owner === snapshotData.case.owner).slice(0, 5);
  const recentDecisions = snapshotData.decision_history.slice(0, 4);
  const humanOverrides = recentDecisions.filter((entry) => entry.actor.toLowerCase() !== "system");

  return (
    <>
      <PageHeader
        title="Case Operations"
        subtitle="Manage cross-border proposals, reviewer actions, evidence gaps, and approval routing"
        actions={
          <>
            <button className="ghost-button" onClick={() => navigate("/audit")} type="button">Open Audit Trace</button>
            <button className="primary-button" onClick={() => navigate("/cases/new")} type="button">Start New Case</button>
          </>
        }
      />

      <section className="metric-grid">
        {casesMetrics.map((metric) => (
          <MetricTile key={metric.title} {...metric} />
        ))}
      </section>

      <div className="filter-bar">
        {["All Active", "High Risk", "Awaiting Legal", "SLA Breach Today", "My Queue"].map((item, index) => (
          <div key={item} className={`filter-pill ${index === 0 ? "active" : ""}`}>
            {item}
          </div>
        ))}
      </div>

      <section className="two-column-layout">
        <Panel title="Case Queue" className="queue-panel">
          <table className="dense-table dense-table--cases">
            <thead>
              <tr>
                <th>Case ID</th>
                <th>Client / Product</th>
                <th>Jurisdictions</th>
                <th>Risk</th>
                <th>Stage</th>
                <th>SLA</th>
                <th>Owner</th>
                <th>Recommendation</th>
              </tr>
            </thead>
            <tbody>
              {list.data.map((item) => (
                <tr
                  key={item.id}
                  onClick={() => navigate(`/cases/${item.id}`)}
                >
                  <td className="mono">{item.id}</td>
                  <td>{item.client} / {item.product}</td>
                  <td>{item.jurisdictions.join(", ")}</td>
                  <td>
                    <StatusChip tone={riskTone(item.risk_score)}>{item.risk_score}</StatusChip>
                  </td>
                  <td>{item.stage}</td>
                  <td>{item.sla}</td>
                  <td>{item.owner}</td>
                  <td>{item.recommendation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel title="My Queue" className="detail-panel" action={<div className="action-row"><button className="ghost-button" onClick={() => navigate(`/cases/${snapshotData.case.id}`)} type="button">Review Next Case</button><button className="ghost-button" type="button">Filter My Cases</button></div>}>
          <div className="section-stack">
            {myQueue.map((item) => (
              <article key={item.id} className="list-card">
                <div className="list-card__title-row">
                  <StatusChip tone={riskTone(item.risk_score)}>{item.risk_score}</StatusChip>
                  <span className="mono">{item.id}</span>
                </div>
                <strong>{item.client} / {item.product}</strong>
                <div className="muted-row">
                  <span>{item.stage}</span>
                  <span>{item.sla}</span>
                </div>
              </article>
            ))}
            <section className="info-block compact">
              <h4>Approval Routing Summary</h4>
              <p>
                {snapshotData.approval_summary
                  ? `${formatStageLabel(snapshotData.approval_summary.approval_mode)} · score ${snapshotData.approval_summary.aggregate_score}/${snapshotData.approval_summary.manual_review_threshold}`
                  : "No approval routing summary"}
              </p>
            </section>
          </div>
        </Panel>
      </section>

      <section className="two-column-layout bottom-grid">
        <Panel title="Approval Routing Summary" action={<div className="action-row"><button className="ghost-button" type="button">View Decision Trail</button><button className="ghost-button" onClick={() => navigate(`/audit/case/${snapshotData.case.id}`)} type="button">Open Audit Trace</button></div>}>
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Missing Evidence</h4>
              <ul className="bullet-list">
                {snapshotData.missing_evidence.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Jurisdiction Applicability</h4>
              <ul className="bullet-list">
                {snapshotData.jurisdiction_applicability.map((item) => (
                  <li key={item.jurisdiction}>{item.jurisdiction}: {item.applicability}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Escalations</h4>
              <ul className="bullet-list">
                {snapshotData.escalation_targets.length ? snapshotData.escalation_targets.map((item) => (
                  <li key={item}>{item}</li>
                )) : <li>No active escalation targets.</li>}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Generated Documents</h4>
              <ul className="bullet-list">
                {snapshotData.generated_documents.map((item) => (
                  <li key={item.artifact_id}>{item.title} · {item.draft_label}</li>
                ))}
              </ul>
            </section>
            <div className="action-row">
              <button className="ghost-button" type="button">Request Evidence</button>
              <button className="ghost-button" type="button">Open Draft Artifacts</button>
            </div>
          </div>
        </Panel>

        <Panel title="Recent Decisions and Trace" action={<div className="action-row"><button className="ghost-button" onClick={() => navigate(`/audit/case/${snapshotData.case.id}`)} type="button">View Decision Trail</button><button className="ghost-button" onClick={() => navigate(`/cases/${snapshotData.case.id}`)} type="button">Open Case Workspace</button></div>}>
          <div className="section-stack">
            <div className="stack-list">
              {recentDecisions.length ? recentDecisions.map((entry) => (
                <article key={`${entry.decision}-${entry.decided_at}`} className="list-card">
                  <strong>{entry.decision.replaceAll("_", " ")}</strong>
                  <div className="muted-row">
                    <span>{entry.actor}</span>
                    <span>{entry.decided_at}</span>
                  </div>
                  <p>{entry.comment}</p>
                </article>
              )) : <article className="list-card"><strong>No recent decisions</strong><p>The case is still awaiting reviewer action.</p></article>}
            </div>
            <section className="info-block compact">
              <h4>Current Recommendation</h4>
              <p>{snapshotData.recommendation_title}</p>
            </section>
            <section className="info-block compact">
              <h4>Human Overrides</h4>
              <ul className="bullet-list">
                {humanOverrides.length ? humanOverrides.map((entry) => (
                  <li key={`${entry.actor}-${entry.decided_at}`}>{entry.actor} · {entry.decision.replaceAll("_", " ")}</li>
                )) : <li>No manual override has been captured on the current snapshot.</li>}
              </ul>
            </section>
          </div>
        </Panel>
      </section>
    </>
  );
}

function CaseWorkspacePage() {
  const navigate = useNavigate();
  const { caseId = "CASE-CBI-20481" } = useParams();
  const [refreshKey, setRefreshKey] = useState(0);
  const workspace = useApiResource<CaseWorkspacePayload>(`/api/cases/${caseId}`, refreshKey);
  const workflow = useApiResource<WorkflowSummary>(
    workspace.data ? `/api/workflows/${workspace.data.linked_workflow_run_id}` : "/api/workflows/wrk_w3_case_cbi_20481",
    refreshKey,
  );
  const agUiSession = useApiResource<AgUiSession>(
    workspace.data ? `/api/ag-ui/sessions/${workspace.data.live_session_id}` : "/api/ag-ui/sessions/sess_w3_case_cbi_20481",
    refreshKey,
  );
  const [comment, setComment] = useState("Legal review confirms the transition issue and permits proceed-with-conditions handling.");
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();
  const [graphPlaybackStage, setGraphPlaybackStage] = useState<number>(Number.POSITIVE_INFINITY);
  const shouldPlayCaseGraph =
    workspace.data?.review_interrupt?.status === "pending" &&
    (workspace.data?.decision_history.length ?? 0) === 0 &&
    !!workflow.data?.started_at &&
    Date.now() - Date.parse(workflow.data.started_at) < 10 * 60 * 1000;

  useEffect(() => {
    if (!workflow.data || !agUiSession.data) {
      return undefined;
    }

    const shouldPoll = workflow.data.status === "running" && agUiSession.data.status === "streaming";
    if (!shouldPoll) {
      return undefined;
    }

    const intervalId = window.setInterval(() => {
      setRefreshKey((value) => value + 1);
    }, 4000);

    return () => {
      window.clearInterval(intervalId);
    };
  }, [agUiSession.data, workflow.data, caseId]);

  useEffect(() => {
    setGraphPlaybackStage(shouldPlayCaseGraph ? 0 : Number.POSITIVE_INFINITY);
  }, [caseId, shouldPlayCaseGraph]);

  useEffect(() => {
    if (!shouldPlayCaseGraph || !Number.isFinite(graphPlaybackStage) || graphPlaybackStage >= CASE_GRAPH_PLAYBACK_STAGES.length - 1) {
      return undefined;
    }

    const intervalId = window.setInterval(() => {
      setGraphPlaybackStage((current) =>
        current >= CASE_GRAPH_PLAYBACK_STAGES.length - 1 ? current : current + 1,
      );
    }, CASE_GRAPH_PLAYBACK_INTERVAL_MS);

    return () => {
      window.clearInterval(intervalId);
    };
  }, [graphPlaybackStage, shouldPlayCaseGraph]);

  if (workspace.error || workflow.error || agUiSession.error) {
    return <ErrorState message={workspace.error ?? workflow.error ?? agUiSession.error ?? "Unknown error"} />;
  }

  if (!workspace.data || !workflow.data || !agUiSession.data) {
    return <LoadingState />;
  }

  const workspaceData = workspace.data;

  const liveEvents = buildAgUiEvents(agUiSession.data);
  const graphView = buildRealtimeCaseGraph(workflow.data, workspaceData, agUiSession.data, graphPlaybackStage);
  const isEvidenceHold = workspaceData.approval_summary?.approval_mode === "evidence_hold";
  const bannerStatusLabel = isEvidenceHold ? EVIDENCE_HOLD_COPY.bannerTitle : workspaceData.status;
  const bannerStatusTone: LiveEventTone = isEvidenceHold ? "warning" : workspaceData.review_interrupt ? "warning" : "success";
  const approvalRouteReason = isEvidenceHold ? EVIDENCE_HOLD_COPY.approvalRouteReason : workspaceData.approval_summary?.routing_reason;
  const sessionStatus =
    agUiSession.data.status === "awaiting_reviewer"
      ? "Awaiting reviewer reply"
      : agUiSession.data.status === "interrupted"
        ? "Waiting for advisor evidence"
        : "Streaming workflow context";

  const submitAction = (actionValue: string) => {
    const action = toCaseAction(actionValue);
    const actionLabel = formatCaseActionLabel(actionValue);
    startTransition(() => {
      apiPost<{ status: string; resumed_at: string }>(`/api/cases/${caseId}/decision`, {
        action,
        comment,
      })
        .then((response) => {
          setGraphPlaybackStage(Number.POSITIVE_INFINITY);
          setMessage(`${actionLabel} recorded at ${response.resumed_at}`);
          setRefreshKey((value) => value + 1);
        })
        .catch((err: Error) => setMessage(err.message));
    });
  };

  return (
    <>
      <PageHeader
        className="page-header--detail"
        eyebrow={workspaceData.case.id}
        title={`${workspaceData.case.client} / ${workspaceData.case.product}`}
        subtitle="One-case decision workspace with recommendation, evidence, and approval history"
        actions={
          <div className="chip-row">
            <StatusChip tone="info">AG-UI Thread {workflow.data.workflow_run_id}</StatusChip>
            <StatusChip tone={statusTone(workflow.data.status)}>{workflow.data.status}</StatusChip>
            {workspaceData.approval_summary ? (
              <StatusChip tone={riskTone(workspaceData.approval_summary.aggregate_score)}>
                Score {workspaceData.approval_summary.aggregate_score} / {workspaceData.approval_summary.manual_review_threshold}
              </StatusChip>
            ) : null}
          </div>
        }
      />
      <section className="workspace-grid">
        <div className="workspace-grid__left">
          {workspaceData.left_column.map((group) => (
            <Panel key={group.title} title={group.title}>
              <ul className="bullet-list">
                {group.items.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </Panel>
          ))}
        </div>
        <div className="workspace-grid__center">
          <section className="recommendation-banner">
            <StatusChip tone={bannerStatusTone}>{bannerStatusLabel}</StatusChip>
            <h3>{isEvidenceHold ? EVIDENCE_HOLD_COPY.bannerTitle : workspaceData.recommendation_title}</h3>
            <p>{isEvidenceHold ? EVIDENCE_HOLD_COPY.bannerBody : workspaceData.recommendation_body}</p>
            {workspaceData.approval_summary ? (
              <div className="chip-row">
                <StatusChip tone={workspaceData.approval_summary.requires_human_review ? "warning" : "success"}>
                  {formatApprovalModeLabel(workspaceData.approval_summary.approval_mode)}
                </StatusChip>
                <span className="mono">
                  threshold {workspaceData.approval_summary.manual_review_threshold} · decided by {workspaceData.approval_summary.decided_by}
                </span>
              </div>
            ) : null}
          </section>
          <Panel title="Assessment Workflow Graph">
            <div className="section-stack">
              <div className="chip-row">
                <StatusChip tone={statusTone(workflow.data.status)}>{workflow.data.current_stage}</StatusChip>
                <StatusChip tone={workflow.data.pending_checkpoint_id ? "warning" : "success"}>
                  {formatCheckpointLabel(workflow.data.pending_checkpoint_id)}
                </StatusChip>
                {workflow.data.latest_request_id ? (
                  <StatusChip tone="info">{workflow.data.latest_request_id}</StatusChip>
                ) : null}
              </div>
              <WorkflowGraph nodes={graphView.graph_nodes} edges={graphView.graph_edges} />
              {workspaceData.recommendation_package ? (
                <section className="interrupt-card">
                  <div className="list-card__title-row">
                    <StatusChip tone={workspaceData.review_interrupt ? "warning" : "success"}>
                      {formatApprovalModeLabel(workspaceData.recommendation_package.approval_mode)}
                    </StatusChip>
                    <StatusChip tone="info">
                      Confidence {Math.round(workspaceData.recommendation_package.confidence_score * 100)}%
                    </StatusChip>
                  </div>
                  <strong>{workspaceData.recommendation_package.recommended_title}</strong>
                  <p>{workspaceData.recommendation_package.recommended_body}</p>
                </section>
              ) : null}
            </div>
          </Panel>
          {workspaceData.approval_summary ? (
            <Panel title="Compliance Metrics and Approval Route">
              <div className="section-stack">
                <section className="interrupt-card">
                  <div className="list-card__title-row">
                    <StatusChip tone={riskTone(workspaceData.approval_summary.aggregate_score)}>
                      Aggregate Score {workspaceData.approval_summary.aggregate_score}
                    </StatusChip>
                    <StatusChip tone={workspaceData.approval_summary.requires_human_review ? "warning" : "success"}>
                      Threshold {workspaceData.approval_summary.manual_review_threshold}
                    </StatusChip>
                  </div>
                  <strong>{formatApprovalModeLabel(workspaceData.approval_summary.approval_mode)}</strong>
                  <p>{approvalRouteReason}</p>
                </section>
                <div className="stack-list">
                  {workspaceData.compliance_metrics.map((metric) => (
                    <article key={metric.metric_id} className="list-card">
                      <div className="list-card__title-row">
                        <StatusChip tone={riskTone(metric.score)}>{metric.score}</StatusChip>
                        <span>{metric.weight}% weight</span>
                      </div>
                      <strong>{metric.title}</strong>
                      <p>{metric.rationale}</p>
                    </article>
                  ))}
                </div>
              </div>
            </Panel>
          ) : null}
          {workspaceData.agent_executions.length ? (
            <Panel title="Agent Execution Summary">
              <div className="stack-list">
                {workspaceData.agent_executions.map((item) => (
                  <article key={item.agent_name} className="list-card">
                    <div className="list-card__title-row">
                      <StatusChip tone={statusTone(item.status)}>{item.status}</StatusChip>
                      {item.confidence_score !== null && item.confidence_score !== undefined ? (
                        <span>{Math.round(item.confidence_score * 100)}%</span>
                      ) : null}
                    </div>
                    <strong>{item.agent_name}</strong>
                    <p>{item.prompt_version ?? "proposal-assessment-v1"} · {item.model_name ?? "workflow-read-model"}</p>
                    <div className="muted-row">
                      <span>{item.started_at}</span>
                      <span>{item.output_ref ?? "n/a"}</span>
                    </div>
                  </article>
                ))}
              </div>
            </Panel>
          ) : null}
          <Panel title="Jurisdiction Applicability">
            <div className="stack-list">
              {workspaceData.jurisdiction_applicability.map((item) => (
                <article key={item.jurisdiction} className="list-card">
                  <div className="list-card__title-row">
                    <StatusChip tone="info">{item.jurisdiction}</StatusChip>
                    <StatusChip tone="neutral">{item.precedence}</StatusChip>
                  </div>
                  <strong>{item.applicability}</strong>
                  <p>{item.rationale}</p>
                </article>
              ))}
            </div>
          </Panel>
          {workspaceData.center_column.map((group) => (
            <Panel key={group.title} title={group.title}>
              <ul className="bullet-list">
                {group.items.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </Panel>
          ))}
          <Panel title="Document Generation Agent Output">
            <div className="section-stack">
              {workspaceData.generated_documents.map((item) => (
                <section key={item.artifact_id} className="info-block compact">
                  <div className="list-card__title-row">
                    <h4>{item.title}</h4>
                    <StatusChip tone="warning">{item.draft_label}</StatusChip>
                  </div>
                  <p>{item.body}</p>
                  <div className="muted-row">
                    <span>{item.artifact_type}</span>
                    <span>{item.citations.length} citations</span>
                  </div>
                </section>
              ))}
            </div>
          </Panel>
          {workspaceData.footer_actions.length ? (
            <>
              <div className="action-row sticky-actions">
                {workspaceData.footer_actions.map((action, index) => (
                  <button
                    key={action}
                    className={index === 1 ? "primary-button" : "ghost-button"}
                    onClick={() => submitAction(action)}
                    disabled={isPending}
                    type="button"
                  >
                    {formatCaseActionLabel(action)}
                  </button>
                ))}
              </div>
              <Panel title="Reviewer Response">
                <div className="section-stack">
                  <textarea value={comment} onChange={(event) => setComment(event.target.value)} rows={5} />
                  {message ? <div className="status-message">{message}</div> : null}
                </div>
              </Panel>
            </>
          ) : (
            <Panel title="Approval Outcome">
              <div className="section-stack">
                <section className="info-block compact">
                  <h4>System Decision</h4>
                  <p>
                    This case does not require reviewer action. The workflow generated the compliance memo, checklist,
                    and advisor summary automatically.
                  </p>
                </section>
                {message ? <div className="status-message">{message}</div> : null}
              </div>
            </Panel>
          )}
        </div>
        <div className="workspace-grid__right">
          {workspaceData.right_column.map((group) => (
            <Panel key={group.title} title={group.title}>
              <ul className="bullet-list">
                {group.items.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </Panel>
          ))}
          <Panel title="Live Reasoning and Interrupt Panel">
            <div className="section-stack">
              <section className="interrupt-card">
                <div className="list-card__title-row">
                  <StatusChip tone={statusTone(agUiSession.data.status === "awaiting_reviewer" ? "paused" : "running")}>{sessionStatus}</StatusChip>
                  <span className="mono">thread / {agUiSession.data.session_id}</span>
                </div>
                <strong>{formatStageLabel(workflow.data.current_stage)}</strong>
                <p>
                  Reviewer replies should resume this same session rather than creating a detached follow-up task. Current
                  transport remains AG-UI live with REST fallback available.
                </p>
                {workflow.data.pending_checkpoint_id ? (
                  <p>
                    Resume state is anchored on {formatCheckpointLabel(workflow.data.pending_checkpoint_id)} and will continue from
                    {workflow.data.latest_request_id ? ` request ${workflow.data.latest_request_id}` : " the latest pending request"}.
                  </p>
                ) : null}
              </section>
              <div className="progress-bar">
                <div className="progress-bar__fill" style={{ width: `${workflow.data.percent_complete}%` }} />
              </div>
              <div className="muted-row">
                <span>{workflow.data.current_stage}</span>
                <span>{workflow.data.percent_complete}%</span>
              </div>
              <LiveEventList items={liveEvents} compact />
            </div>
          </Panel>
          {workspaceData.assessment_findings.length ? (
            <Panel title="Assessment Findings">
              <div className="stack-list">
                {workspaceData.assessment_findings.map((item) => (
                  <article key={item.finding_id} className="list-card">
                    <div className="list-card__title-row">
                      <StatusChip tone={item.severity === "high" ? "danger" : item.severity === "medium" || item.severity === "warning" ? "warning" : "info"}>
                        {item.severity}
                      </StatusChip>
                      <span>{item.source_agent}</span>
                    </div>
                    <strong>{item.summary}</strong>
                    <p>{item.rationale}</p>
                  </article>
                ))}
              </div>
            </Panel>
          ) : null}
          <Panel title="Missing Evidence and Grounded Citations" action={<div className="action-row"><button className="ghost-button" onClick={() => navigate(`/audit/case/${workspaceData.case.id}`)} type="button">View Evidence</button><button className="ghost-button" onClick={() => navigate(`/audit/case/${workspaceData.case.id}`)} type="button">Open Audit Trace</button></div>}>
            <div className="section-stack">
              <section className="info-block compact">
                <h4>Missing Evidence</h4>
                <ul className="bullet-list">
                  {workspaceData.missing_evidence.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </section>
              <section className="info-block compact">
                <h4>Evidence Package</h4>
                <ul className="bullet-list">
                  {workspaceData.evidence_package.map((item) => (
                    <li key={item.evidence_id}>
                      {item.title} · {item.evidence_type} · {item.status}
                    </li>
                  ))}
                </ul>
              </section>
              <section className="info-block compact">
                <h4>Retrieval Traces</h4>
                <ul className="bullet-list">
                  {workspaceData.retrieval_traces.map((trace) => (
                    <li key={trace.trace_id}>
                      {trace.knowledge_base} · {trace.query}
                    </li>
                  ))}
                </ul>
              </section>
              <section className="info-block compact">
                <h4>Grounded Citations</h4>
                <ul className="bullet-list">
                  {workspaceData.grounded_citations.map((item) => (
                    <li key={item.id}>
                      {item.id} · {item.title}
                    </li>
                  ))}
                </ul>
              </section>
              {workspaceData.review_interrupt ? (
                <section className="info-block compact">
                  <h4>Escalation Interrupt</h4>
                  <p>
                    {workspaceData.review_interrupt.status} · {workspaceData.review_interrupt.message}
                  </p>
                </section>
              ) : null}
            </div>
          </Panel>
        </div>
      </section>
    </>
  );
}

function RuleReviewPage() {
  const navigate = useNavigate();
  const { ruleId = "cr_sfc_circulars_001" } = useParams();
  const [refreshKey, setRefreshKey] = useState(0);
  const list = useApiResource<CandidateRuleListItem[]>("/api/reviews/candidate-rules");
  const detail = useApiResource<CandidateRuleReviewPayload>(`/api/reviews/candidate-rules/${ruleId}?refresh=${refreshKey}`);
  const workflow = useApiResource<WorkflowSummary>(
    detail.data ? `/api/workflows/${detail.data.rule.workflow_run_id}?refresh=${refreshKey}` : "/api/workflows/wrk_w2_sfc_20260503",
  );
  const agUiSession = useApiResource<AgUiSession>(
    detail.data ? `/api/ag-ui/sessions/${detail.data.live_session_id}?refresh=${refreshKey}` : "/api/ag-ui/sessions/sess_w2_sfc_20260503",
  );
  const [comment, setComment] = useState("Validated against source citation and transition window remains under review.");
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  if (list.error || detail.error || workflow.error || agUiSession.error) {
    return <ErrorState message={list.error ?? detail.error ?? workflow.error ?? agUiSession.error ?? "Unknown error"} />;
  }

  if (!list.data || !detail.data || !workflow.data || !agUiSession.data) {
    return <LoadingState />;
  }

  const liveEvents = buildAgUiEvents(agUiSession.data);

  const submitDecision = (decision: string) => {
    startTransition(() => {
      apiPost<{ status: string; decided_at: string }>(`/api/reviews/candidate-rules/${ruleId}/decision`, {
        decision,
        comment,
      })
        .then((response) => {
          setMessage(`${decision} recorded at ${response.decided_at}`);
          setRefreshKey((value) => value + 1);
        })
        .catch((err: Error) => setMessage(err.message));
    });
  };

  return (
    <>
      <PageHeader
        className="page-header--detail"
        title="Candidate Rule Review"
        subtitle={detail.data.rule.title}
        actions={
          <div className="chip-row">
            <StatusChip tone="info">{agUiSession.data.transport}</StatusChip>
            <StatusChip tone="info">{detail.data.rule.review_queue}</StatusChip>
            <StatusChip tone={detail.data.rule.severity === "high" ? "warning" : "danger"}>
              {detail.data.rule.severity}
            </StatusChip>
            <StatusChip tone="success">Effective {detail.data.rule.effective_date}</StatusChip>
            <StatusChip tone="neutral">Confidence {Math.round(detail.data.rule.confidence * 100)}%</StatusChip>
          </div>
        }
      />

      <section className="review-layout">
        <Panel title="Decision Panel">
          <div className="section-stack">
            <section className="interrupt-card">
              <div className="list-card__title-row">
                <StatusChip tone={statusTone(agUiSession.data.status === "awaiting_reviewer" ? "paused" : "running")}>
                  {agUiSession.data.status === "awaiting_reviewer" ? "Awaiting decision" : "Live review thread"}
                </StatusChip>
                <span className="mono">thread / {agUiSession.data.session_id}</span>
              </div>
              <strong>Approval interrupt is bound to the current reviewer session</strong>
              <p>
                Approve, reject, or request revision should resolve the current interrupt and resume the same workflow
                thread. If live transport degrades, the review stays available through the REST decision API.
              </p>
            </section>
            <div className="info-block compact">
              <h4>Review Queue</h4>
              <p>{detail.data.rule.review_queue}</p>
            </div>
            {detail.data.interrupt ? (
              <div className="info-block compact">
                <h4>Interrupt Status</h4>
                <p>
                  {detail.data.interrupt.status} · {detail.data.interrupt.message}
                </p>
              </div>
            ) : null}
            <div className="info-block compact">
              <h4>Reviewer Notes</h4>
              <textarea value={comment} onChange={(event) => setComment(event.target.value)} rows={6} />
            </div>
            <div className="info-block compact">
              <h4>Approval Policy Checks</h4>
              <ul className="bullet-list">
                {detail.data.policy_checks.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
            {detail.data.conflict_flags.length ? (
              <div className="info-block compact">
                <h4>Conflict Flags</h4>
                <ul className="bullet-list">
                  {detail.data.conflict_flags.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}
            <div className="decision-grid">
              {detail.data.available_decisions.map((decision) => (
                <button
                  key={decision}
                  className={decision === "approve" ? "primary-button" : "ghost-button"}
                  onClick={() => submitDecision(decision)}
                  disabled={isPending}
                >
                  {decision.replaceAll("_", " ")}
                </button>
              ))}
            </div>
            {message ? <div className="status-message">{message}</div> : null}
          </div>
        </Panel>

        <Panel title="Source Text and Citations" action={<div className="action-row"><button className="ghost-button" onClick={() => navigate(`/audit/candidate-rule/${ruleId}`)} type="button">View Evidence</button><button className="ghost-button" onClick={() => navigate(`/audit/candidate-rule/${ruleId}`)} type="button">Open Audit Trace</button></div>}>
          <div className="section-stack">
            {detail.data.source_citations.map((citation) => (
              <section key={citation.id} className="evidence-card">
                <div className="mono">{citation.id}</div>
                <p>{citation.body}</p>
              </section>
            ))}
            <section className="info-block compact">
              <h4>Retrieval Evidence</h4>
              <ul className="bullet-list">
                {detail.data.retrieval_evidence.map((trace) => (
                  <li key={trace.trace_id}>
                    {trace.knowledge_base} · {trace.query}
                  </li>
                ))}
              </ul>
            </section>
            {detail.data.translation_artifacts.length ? (
              <section className="info-block compact">
                <h4>Translation Artifacts</h4>
                <ul className="bullet-list">
                  {detail.data.translation_artifacts.map((artifact) => (
                    <li key={artifact.artifact_id}>
                      {artifact.source_language} to {artifact.target_language} · {Math.round(artifact.confidence * 100)}%
                    </li>
                  ))}
                </ul>
              </section>
            ) : null}
          </div>
        </Panel>

        <div className="review-layout__right">
          <Panel title="Live Tool and Agent Activity">
            <LiveEventList items={liveEvents} compact />
          </Panel>
          <Panel title="Agent Rationale">
            <div className="section-stack">
              {detail.data.agent_rationale.map((item) => (
                <section key={item.title} className="info-block compact">
                  <h4>{item.title}</h4>
                  <p>{item.body}</p>
                </section>
              ))}
            </div>
          </Panel>
          <Panel title="AI Extraction and Normalized Rule Logic">
            <ul className="bullet-list">
              {detail.data.normalized_logic.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </Panel>
          <Panel title="Version Comparison">
            <table className="dense-table">
              <thead>
                <tr>
                  <th>Dimension</th>
                  <th>Value</th>
                </tr>
              </thead>
              <tbody>
                {detail.data.version_comparison.map((row) => (
                  <tr key={`${row.dimension}-${row.value}`}>
                    <td>{row.dimension}</td>
                    <td>{row.value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
          <Panel title="Decision History" action={<button className="ghost-button" onClick={() => navigate(`/audit/candidate-rule/${ruleId}`)} type="button">View Decision Trail</button>}>
            <div className="stack-list">
              {detail.data.decision_history.length ? (
                detail.data.decision_history.map((entry) => (
                  <article key={`${entry.decision}-${entry.decided_at}`} className="list-card">
                    <strong>{entry.decision.replaceAll("_", " ")}</strong>
                    <div className="muted-row">
                      <span>{entry.actor}</span>
                      <span>{entry.decided_at}</span>
                    </div>
                    <p>{entry.comment}</p>
                  </article>
                ))
              ) : (
                <article className="list-card">
                  <strong>No reviewer decision yet</strong>
                  <p>The approval interrupt is still open on the live AG-UI thread.</p>
                </article>
              )}
            </div>
          </Panel>
          <Panel title="Candidate Backlog">
            <div className="stack-list">
              {list.data.map((rule) => (
                <article key={rule.id} className={`list-card ${rule.id === ruleId ? "list-card--selected" : ""}`}>
                  <strong>{rule.title}</strong>
                  <div className="muted-row">
                    <span>{rule.jurisdiction}</span>
                    <span>{rule.status}</span>
                  </div>
                  <p>{rule.retrieval_trace_count} retrieval traces · {Math.round(rule.confidence * 100)}% confidence</p>
                </article>
              ))}
            </div>
          </Panel>
        </div>
      </section>
    </>
  );
}

function ImpactPage() {
  const navigate = useNavigate();
  const [refreshKey, setRefreshKey] = useState(0);
  const summary = useApiResource<ImpactPayload>(`/api/impact/summary?refresh=${refreshKey}`);
  const sessionId = summary.data?.live_session_id || "sess_w4_rv_seed_hk_disclosure_20260505";
  const agUiSession = useApiResource<AgUiSession>(
    `/api/ag-ui/sessions/${sessionId}?refresh=${refreshKey}`,
  );
  const [selectedAlertId, setSelectedAlertId] = useState("");
  const [owner, setOwner] = useState("Regional compliance lead");
  const [comment, setComment] = useState("Ownership and remediation state updated from the impact workbench.");
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  useEffect(() => {
    if (summary.data?.alert_feed.length) {
      const nextAlert = summary.data.alert_feed[0];
      setSelectedAlertId((current) => current || nextAlert.alert_id);
      setOwner(nextAlert.owner);
    }
  }, [summary.data]);

  if (summary.error) {
    return <ErrorState message={summary.error} />;
  }
  if (!summary.data) {
    return <LoadingState />;
  }

  const data = summary.data;
  const selectedAlert = data.alert_feed.find((item) => item.alert_id === selectedAlertId) ?? data.alert_feed[0];
  const liveEvents = agUiSession.data ? buildAgUiEvents(agUiSession.data) : [];
  const impactMetrics = [
    { title: "Open Alerts", value: data.alert_feed.length, delta: "Active alert feed", tone: "info", onClick: () => navigate("/impact") },
    { title: "Critical Alerts", value: data.alert_feed.filter((item) => item.severity === "critical").length, delta: "Immediate review", tone: "danger", onClick: () => navigate("/impact") },
    { title: "Unassigned Alerts", value: data.alert_feed.filter((item) => item.owner.toLowerCase().includes("unassigned") || item.owner.toLowerCase().includes("tbd")).length, delta: "Needs assignment", tone: "warning", onClick: () => navigate("/impact") },
    { title: "Overdue Remediation", value: data.remediation_items.filter((item) => item.status !== "Closed").length, delta: "Open backlog", tone: "warning", onClick: () => navigate("/impact") },
    { title: "Impacted Cases", value: data.impacted_cases.length, delta: "Open Case Operations", tone: "danger", onClick: () => navigate("/cases") },
    { title: "Impacted Portfolios", value: data.impacted_portfolios.length, delta: "Exposure review", tone: "primary", onClick: () => navigate("/impact") },
  ] as const;

  const submitAlertAction = (action: "acknowledge" | "assign_owner" | "close") => {
    if (!selectedAlert) return;
    startTransition(() => {
      apiPost<{ status: string; owner: string; acted_at: string }>(`/api/impact/alerts/${selectedAlert.alert_id}/decision`, {
        action,
        owner,
        comment,
      })
        .then((response) => {
          setMessage(`${action} recorded at ${response.acted_at}`);
          setRefreshKey((value) => value + 1);
        })
        .catch((err: Error) => setMessage(err.message));
    });
  };

  const rerunImpact = () => {
    if (!selectedAlert) return;
    startTransition(() => {
      apiPost(`/api/workflows/portfolio-impact`, {
        rule_version_id: selectedAlert.rule_version_id,
        force: true,
      })
        .then(() => {
          setMessage(`Impact workflow rerun for ${selectedAlert.rule_version_id}`);
          setRefreshKey((value) => value + 1);
        })
        .catch((err: Error) => setMessage(err.message));
    });
  };

  return (
    <>
      <PageHeader
        title="Impact Management"
        subtitle="Track operational impact, assign ownership, and close remediation actions"
        actions={
          <>
            <button className="ghost-button" onClick={rerunImpact} type="button">
              Re-run Impact
            </button>
            <button className="ghost-button" onClick={() => selectedAlert ? navigate(`/audit/impact-alert/${selectedAlert.alert_id}`) : navigate("/audit")} type="button">
              Open Audit Trace
            </button>
            <button className="primary-button" onClick={() => submitAlertAction("acknowledge")} type="button" disabled={isPending || !selectedAlert}>
              Acknowledge Alert
            </button>
          </>
        }
      />
      <section className="metric-grid impact-metrics">
        {impactMetrics.map((metric) => (
          <MetricTile key={metric.title} {...metric} />
        ))}
      </section>
      <section className="two-column-layout">
        <Panel title="Alert Feed" action={<button className="ghost-button" onClick={() => navigate("/audit")} type="button">Open Audit Trace</button>}>
          <div className="section-stack">
            <div className="stack-list">
              {data.alert_feed.map((alert) => (
                <button
                  key={alert.alert_id}
                  className={`update-card ${selectedAlert?.alert_id === alert.alert_id ? "selected" : ""}`}
                  onClick={() => {
                    setSelectedAlertId(alert.alert_id);
                    setOwner(alert.owner);
                  }}
                  type="button"
                >
                  <div className="muted-row">
                    <span>{alert.jurisdiction} / {alert.domain}</span>
                    <span>{alert.impacted_entities} entities</span>
                  </div>
                  <strong>{alert.title}</strong>
                  <div className="muted-row">
                    <span>{alert.status} · owner {alert.owner}</span>
                    <span>{alert.due_date}</span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </Panel>
        <Panel title="Alert Workspace" action={<div className="action-row"><button className="ghost-button" type="button">Open Alert</button><button className="ghost-button" onClick={() => submitAlertAction("assign_owner")} type="button" disabled={isPending || !selectedAlert}>Assign Owner</button><button className="ghost-button" onClick={() => selectedAlert ? navigate(`/audit/impact-alert/${selectedAlert.alert_id}`) : navigate("/audit")} type="button">Open Audit Trace</button></div>}>
          <div className="section-stack">
            {selectedAlert ? (
              <>
                <section className="interrupt-card">
                  <div className="list-card__title-row">
                    <StatusChip tone={selectedAlert.severity === "critical" ? "danger" : "warning"}>{selectedAlert.severity}</StatusChip>
                    <span className="mono">{selectedAlert.rule_version_id}</span>
                  </div>
                  <strong>{selectedAlert.title}</strong>
                  <p>{selectedAlert.summary}</p>
                </section>
                <div className="info-block compact">
                  <h4>Owner</h4>
                  <input value={owner} onChange={(event) => setOwner(event.target.value)} />
                </div>
                <div className="info-block compact">
                  <h4>Action Comment</h4>
                  <textarea value={comment} onChange={(event) => setComment(event.target.value)} rows={4} />
                </div>
                <div className="decision-grid">
                  <button className="ghost-button" onClick={() => submitAlertAction("assign_owner")} type="button" disabled={isPending}>Assign Owner</button>
                  <button className="ghost-button" onClick={() => submitAlertAction("acknowledge")} type="button" disabled={isPending}>Acknowledge</button>
                  <button className="primary-button" onClick={() => submitAlertAction("close")} type="button" disabled={isPending}>Close Alert</button>
                </div>
              </>
            ) : null}
            {message ? <div className="status-message">{message}</div> : null}
          </div>
        </Panel>
      </section>

      <section className="two-column-layout bottom-grid">
        <Panel title="Impact Analysis" action={<div className="action-row"><button className="ghost-button" onClick={() => navigate("/impact")} type="button">View Impact Scope</button><button className="ghost-button" onClick={() => navigate("/cases")} type="button">Open Cases</button><button className="ghost-button" type="button">View Trend</button></div>}>
          <div className="section-stack">
            <table className="dense-table">
              <thead>
                <tr>
                  <th>Case</th>
                  <th>Reason</th>
                  <th>Severity</th>
                  <th>Owner</th>
                </tr>
              </thead>
              <tbody>
                {data.impacted_cases.slice(0, 5).map((item) => (
                  <tr key={item.case_id}>
                    <td className="mono">{item.case_id}</td>
                    <td>{item.reason}</td>
                    <td><StatusChip tone={item.severity === "critical" ? "danger" : item.severity === "high" ? "warning" : "info"}>{item.severity}</StatusChip></td>
                    <td>{item.owner}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <table className="dense-table">
              <thead>
                <tr>
                  <th>Portfolio</th>
                  <th>Jurisdiction</th>
                  <th>Severity</th>
                  <th>Exposure</th>
                </tr>
              </thead>
              <tbody>
                {data.impacted_portfolios.slice(0, 5).map((item) => (
                  <tr key={item.portfolio_id}>
                    <td>{item.portfolio_name}</td>
                    <td>{item.jurisdiction}</td>
                    <td><StatusChip tone={item.severity === "critical" ? "danger" : item.severity === "high" ? "warning" : "info"}>{item.severity}</StatusChip></td>
                    <td>{item.exposure_amount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="bar-stack">
              {data.geographic_exposure.map((bar) => (
                <div key={bar.label} className="bar-stack__row">
                  <span>{bar.label}</span>
                  <div className="bar-track">
                    <div className={`bar-fill tone-${bar.tone}`} style={{ width: `${bar.value}%` }} />
                  </div>
                  <strong>{bar.value}</strong>
                </div>
              ))}
            </div>
            <div className="trend-chart">
              {data.severity_trend.map((point) => (
                <div key={point.day} className="trend-chart__group">
                  <div className="trend-chart__bars">
                    <span className="trend-bar trend-bar--warning" style={{ height: `${point.high * 10}px` }} />
                    <span className="trend-bar trend-bar--danger" style={{ height: `${point.critical * 10}px` }} />
                  </div>
                  <span>{point.day}</span>
                </div>
              ))}
            </div>
          </div>
        </Panel>

        <Panel title="Remediation, Notifications, and Ownership" action={<div className="action-row"><button className="ghost-button" type="button">Review Remediation</button><button className="ghost-button" type="button">Resend Notification</button><button className="ghost-button" type="button">View Ownership Trail</button></div>}>
          <div className="section-stack">
            <div className="stack-list">
              {data.remediation_items.slice(0, 5).map((item) => (
                <article key={item.task_id} className="list-card">
                  <strong>{item.title}</strong>
                  <div className="muted-row">
                    <span>Owner {item.owner}</span>
                    <span>{item.due_date}</span>
                  </div>
                  <StatusChip tone={item.status === "Closed" ? "success" : item.status === "Open" ? "warning" : "info"}>{item.status}</StatusChip>
                </article>
              ))}
            </div>
            <section className="info-block compact">
              <h4>Live Impact Thread</h4>
              {liveEvents.length ? <LiveEventList items={liveEvents} compact /> : <p>{agUiSession.error ?? "Live session feed is still syncing."}</p>}
            </section>
            <section className="info-block compact">
              <h4>Notification Delivery</h4>
              <ul className="bullet-list">
                {data.notifications.slice(0, 4).map((item) => (
                  <li key={item.notification_id}>{item.channel} to {item.recipient} · {item.status}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Ownership History</h4>
              <ul className="bullet-list">
                {data.alert_feed.slice(0, 4).map((item) => (
                  <li key={item.alert_id}>{item.title} · owner {item.owner} · {item.status}</li>
                ))}
              </ul>
            </section>
          </div>
        </Panel>
      </section>

      <section className="two-column-layout bottom-grid">
        <Panel title="Severity Trend and Taxonomy">
          <div className="section-stack">
            {data.severity_taxonomy.map((item) => (
              <section key={item.title} className="info-block compact">
                <h4>{item.title}</h4>
                <p>{item.body}</p>
              </section>
            ))}
          </div>
        </Panel>

        <Panel title="Trace and Fast-Path Domains" action={<button className="ghost-button" onClick={() => navigate("/audit")} type="button">Open Audit Trace</button>}>
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Retrieval Traces</h4>
              <ul className="bullet-list">
                {data.retrieval_traces.slice(0, 4).map((item) => (
                  <li key={item.trace_id}>{item.knowledge_base} · {item.query}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Fast-Path Domains</h4>
              <ul className="bullet-list">
                {data.fast_path_domains.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
          </div>
        </Panel>
      </section>
    </>
  );
}

function AdminPage() {
  const [refreshKey, setRefreshKey] = useState(0);
  const dashboard = useApiResource<PilotReadinessPayload>(`/api/admin/pilot-readiness?refresh=${refreshKey}`);
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  if (dashboard.error) {
    return <ErrorState message={dashboard.error} />;
  }
  if (!dashboard.data) {
    return <LoadingState />;
  }

  const data = dashboard.data;
  const governanceMetrics = [
    { title: "Workflow Health", value: data.workflow_health.filter((item) => item.stuck_runs === 0 && item.retrying_runs === 0).length, delta: "Healthy workflows", tone: "success", onClick: () => window.location.assign("/admin") },
    { title: "Rollback Readiness", value: data.rollback_status.rollback_ready ? 1 : 0, delta: data.rollback_status.live_transport, tone: data.rollback_status.rollback_ready ? "success" : "warning", onClick: () => window.location.assign("/admin") },
    { title: "Fallback Incidents", value: data.retrieval_health.last_fallback_drill_at ? 1 : 0, delta: data.retrieval_health.last_fallback_result ?? "No recent drill", tone: "warning", onClick: () => window.location.assign("/admin") },
    { title: "Feature Flags Changed", value: data.feature_flags.length, delta: "Operational controls", tone: "info", onClick: () => window.location.assign("/admin") },
    { title: "Regional Boundary Exceptions", value: data.regional_boundaries.filter((item) => item.residency_status.toLowerCase() !== "resident" && item.residency_status.toLowerCase() !== "compliant").length, delta: "Boundary review", tone: "warning", onClick: () => window.location.assign("/admin") },
    { title: "SLA Alarms", value: data.sla_alarms.length, delta: "Operational alerts", tone: "danger", onClick: () => window.location.assign("/admin") },
  ] as const;

  const toggleFlag = (flag: FeatureFlagSummary) => {
    startTransition(() => {
      apiPost<FeatureFlagUpdateResponse>(`/api/admin/feature-flags/${flag.flag_key}`, {
        enabled: !flag.enabled,
      })
        .then((response) => {
          setMessage(`${response.flag_key} ${response.enabled ? "enabled" : "disabled"} at ${response.updated_at}`);
          setRefreshKey((value) => value + 1);
        })
        .catch((err: Error) => setMessage(err.message));
    });
  };

  const rehearseFallback = () => {
    startTransition(() => {
      apiPost<FallbackDrillResponse>("/api/admin/drills/fallback-search", {
        source_id: "sfc-circulars",
      })
        .then((response) => {
          setMessage(`Fallback drill used ${response.retrieval_modes.join(", ")} for ${response.source_id} at ${response.rehearsed_at}`);
          setRefreshKey((value) => value + 1);
        })
        .catch((err: Error) => setMessage(err.message));
    });
  };

  const rehearseRollback = () => {
    startTransition(() => {
      apiPost<AgUiRollbackResponse>("/api/admin/drills/ag-ui-rollback", {})
        .then((response) => {
          setMessage(`AG-UI rollback rehearsal moved ${response.session_id} from ${response.transport_before} to ${response.transport_after}.`);
          setRefreshKey((value) => value + 1);
        })
        .catch((err: Error) => setMessage(err.message));
    });
  };

  return (
    <>
      <PageHeader
        title="Governance"
        subtitle="Control operational guardrails, regional boundaries, workflow resilience, and governance settings"
        eyebrow={`Viewer ${data.viewer.display_name} · ${data.viewer.auth_mode}`}
        actions={
          <>
            <button className="ghost-button" onClick={rehearseFallback} type="button" disabled={isPending}>
              Run Fallback Drill
            </button>
            <button className="ghost-button" onClick={() => window.location.assign("/audit")} type="button">Open Audit Trace</button>
            <button className="primary-button" onClick={rehearseRollback} type="button" disabled={isPending}>
              Rehearse Rollback
            </button>
          </>
        }
      />
      <section className="metric-grid">
        {governanceMetrics.map((metric) => (
          <MetricTile key={metric.title} {...metric} />
        ))}
      </section>
      {message ? <div className="status-message">{message}</div> : null}

      <section className="two-column-layout">
        <Panel title="Platform Control Status" action={<div className="action-row"><button className="ghost-button" onClick={rehearseRollback} type="button" disabled={isPending}>View Controls</button><button className="ghost-button" type="button">Open Reliability</button></div>}>
          <div className="section-stack">
            <section className="interrupt-card">
              <div className="list-card__title-row">
                <StatusChip tone="info">{data.viewer.region}</StatusChip>
                <StatusChip tone="success">{data.viewer.auth_mode}</StatusChip>
              </div>
              <strong>{data.viewer.display_name}</strong>
              <p>{data.viewer.roles.join(", ")} · jurisdictions {data.viewer.jurisdictions.join(", ")}</p>
            </section>
            <div className="stack-list">
              {data.regional_boundaries.map((boundary) => (
                <article key={boundary.boundary_id} className="list-card">
                  <div className="list-card__title-row">
                    <StatusChip tone="success">{boundary.residency_status}</StatusChip>
                    <span className="mono">{boundary.region}</span>
                  </div>
                  <strong>{boundary.knowledge_base}</strong>
                  <p>{boundary.data_classification} · {boundary.cross_region_policy}</p>
                  <div className="muted-row">
                    <span>{boundary.storage_account}</span>
                    <span>{boundary.boundary_id}</span>
                  </div>
                </article>
              ))}
            </div>
            <table className="dense-table">
              <thead>
                <tr>
                  <th>Workflow</th>
                  <th>Healthy</th>
                  <th>Retrying</th>
                  <th>Stuck</th>
                  <th>Replay</th>
                </tr>
              </thead>
              <tbody>
                {data.workflow_health.map((item) => (
                  <tr key={item.workflow_name}>
                    <td>{item.workflow_name}</td>
                    <td>{item.healthy_runs}</td>
                    <td>{item.retrying_runs}</td>
                    <td>{item.stuck_runs}</td>
                    <td>{item.replay_ready ? "ready" : "blocked"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel title="Control Actions" action={<div className="action-row"><button className="ghost-button" onClick={rehearseRollback} type="button" disabled={isPending}>Rehearse Rollback</button><button className="ghost-button" onClick={rehearseFallback} type="button" disabled={isPending}>Run Drill</button></div>}>
          <div className="section-stack">
            <section className="interrupt-card">
              <div className="list-card__title-row">
                <StatusChip tone={data.retrieval_health.foundry_mode === "available" ? "success" : "warning"}>
                  {data.retrieval_health.foundry_mode}
                </StatusChip>
                <StatusChip tone={data.rollback_status.rollback_ready ? "success" : "warning"}>
                  {data.rollback_status.live_transport}
                </StatusChip>
              </div>
              <strong>{data.retrieval_health.identity_propagation}</strong>
              <p>
                Guardrails: {data.retrieval_health.permission_guardrails.join(", ")}
                <br />
                Fallback: {data.rollback_status.fallback_mode}
              </p>
            </section>
            <table className="dense-table">
              <thead>
                <tr>
                  <th>Partition</th>
                  <th>Status</th>
                  <th>Identity</th>
                  <th>Fallback</th>
                </tr>
              </thead>
              <tbody>
                {data.retrieval_health.partitions.map((partition) => (
                  <tr key={partition.knowledge_base_id}>
                    <td>{partition.knowledge_base_id}</td>
                    <td>{partition.status}</td>
                    <td>{partition.identity_mode}</td>
                    <td>{partition.fallback_mode}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <section className="info-block compact">
              <h4>Rollback Status</h4>
              <p>
                {data.rollback_status.notes}
                <br />
                Rehearsed at {data.rollback_status.rehearsed_at ?? "not yet rehearsed"}.
              </p>
            </section>
            <div className="stack-list">
              {data.feature_flags.slice(0, 5).map((flag) => (
                <article key={flag.flag_key} className="list-card">
                  <div className="list-card__title-row">
                    <StatusChip tone={flag.enabled ? "success" : "warning"}>{flag.enabled ? "enabled" : "disabled"}</StatusChip>
                    <span>{flag.category}</span>
                  </div>
                  <strong>{flag.flag_key}</strong>
                  <p>{flag.description}</p>
                  <div className="muted-row">
                    <span>updated {flag.updated_at}</span>
                    <button className="ghost-button" onClick={() => toggleFlag(flag)} type="button" disabled={isPending}>{flag.enabled ? "Disable" : "Enable"}</button>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </Panel>
      </section>

      <section className="two-column-layout bottom-grid">
        <Panel title="Model and Control Governance" action={<div className="action-row"><button className="ghost-button" type="button">Review Model Controls</button><button className="ghost-button" onClick={() => window.location.assign("/audit")} type="button">Open Change Log</button></div>}>
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Model Governance</h4>
              <ul className="bullet-list">
                {data.model_governance.map((item) => (
                  <li key={item.title}>{item.title}: {item.body}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Pilot Runbooks</h4>
              <ul className="bullet-list">
                {data.pilot_runbooks.map((item) => (
                  <li key={item.title}>{item.title}: {item.body}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Source Health</h4>
              <ul className="bullet-list">
                {data.source_health.map((row) => (
                  <li key={row.jurisdiction}>{row.jurisdiction}: {row.status} · {row.freshness}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Compatibility Matrix</h4>
              <ul className="bullet-list">
                {data.ag_ui_compatibility.map((item) => (
                  <li key={item.component}>{item.component}: {item.status} · {item.pinned_version}</li>
                ))}
              </ul>
            </section>
          </div>
        </Panel>

        <Panel title="Recent Control Events" action={<button className="ghost-button" onClick={() => window.location.assign("/audit") } type="button">View Control Events</button>}>
          <div className="section-stack">
            <div className="stack-list">
              {data.sla_alarms.map((alarm) => (
                <article key={alarm.alarm_id} className="list-card">
                  <div className="list-card__title-row">
                    <StatusChip tone={alarm.severity === "critical" ? "danger" : alarm.severity === "high" ? "warning" : "info"}>{alarm.severity}</StatusChip>
                    <span>{alarm.scope}</span>
                  </div>
                  <strong>{alarm.summary}</strong>
                  <div className="muted-row">
                    <span>{alarm.owner}</span>
                    <span>{alarm.due_by}</span>
                  </div>
                </article>
              ))}
            </div>
            <section className="info-block compact">
              <h4>Permission Overrides</h4>
              <ul className="bullet-list">
                <li>{data.viewer.display_name} · {data.viewer.auth_mode} · jurisdictions {data.viewer.jurisdictions.join(", ")}</li>
                <li>{data.retrieval_health.permission_guardrails.join(" · ")}</li>
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Rollback / Fallback History</h4>
              <ul className="bullet-list">
                <li>Rollback rehearsal: {data.rollback_status.rehearsed_at ?? "not yet rehearsed"}</li>
                <li>Fallback drill: {data.retrieval_health.last_fallback_drill_at ?? "not yet rehearsed"}</li>
              </ul>
            </section>
          </div>
        </Panel>
      </section>
    </>
  );
}

function AuditTraceCenterPage() {
  const navigate = useNavigate();
  const { data, error } = useApiResource<AuditPayload>("/api/audit/entities/candidate-rule/cr_sfc_circulars_001");
  const alarms = useApiResource<SlaAlarmSummary[]>("/api/admin/alarms");

  if (error) return <ErrorState message={error} />;
  if (alarms.error) return <ErrorState message={alarms.error} />;
  if (!data) return <LoadingState />;
  if (!alarms.data) return <LoadingState />;

  const resultMetrics = [
    { title: "Matched Events", value: data.timeline.length, delta: "Across current investigation", tone: "info" },
    { title: "Related Rule Versions", value: data.related_rule_versions.length, delta: "Linked objects", tone: "warning" },
    { title: "Evidence Items", value: data.evidence_uris.length, delta: "Export-ready references", tone: "success" },
    { title: "Human Decisions", value: data.timeline.filter((item) => item.actor !== "system").length, delta: "Reviewer and owner actions", tone: "danger" },
    { title: "Control Changes", value: data.timeline.filter((item) => item.event_type.toLowerCase().includes("workflow") || item.event_type.toLowerCase().includes("api")).length, delta: "System control trail", tone: "neutral" },
  ] as const;
  const savedViews = [
    "Today's Human Overrides",
    "High Risk Approvals",
    "Rollback / Fallback Events",
    "Jurisdiction Boundary Exceptions",
    "Recent Control Changes",
    "Pending Audit Exports",
  ];
  const watchlists = [
    "Critical reviewer overrides",
    "Cross-border case escalations",
    "Fallback and rollback traces",
    "Evidence package export queue",
  ];
  const quickModes = ["By Object", "By Event", "By Actor", "By Journey", "By Exception", "By Control Change"];
  const investigationTabs = ["Timeline", "Lineage", "Evidence", "Decision Trail"];

  return (
    <>
      <PageHeader
        title="Audit / Trace Center"
        subtitle="Investigate cross-object lineage, review evidence, and export audit-ready packages"
        actions={
          <>
            <button className="ghost-button">Saved Views</button>
            <button className="ghost-button">Export Package</button>
            <button className="primary-button">New Investigation</button>
          </>
        }
      />

      <section className="panel trace-toolbar-panel">
        <div className="trace-search-row">
          <input defaultValue="cr_sfc_circulars_001" aria-label="Search current trace" />
          <button className="primary-button" type="button">Run Search</button>
          <button className="ghost-button" type="button">Save View</button>
        </div>
        <div className="filter-bar trace-filter-bar">
          {quickModes.map((mode, index) => (
            <div key={mode} className={`filter-pill ${index === 0 ? "active" : ""}`}>{mode}</div>
          ))}
        </div>
        <div className="filter-bar trace-filter-bar">
          <div className="filter-pill active">Current scope: candidate-rule</div>
          <div className="filter-pill">Jurisdiction: SFC / HKMA</div>
          <div className="filter-pill">Decision outcome: any</div>
          <div className="filter-pill">Time range: 30 days</div>
        </div>
      </section>

      <section className="metric-grid trace-summary-grid">
        {resultMetrics.map((metric) => (
          <MetricTile key={metric.title} {...metric} />
        ))}
      </section>

      <section className="two-column-layout">
        <Panel title="Filters and Investigation Modes">
          <div className="section-stack">
            <div className="filter-bar trace-filter-bar">
              {[
                "Object Type",
                "Object ID",
                "Jurisdiction",
                "Severity",
                "Workflow Type",
                "Decision Outcome",
                "Actor / Role",
                "Time Range",
                "Fallback / Rollback",
                "Model Version",
              ].map((item) => (
                <div key={item} className="filter-pill">{item}</div>
              ))}
            </div>
            <section className="info-block compact">
              <h4>Trace Entry Modes</h4>
              <ul className="bullet-list">
                <li>Object lineage for a candidate rule, case, or alert</li>
                <li>Event review for approvals, exceptions, fallback, and rollback</li>
                <li>Actor investigation for reviewer, owner, or system identity activity</li>
              </ul>
            </section>
          </div>
        </Panel>

        <Panel title="Result Summary" action={<div className="action-row"><button className="ghost-button" onClick={() => navigate(`/audit/${data.entity_type}/${data.entity_id}`)} type="button">Open Investigation</button><button className="ghost-button" type="button">View Decision Trail</button></div>}>
          <div className="section-stack">
            <section className="interrupt-card">
              <div className="list-card__title-row">
                <StatusChip tone="info">{data.entity_type}</StatusChip>
                <span className="mono">{data.entity_id}</span>
              </div>
              <strong>Active investigation anchored on the current audit object</strong>
              <p>Use this summary to branch into timeline, lineage, evidence, or export actions without losing the current context.</p>
            </section>
            <section className="info-block compact">
              <h4>Top Related Objects</h4>
              <ul className="bullet-list">
                {data.related_rule_versions.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Export Actions</h4>
              <div className="action-row">
                <button className="ghost-button" type="button">Export Package</button>
                <button className="ghost-button" type="button">Copy Trace Link</button>
              </div>
            </section>
          </div>
        </Panel>
      </section>

      <section className="two-column-layout bottom-grid">
        <Panel title="Investigation Workspace" action={<div className="filter-bar trace-filter-bar">{investigationTabs.map((item, index) => <div key={item} className={`filter-pill ${index === 0 ? "active" : ""}`}>{item}</div>)}</div>}>
          <div className="section-stack">
            <div className="timeline">
              {data.timeline.map((item) => (
                <article key={item.id} className="timeline-item">
                  <div className="timeline-item__dot" />
                  <div>
                    <strong>{item.event_type}</strong>
                    <p>{item.summary}</p>
                    <div className="muted-row">
                      <span>{item.actor}</span>
                      <span>{item.timestamp}</span>
                    </div>
                  </div>
                </article>
              ))}
            </div>
            <section className="info-block compact">
              <h4>Lineage Graph Focus</h4>
              <p>Source to rule, rule to case, and case to impact actions should remain visible as one investigation chain.</p>
            </section>
            <section className="info-block compact">
              <h4>Evidence Package</h4>
              <ul className="bullet-list">
                {data.evidence_uris.map((item) => (
                  <li key={item} className="mono">{item}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Control Events</h4>
              <ul className="bullet-list">
                {data.timeline.slice(0, 4).map((item) => (
                  <li key={item.id}>{item.event_type} · {item.actor}</li>
                ))}
              </ul>
            </section>
          </div>
        </Panel>

        <Panel title="Saved Views and Watchlists">
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Saved Views</h4>
              <div className="stack-list">
                {savedViews.map((item) => (
                  <article key={item} className="list-card">
                    <strong>{item}</strong>
                    <div className="action-row">
                      <button className="ghost-button" type="button">Open View</button>
                      <button className="ghost-button" type="button">Export Package</button>
                    </div>
                  </article>
                ))}
              </div>
            </section>
            <section className="info-block compact">
              <h4>Watchlists</h4>
              <ul className="bullet-list">
                {watchlists.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Operational Alarm Watchlist</h4>
              <div className="stack-list">
                {alarms.data.slice(0, 4).map((alarm) => (
                  <article key={alarm.alarm_id} className="list-card">
                    <div className="list-card__title-row">
                      <StatusChip tone={alarm.severity === "critical" ? "danger" : alarm.severity === "high" ? "warning" : "info"}>{alarm.severity}</StatusChip>
                      <span>{alarm.scope}</span>
                    </div>
                    <strong>{alarm.summary}</strong>
                    <div className="muted-row">
                      <span>{alarm.owner}</span>
                      <span>{alarm.due_by}</span>
                    </div>
                    <div className="action-row">
                      <button className="ghost-button" onClick={() => navigate(`/audit/ops-alarm/${alarm.alarm_id}`)} type="button">Open Audit Trail</button>
                    </div>
                  </article>
                ))}
              </div>
            </section>
          </div>
        </Panel>
      </section>

      <section className="two-column-layout bottom-grid">
        <Panel title="Investigation Actions">
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Export Preview</h4>
              <ul className="bullet-list">
                <li>Generate regulator pack</li>
                <li>Generate internal audit pack</li>
                <li>Export JSON evidence bundle</li>
              </ul>
            </section>
            <div className="action-row">
              <button className="primary-button" type="button">Generate Regulator Pack</button>
              <button className="ghost-button" type="button">Generate Internal Audit Pack</button>
            </div>
          </div>
        </Panel>
        <Panel title="Investigation Notes">
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Current Focus</h4>
              <ul className="bullet-list">
                <li>Trace current object across regulatory, case, and impact flows</li>
                <li>Compare human decisions with system control changes</li>
                <li>Prepare an export-ready package without losing investigation context</li>
              </ul>
            </section>
            <div className="action-row">
              <button className="ghost-button" type="button">View Evidence</button>
              <button className="ghost-button" type="button">View Timeline</button>
            </div>
          </div>
        </Panel>
      </section>
    </>
  );
}

function AuditPage() {
  const params = useParams();
  const entityType = params.entityType ?? "candidate-rule";
  const entityId = params.entityId ?? "cr_sfc_circulars_001";
  const { data, error } = useApiResource<AuditPayload>(`/api/audit/entities/${entityType}/${entityId}`);
  if (error) return <ErrorState message={error} />;
  if (!data) return <LoadingState />;

  return (
    <>
      <PageHeader className="page-header--detail" title="Audit Result" subtitle={`${entityType} / ${entityId}`} actions={<button className="ghost-button" onClick={() => window.location.assign("/audit")} type="button">Back to Audit / Trace Center</button>} />
      <section className="two-column-layout">
        <Panel title="Timeline">
          <div className="timeline">
            {data.timeline.map((item) => (
              <article key={item.id} className="timeline-item">
                <div className="timeline-item__dot" />
                <div>
                  <strong>{item.event_type}</strong>
                  <p>{item.summary}</p>
                  <div className="muted-row">
                    <span>{item.actor}</span>
                    <span>{item.timestamp}</span>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </Panel>
        <Panel title="Evidence Package">
          <div className="section-stack">
            <section className="info-block compact">
              <h4>Related Rule Versions</h4>
              <ul className="bullet-list">
                {data.related_rule_versions.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
            <section className="info-block compact">
              <h4>Evidence URIs</h4>
              <ul className="bullet-list">
                {data.evidence_uris.map((item) => (
                  <li key={item} className="mono">{item}</li>
                ))}
              </ul>
            </section>
          </div>
        </Panel>
      </section>
    </>
  );
}

function LoginPage({
  error,
  isPending,
  onSubmit,
}: {
  error: string | null;
  isPending: boolean;
  onSubmit: (username: string, password: string) => void;
}) {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit(username, password);
  };

  return (
    <div className="auth-shell">
      <section className="auth-panel">
        <div className="eyebrow">Protected Workspace</div>
        <h1>BankCompliance Login</h1>
        <p>Sign in before accessing regulatory intelligence, case operations, impact management, and governance controls.</p>
        <form className="auth-form" onSubmit={handleSubmit}>
          <label className="form-field">
            <span>Username</span>
            <input
              autoComplete="username"
              onChange={(event) => setUsername(event.target.value)}
              placeholder="admin"
              value={username}
            />
          </label>
          <label className="form-field">
            <span>Password</span>
            <input
              autoComplete="current-password"
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              type="password"
              value={password}
            />
          </label>
          {error ? <div className="status-message status-message--error">{error}</div> : null}
          <div className="auth-actions">
            <button className="primary-button" disabled={isPending} type="submit">
              {isPending ? "Signing In..." : "Sign In"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function getGenericAuthErrorMessage(error: unknown): string {
  if (error instanceof ApiTimeoutError) {
    return "Sign-in timed out. Please try again.";
  }
  return "Sign-in is temporarily unavailable. Please try again later.";
}

export default function App() {
  const [session, setSession] = useState<AuthSessionResponse | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  useEffect(() => {
    let cancelled = false;

    const loadSession = async () => {
      try {
        const currentSession = await apiGet<AuthSessionResponse>("/api/auth/session");
        if (!cancelled) {
          setSession(currentSession);
          setAuthError(null);
        }
      } catch (error) {
        if (!cancelled) {
          if (!(error instanceof ApiUnauthorizedError)) {
            setAuthError(getGenericAuthErrorMessage(error));
          }
          setSession(null);
        }
      } finally {
        if (!cancelled) {
          setAuthLoading(false);
        }
      }
    };

    const handleAuthRequired = () => {
      setSession(null);
      setAuthError("Session expired. Please sign in again.");
    };

    loadSession();
    window.addEventListener("bc:auth-required", handleAuthRequired);

    return () => {
      cancelled = true;
      window.removeEventListener("bc:auth-required", handleAuthRequired);
    };
  }, []);

  const handleLogin = (username: string, password: string) => {
    setAuthError(null);
    startTransition(() => {
      apiPost<AuthSessionResponse>("/api/auth/login", { username, password })
        .then((currentSession) => {
          setSession(currentSession);
          setAuthError(null);
        })
        .catch((error: Error) => {
          if (error instanceof ApiRequestError && error.status === 401) {
            setAuthError("Invalid username or password.");
            return;
          }
          setAuthError(getGenericAuthErrorMessage(error));
        });
    });
  };

  const handleLogout = () => {
    startTransition(() => {
      apiPost<{ status: string }>("/api/auth/logout", {})
        .catch(() => undefined)
        .finally(() => {
          setSession(null);
          setAuthError(null);
        });
    });
  };

  if (authLoading) {
    return <LoadingState />;
  }

  if (!session) {
    return <LoginPage error={authError} isPending={isPending} onSubmit={handleLogin} />;
  }

  return (
    <AppShell onLogout={handleLogout} session={session}>
      <Routes>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/regulatory" element={<RegulatoryPage />} />
        <Route path="/cases" element={<CasesQueuePage />} />
        <Route path="/cases/new" element={<NewCasePage />} />
        <Route path="/cases/:caseId" element={<CaseWorkspacePage />} />
        <Route path="/rules" element={<Navigate to="/rules/cr_sfc_circulars_001" replace />} />
        <Route path="/rules/:ruleId" element={<RuleReviewPage />} />
        <Route path="/impact" element={<ImpactPage />} />
        <Route path="/audit" element={<AuditTraceCenterPage />} />
        <Route path="/audit/:entityType/:entityId" element={<AuditPage />} />
        <Route path="/admin" element={<AdminPage />} />
      </Routes>
    </AppShell>
  );
}
