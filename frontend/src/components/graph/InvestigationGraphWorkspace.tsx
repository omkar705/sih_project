import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { Core } from 'cytoscape';
import {
  GraphNode,
  GraphEdge,
  VisualMode,
  InvestigationFilterState,
  GraphPathResponse,
  EntityType,
  PriorityBand,
} from '../../types/investigation';
import { investigationApi } from '../../services/investigationApi';
import { CytoscapeCanvas } from './CytoscapeCanvas';
import { GraphTopBar } from './GraphTopBar';
import { GraphFiltersPanel } from './GraphFiltersPanel';
import { ContextIntelligencePanel } from './ContextIntelligencePanel';
import { InvestigationTimeline } from './InvestigationTimeline';
import { PathInvestigationModal } from './PathInvestigationModal';
import { GraphLegend } from './GraphLegend';
import { AlertTriangle, Loader2, RefreshCw, Sparkles } from 'lucide-react';

interface InvestigationGraphWorkspaceProps {
  focusEntity?: { type: string; id: string } | null;
}

export const InvestigationGraphWorkspace: React.FC<InvestigationGraphWorkspaceProps> = ({
  focusEntity,
}) => {
  // Cytoscape Core instance ref
  const cyRef = useRef<Core | null>(null);

  // Graph Data State
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [edges, setEdges] = useState<GraphEdge[]>([]);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdge | null>(null);
  const [pinnedNodeIds, setPinnedNodeIds] = useState<Set<string>>(new Set());

  // UI Panels State
  const [isFiltersOpen, setIsFiltersOpen] = useState(false);
  const [isContextOpen, setIsContextOpen] = useState(true);
  const [isTimelineOpen, setIsTimelineOpen] = useState(false);
  const [isPathModalOpen, setIsPathModalOpen] = useState(false);

  // Visual & Investigative Modes
  const [visualMode, setVisualMode] = useState<VisualMode>('NORMAL');
  const [isFocusMode, setIsFocusMode] = useState(false);
  const [focusNodeId, setFocusNodeId] = useState<string | null>(null);

  // Path Highlights
  const [pathHighlightNodeIds, setPathHighlightNodeIds] = useState<Set<string>>(new Set());
  const [pathHighlightEdgeIds, setPathHighlightEdgeIds] = useState<Set<string>>(new Set());

  // Filters State
  const [filters, setFilters] = useState<InvestigationFilterState>({
    entityTypes: new Set<EntityType>(['IP', 'TRANSACTION', 'ADDRESS']),
    evidenceClasses: new Set<string>(['OBSERVED', 'DERIVED']),
    priorityBands: new Set<PriorityBand>(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']),
    onlyAnomaly: false,
    relationshipTypes: new Set<string>(),
  });

  // Loading & Error States
  const [loading, setLoading] = useState(true);
  const [loadingMessage, setLoadingMessage] = useState('Loading investigation graph...');
  const [error, setError] = useState<string | null>(null);

  // Initial Load: Fetch top prioritized entity or root graph
  const loadInitialInvestigation = useCallback(async () => {
    setLoading(true);
    setLoadingMessage('Resolving prioritized investigative lead...');
    setError(null);
    try {
      // 1. Try to get prioritized entities
      const prioRes = await investigationApi.listPriorities({ limit: 5 });
      let rootType = 'IP';
      let rootId = '192.0.2.1';

      if (prioRes && prioRes.items && prioRes.items.length > 0) {
        rootType = prioRes.items[0].entity_type;
        rootId = prioRes.items[0].entity_id;
      }

      setLoadingMessage(`Loading evidence graph around ${rootType}:${rootId.slice(0, 12)}...`);
      const graphRes = await investigationApi.getEntityGraph(rootType, rootId, 1);

      setNodes(graphRes.nodes);
      setEdges(graphRes.edges);

      // Default select the root node
      const rootNode = graphRes.nodes.find((n) => n.id === rootId) || graphRes.nodes[0] || null;
      setSelectedNode(rootNode);
      setSelectedEdge(null);
    } catch (err: any) {
      console.error('Failed to load initial graph:', err);
      setError(
        err?.response?.data?.detail ||
          'Failed to connect to backend investigation services. Ensure offline API service is running on port 8001.'
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadInitialInvestigation();
  }, [loadInitialInvestigation]);

  useEffect(() => {
    if (focusEntity && focusEntity.id) {
      const loadFocusEntity = async () => {
        setLoading(true);
        setLoadingMessage(`Loading evidence graph around ${focusEntity.type}:${focusEntity.id.slice(0, 12)}...`);
        try {
          const graphRes = await investigationApi.getEntityGraph(focusEntity.type, focusEntity.id, 1);
          setNodes(graphRes.nodes);
          setEdges(graphRes.edges);
          const rootNode = graphRes.nodes.find((n) => n.id === focusEntity.id) || graphRes.nodes[0] || null;
          setSelectedNode(rootNode);
          setSelectedEdge(null);
        } catch (err: unknown) {
          console.error('Failed to load focused entity graph:', err);
        } finally {
          setLoading(false);
        }
      };
      loadFocusEntity();
    }
  }, [focusEntity]);

  // Dynamic Incremental Expansion (Double-click or action)
  const handleExpandNode = useCallback(async (nodeToExpand: GraphNode, hops: number = 1) => {
    setLoadingMessage(`Expanding evidence neighborhood around ${nodeToExpand.label || nodeToExpand.id}...`);
    try {
      const graphRes = await investigationApi.getEntityGraph(nodeToExpand.type, nodeToExpand.id, hops);

      setNodes((prevNodes) => {
        const existingIds = new Set(prevNodes.map((n) => n.id));
        const newNodes = graphRes.nodes.filter((n) => !existingIds.has(n.id));
        return [...prevNodes, ...newNodes];
      });

      setEdges((prevEdges) => {
        const existingIds = new Set(prevEdges.map((e) => e.id));
        const newEdges = graphRes.edges.filter((e) => !existingIds.has(e.id));
        return [...prevEdges, ...newEdges];
      });
    } catch (err: any) {
      console.error('Error expanding node:', err);
      // Non-blocking error notification
    }
  }, []);

  // Selection Handlers
  const handleSelectNode = useCallback((node: GraphNode) => {
    setSelectedNode(node);
    setSelectedEdge(null);
    setIsContextOpen(true);
  }, []);

  const handleSelectEdge = useCallback((edge: GraphEdge) => {
    setSelectedEdge(edge);
    setSelectedNode(null);
    setIsContextOpen(true);
  }, []);

  const handleDeselect = useCallback(() => {
    setSelectedNode(null);
    setSelectedEdge(null);
  }, []);

  // Pin Entity Handler
  const handleTogglePinNode = useCallback((nodeId: string) => {
    setPinnedNodeIds((prev) => {
      const next = new Set(prev);
      if (next.has(nodeId)) {
        next.delete(nodeId);
      } else {
        next.add(nodeId);
      }
      return next;
    });
  }, []);

  // Focus Mode Handler
  const handleToggleFocusMode = useCallback(() => {
    if (isFocusMode) {
      setIsFocusMode(false);
      setFocusNodeId(null);
    } else if (selectedNode) {
      setIsFocusMode(true);
      setFocusNodeId(selectedNode.id);
    }
  }, [isFocusMode, selectedNode]);

  const handleFocusNode = useCallback((nodeId: string) => {
    setIsFocusMode(true);
    setFocusNodeId(nodeId);
  }, []);

  // Search Jump Handler
  const handleSelectSearchedEntity = useCallback(
    async (type: string, id: string) => {
      // Check if node is already loaded
      let targetNode = nodes.find((n) => n.id === id);
      if (!targetNode) {
        // Load its graph neighborhood and merge
        try {
          const res = await investigationApi.getEntityGraph(type, id, 1);
          setNodes((prev) => {
            const existing = new Set(prev.map((n) => n.id));
            return [...prev, ...res.nodes.filter((n) => !existing.has(n.id))];
          });
          setEdges((prev) => {
            const existing = new Set(prev.map((e) => e.id));
            return [...prev, ...res.edges.filter((e) => !existing.has(e.id))];
          });
          targetNode = res.nodes.find((n) => n.id === id) || undefined;
        } catch (err) {
          console.error('Failed to load searched entity graph:', err);
        }
      }

      if (targetNode) {
        setSelectedNode(targetNode);
        setSelectedEdge(null);
        setIsContextOpen(true);

        // Center on node in Cytoscape
        if (cyRef.current) {
          const ele = cyRef.current.getElementById(id);
          if (ele.length) {
            cyRef.current.animate({
              center: { eles: ele },
              zoom: 1.2,
              duration: 400,
            });
          }
        }
      }
    },
    [nodes]
  );

  // Path Investigation Highlight Handler
  const handleApplyPathHighlight = useCallback((pathResponse: GraphPathResponse) => {
    // Merge any path nodes & edges that aren't already loaded
    setNodes((prev) => {
      const existing = new Set(prev.map((n) => n.id));
      const newItems = pathResponse.nodes.filter((n) => !existing.has(n.id));
      return [...prev, ...newItems];
    });
    setEdges((prev) => {
      const existing = new Set(prev.map((e) => e.id));
      const newItems = pathResponse.edges.filter((e) => !existing.has(e.id));
      return [...prev, ...newItems];
    });

    const nodeIds = new Set(pathResponse.nodes.map((n) => n.id));
    const edgeIds = new Set(pathResponse.edges.map((e) => e.id));
    setPathHighlightNodeIds(nodeIds);
    setPathHighlightEdgeIds(edgeIds);

    // Zoom to fit path elements
    setTimeout(() => {
      if (cyRef.current) {
        const pathEles = cyRef.current.elements().filter((ele) => {
          return nodeIds.has(ele.id()) || edgeIds.has(ele.id());
        });
        if (pathEles.length > 0) {
          cyRef.current.animate({
            fit: { eles: pathEles, padding: 60 },
            duration: 500,
          });
        }
      }
    }, 100);
  }, []);

  // Compute Temporal Bounds from loaded evidence
  const { minTimestamp, maxTimestamp } = useMemo(() => {
    let min = Infinity;
    let max = -Infinity;

    nodes.forEach((n) => {
      if (n.timestamp) {
        const t = new Date(n.timestamp).getTime();
        if (!isNaN(t)) {
          if (t < min) min = t;
          if (t > max) max = t;
        }
      }
    });

    edges.forEach((e) => {
      if (e.timestamp) {
        const t = new Date(e.timestamp).getTime();
        if (!isNaN(t)) {
          if (t < min) min = t;
          if (t > max) max = t;
        }
      }
    });

    if (min === Infinity || max === -Infinity) {
      const now = Date.now();
      return { minTimestamp: now - 86400000 * 7, maxTimestamp: now };
    }

    return { minTimestamp: min, maxTimestamp: max };
  }, [nodes, edges]);

  const [currentTemporalWindow, setCurrentTemporalWindow] = useState<{
    start: number;
    end: number;
  }>({
    start: minTimestamp,
    end: maxTimestamp,
  });

  useEffect(() => {
    setCurrentTemporalWindow({ start: minTimestamp, end: maxTimestamp });
  }, [minTimestamp, maxTimestamp]);

  // Statistics Summary
  const graphStats = useMemo(() => {
    let ips = 0;
    let txs = 0;
    let addrs = 0;
    let critical = 0;
    let high = 0;

    nodes.forEach((n) => {
      if (n.type === 'IP') ips++;
      else if (n.type === 'TRANSACTION') txs++;
      else if (n.type === 'ADDRESS') addrs++;

      if (n.priority_band === 'CRITICAL') critical++;
      if (n.priority_band === 'HIGH') high++;
    });

    return {
      totalNodes: nodes.length,
      totalEdges: edges.length,
      ipCount: ips,
      txCount: txs,
      addressCount: addrs,
      criticalCount: critical,
      highCount: high,
    };
  }, [nodes, edges]);

  // Viewport Control Callbacks
  const handleZoomIn = () => {
    if (cyRef.current) {
      cyRef.current.zoom({
        level: cyRef.current.zoom() * 1.25,
        renderedPosition: { x: cyRef.current.width() / 2, y: cyRef.current.height() / 2 },
      });
    }
  };

  const handleZoomOut = () => {
    if (cyRef.current) {
      cyRef.current.zoom({
        level: cyRef.current.zoom() * 0.8,
        renderedPosition: { x: cyRef.current.width() / 2, y: cyRef.current.height() / 2 },
      });
    }
  };

  const handleFitView = () => {
    if (cyRef.current) {
      cyRef.current.animate({
        fit: { eles: cyRef.current.elements(), padding: 40 },
        duration: 300,
      });
    }
  };

  const handleRelayout = () => {
    if (cyRef.current) {
      const layout = cyRef.current.layout({
        name: 'cose',
        animate: true,
        animationDuration: 400,
        randomize: false,
        padding: 40,
        nodeRepulsion: () => 8000,
        idealEdgeLength: () => 80,
      } as any);
      layout.run();
    }
  };

  return (
    <div className="relative w-full h-[calc(100vh-4rem)] flex flex-col bg-investigative-950 text-slate-100 overflow-hidden font-sans">
      {/* Top Bar: Search, Visual Modes, Actions */}
      <GraphTopBar
        visualMode={visualMode}
        onSetVisualMode={setVisualMode}
        isFocusMode={isFocusMode}
        onToggleFocusMode={handleToggleFocusMode}
        isFiltersOpen={isFiltersOpen}
        onToggleFilters={() => setIsFiltersOpen(!isFiltersOpen)}
        isContextOpen={isContextOpen}
        onToggleContext={() => setIsContextOpen(!isContextOpen)}
        isTimelineOpen={isTimelineOpen}
        onToggleTimeline={() => setIsTimelineOpen(!isTimelineOpen)}
        onZoomIn={handleZoomIn}
        onZoomOut={handleZoomOut}
        onFitView={handleFitView}
        onRelayout={handleRelayout}
        onOpenPathModal={() => setIsPathModalOpen(true)}
        onSelectEntity={handleSelectSearchedEntity}
      />

      {/* Main Canvas & Collapsible Side Panels Container */}
      <div className="relative flex-1 flex overflow-hidden">
        {/* Left: Collapsible Filters Panel */}
        <GraphFiltersPanel
          isOpen={isFiltersOpen}
          onClose={() => setIsFiltersOpen(false)}
          filters={filters}
          onFiltersChange={setFilters}
          stats={graphStats}
        />

        {/* Center: Main Cytoscape Hero Canvas */}
        <div className="relative flex-1 h-full w-full overflow-hidden">
          {/* Loading Indicator */}
          {loading && (
            <div className="absolute inset-0 z-40 flex items-center justify-center bg-investigative-950/80 backdrop-blur-sm select-none">
              <div className="p-4 rounded-2xl bg-slate-900 border border-slate-700 shadow-2xl flex items-center gap-3 font-mono text-xs text-sky-300">
                <Loader2 className="w-5 h-5 animate-spin text-sky-400" />
                <span>{loadingMessage}</span>
              </div>
            </div>
          )}

          {/* Error Banner */}
          {error && (
            <div className="absolute top-4 left-1/2 -translate-x-1/2 z-40 max-w-lg p-3 rounded-xl bg-rose-950/90 border border-rose-800 shadow-2xl backdrop-blur-md flex items-center justify-between gap-3 text-xs font-mono text-rose-200">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0" />
                <span>{error}</span>
              </div>
              <button
                onClick={loadInitialInvestigation}
                className="px-2 py-1 rounded bg-rose-900 hover:bg-rose-800 text-rose-100 flex items-center gap-1 font-semibold transition-colors"
              >
                <RefreshCw className="w-3 h-3" />
                <span>Retry</span>
              </button>
            </div>
          )}

          {/* Focus Mode Overlay Indicator */}
          {isFocusMode && (
            <div className="absolute top-4 left-4 z-20 flex items-center gap-2 px-3 py-1.5 rounded-lg bg-amber-950/80 border border-amber-800/80 backdrop-blur-md text-xs font-mono text-amber-300 shadow-xl">
              <span className="w-2 h-2 rounded-full bg-amber-400 animate-ping" />
              <span className="font-bold">FOCUS MODE ACTIVE</span>
              <span className="text-slate-400">•</span>
              <span className="text-slate-300 truncate max-w-xs">{focusNodeId}</span>
              <button
                onClick={() => {
                  setIsFocusMode(false);
                  setFocusNodeId(null);
                }}
                className="ml-2 px-1.5 py-0.5 rounded bg-amber-900/60 hover:bg-amber-800 text-white text-[10px] font-bold transition-colors"
              >
                Exit Focus
              </button>
            </div>
          )}

          {/* Path Active Overlay Indicator */}
          {pathHighlightNodeIds.size > 0 && (
            <div className="absolute top-4 right-4 z-20 flex items-center gap-2 px-3 py-1.5 rounded-lg bg-yellow-950/80 border border-yellow-800/80 backdrop-blur-md text-xs font-mono text-yellow-300 shadow-xl">
              <Sparkles className="w-3.5 h-3.5 text-yellow-400" />
              <span className="font-bold">EVIDENCE PATH HIGHLIGHTED</span>
              <button
                onClick={() => {
                  setPathHighlightNodeIds(new Set());
                  setPathHighlightEdgeIds(new Set());
                }}
                className="ml-2 px-1.5 py-0.5 rounded bg-yellow-900/60 hover:bg-yellow-800 text-white text-[10px] font-bold transition-colors"
              >
                Clear Path
              </button>
            </div>
          )}

          {/* Cytoscape Core Canvas */}
          <CytoscapeCanvas
            nodes={nodes}
            edges={edges}
            selectedNodeId={selectedNode?.id || null}
            selectedEdgeId={selectedEdge?.id || null}
            pinnedNodeIds={pinnedNodeIds}
            onSelectNode={handleSelectNode}
            onSelectEdge={handleSelectEdge}
            onExpandNode={(node) => handleExpandNode(node, 1)}
            onDeselect={handleDeselect}
            visualMode={visualMode}
            isFocusMode={isFocusMode}
            focusNodeId={focusNodeId}
            pathHighlightNodeIds={pathHighlightNodeIds}
            pathHighlightEdgeIds={pathHighlightEdgeIds}
            temporalWindow={isTimelineOpen ? currentTemporalWindow : null}
            filters={filters}
            cyRefOut={cyRef}
          />

          {/* Collapsible Floating Legend */}
          <GraphLegend />
        </div>

        {/* Right: Collapsible Context Intelligence Panel */}
        <ContextIntelligencePanel
          isOpen={isContextOpen}
          onClose={() => setIsContextOpen(false)}
          selectedNode={selectedNode}
          selectedEdge={selectedEdge}
          pinnedNodeIds={pinnedNodeIds}
          onTogglePinNode={handleTogglePinNode}
          onExpandNode={handleExpandNode}
          onFocusNode={handleFocusNode}
          onSelectNode={handleSelectSearchedEntity}
          onSetPathEndpoint={() => {
            setIsPathModalOpen(true);
          }}
        />
      </div>

      {/* Bottom: Temporal Timeline Bar */}
      <InvestigationTimeline
        isOpen={isTimelineOpen}
        onClose={() => setIsTimelineOpen(false)}
        minTimestamp={minTimestamp}
        maxTimestamp={maxTimestamp}
        currentWindow={currentTemporalWindow}
        onWindowChange={setCurrentTemporalWindow}
      />

      {/* Path Investigation Modal */}
      <PathInvestigationModal
        isOpen={isPathModalOpen}
        onClose={() => setIsPathModalOpen(false)}
        availableNodes={nodes}
        initialSourceNode={selectedNode || undefined}
        onApplyPathHighlight={handleApplyPathHighlight}
      />
    </div>
  );
};
