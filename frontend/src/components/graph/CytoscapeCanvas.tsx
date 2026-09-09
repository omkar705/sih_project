import React, { useEffect, useRef, useState } from 'react';
import cytoscape, { Core, EventObject, LayoutOptions } from 'cytoscape';
import {
  GraphNode,
  GraphEdge,
  VisualMode,
  InvestigationFilterState,
  PriorityBand,
} from '../../types/investigation';
import { Shield, Zap, MapPin } from 'lucide-react';

interface CytoscapeCanvasProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNodeId: string | null;
  selectedEdgeId: string | null;
  pinnedNodeIds: Set<string>;
  onSelectNode: (node: GraphNode) => void;
  onSelectEdge: (edge: GraphEdge) => void;
  onExpandNode: (node: GraphNode) => void;
  onDeselect: () => void;
  visualMode: VisualMode;
  isFocusMode: boolean;
  focusNodeId: string | null;
  pathHighlightNodeIds?: Set<string>;
  pathHighlightEdgeIds?: Set<string>;
  temporalWindow?: { start: number; end: number } | null;
  filters: InvestigationFilterState;
  cyRefOut?: React.MutableRefObject<Core | null>;
}

interface TooltipData {
  x: number;
  y: number;
  node: GraphNode;
}

export const CytoscapeCanvas: React.FC<CytoscapeCanvasProps> = ({
  nodes,
  edges,
  selectedNodeId,
  selectedEdgeId,
  pinnedNodeIds,
  onSelectNode,
  onSelectEdge,
  onExpandNode,
  onDeselect,
  visualMode,
  isFocusMode,
  focusNodeId,
  pathHighlightNodeIds,
  pathHighlightEdgeIds,
  temporalWindow,
  filters,
  cyRefOut,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyInstance = useRef<Core | null>(null);
  const [tooltip, setTooltip] = useState<TooltipData | null>(null);

  // Expose Cy instance outward if requested
  useEffect(() => {
    if (cyRefOut) {
      cyRefOut.current = cyInstance.current;
    }
  }, [cyRefOut]);

  // Priority color map
  const getPriorityColor = (band?: PriorityBand) => {
    switch (band) {
      case 'CRITICAL':
        return '#f43f5e'; // rose-500
      case 'HIGH':
        return '#f59e0b'; // amber-500
      case 'MEDIUM':
        return '#0284c7'; // sky-600
      case 'LOW':
        return '#64748b'; // slate-500
      default:
        return '#334155'; // slate-700
    }
  };

  // Node Shape map
  const getNodeShape = (type: string) => {
    switch (type) {
      case 'IP':
        return 'round-rectangle';
      case 'TRANSACTION':
        return 'diamond';
      case 'ADDRESS':
        return 'ellipse';
      default:
        return 'round-rectangle';
    }
  };

  // Node Type Base Border Color
  const getNodeBaseBorder = (type: string) => {
    switch (type) {
      case 'IP':
        return '#38bdf8'; // sky-400
      case 'TRANSACTION':
        return '#fbbf24'; // amber-400
      case 'ADDRESS':
        return '#34d399'; // emerald-400
      default:
        return '#94a3b8';
    }
  };

  // Helper to format node labels cleanly
  const formatNodeLabel = (node: GraphNode) => {
    if (node.type === 'IP') {
      const cleanIp = node.id.replace('ip:', '');
      return node.country ? `${cleanIp} [${node.country}]` : cleanIp;
    }
    if (node.type === 'TRANSACTION') {
      return `TX:${node.id.slice(0, 8)}...`;
    }
    if (node.type === 'ADDRESS') {
      return `ADDR:${node.id.slice(0, 8)}...`;
    }
    return node.label || node.id;
  };

  // Initialize Cytoscape once
  useEffect(() => {
    if (!containerRef.current) return;

    const cy = cytoscape({
      container: containerRef.current,
      boxSelectionEnabled: false,
      autounselectify: false,
      wheelSensitivity: 0.25,
      style: [
        // Base Node Style
        {
          selector: 'node',
          style: {
            'background-color': '#0f172a',
            'border-width': 2,
            'border-color': 'data(baseBorder)',
            'border-style': 'solid',
            label: 'data(displayLabel)',
            'font-size': '10px',
            'font-family': 'ui-monospace, monospace',
            'text-valign': 'bottom',
            'text-halign': 'center',
            'text-margin-y': 5,
            color: '#cbd5e1',
            width: 'data(nodeSize)',
            height: 'data(nodeSize)',
            shape: 'data(nodeShape)' as any,
            'transition-property': 'background-color, border-color, border-width, opacity, width, height',
            'transition-duration': 200,
          },
        },
        // Base Edge Style
        {
          selector: 'edge',
          style: {
            width: 2,
            'line-color': '#475569',
            'target-arrow-color': '#475569',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            'arrow-scale': 0.8,
            'line-style': 'data(lineStyle)' as any,
            opacity: 0.75,
            'transition-property': 'line-color, target-arrow-color, width, opacity',
            'transition-duration': 200,
          },
        },
        // Selected Node
        {
          selector: 'node:selected, node.selected',
          style: {
            'border-color': '#38bdf8',
            'border-width': 4,
            'background-color': '#1e293b',
            color: '#ffffff',
            'font-weight': 'bold',
            'z-index': 999,
          },
        },
        // Selected Edge
        {
          selector: 'edge:selected, edge.selected',
          style: {
            'line-color': '#38bdf8',
            'target-arrow-color': '#38bdf8',
            width: 4,
            opacity: 1,
            'z-index': 998,
          },
        },
        // Spotlight classes
        {
          selector: 'node.spotlight-main',
          style: {
            'border-width': 4,
            'border-color': '#38bdf8',
            opacity: 1.0,
            'z-index': 1000,
          },
        },
        {
          selector: 'node.spotlight-neighbor',
          style: {
            'border-width': 3,
            opacity: 0.95,
            'z-index': 990,
          },
        },
        {
          selector: 'edge.spotlight-edge',
          style: {
            'line-color': '#38bdf8',
            'target-arrow-color': '#38bdf8',
            width: 3,
            opacity: 1.0,
            'z-index': 980,
          },
        },
        {
          selector: 'node.dimmed, edge.dimmed',
          style: {
            opacity: 0.15,
          },
        },
        // Pinned Node
        {
          selector: 'node.pinned',
          style: {
            'border-color': '#ec4899', // pink-500
            'border-width': 3,
          },
        },
        // Path Active
        {
          selector: 'node.path-active',
          style: {
            'border-color': '#eab308', // yellow-500
            'border-width': 4,
            'background-color': '#422006',
            color: '#fef08a',
            opacity: 1.0,
            'z-index': 1010,
          },
        },
        {
          selector: 'edge.path-active',
          style: {
            'line-color': '#eab308',
            'target-arrow-color': '#eab308',
            width: 4,
            opacity: 1.0,
            'z-index': 1009,
          },
        },
        // Filter Hidden
        {
          selector: '.filtered-out',
          style: {
            display: 'none',
          },
        },
      ],
      layout: {
        name: 'cose',
        animate: false,
      },
    });

    cyInstance.current = cy;

    // Node click
    cy.on('tap', 'node', (evt: EventObject) => {
      const node = evt.target;
      const rawData = node.data('raw') as GraphNode;
      if (rawData) {
        onSelectNode(rawData);
      }
    });

    // Edge click
    cy.on('tap', 'edge', (evt: EventObject) => {
      const edge = evt.target;
      const rawData = edge.data('raw') as GraphEdge;
      if (rawData) {
        onSelectEdge(rawData);
      }
    });

    // Background click
    cy.on('tap', (evt: EventObject) => {
      if (evt.target === cy) {
        onDeselect();
      }
    });

    // Double-click to expand
    let lastTapTime = 0;
    let lastTappedNodeId: string | null = null;
    cy.on('tap', 'node', (evt: EventObject) => {
      const now = Date.now();
      const node = evt.target;
      const nodeId = node.id();

      if (lastTappedNodeId === nodeId && now - lastTapTime < 350) {
        // Double tap confirmed
        const rawData = node.data('raw') as GraphNode;
        if (rawData) {
          onExpandNode(rawData);
        }
        lastTappedNodeId = null;
        lastTapTime = 0;
      } else {
        lastTapTime = now;
        lastTappedNodeId = nodeId;
      }
    });

    // Hover spotlight
    cy.on('mouseover', 'node', (evt: EventObject) => {
      const node = evt.target;
      const rawData = node.data('raw') as GraphNode;

      const renderedPos = node.renderedPosition();
      setTooltip({
        x: renderedPos.x,
        y: renderedPos.y,
        node: rawData,
      });

      // Apply spotlight classes
      const neighborhood = node.neighborhood();
      cy.elements().addClass('dimmed');
      node.removeClass('dimmed').addClass('spotlight-main');
      neighborhood.nodes().removeClass('dimmed').addClass('spotlight-neighbor');
      neighborhood.edges().removeClass('dimmed').addClass('spotlight-edge');
    });

    cy.on('mouseout', 'node', () => {
      setTooltip(null);
      cy.elements().removeClass('dimmed spotlight-main spotlight-neighbor spotlight-edge');

      // Re-apply selection state if node was selected
      if (selectedNodeId) {
        const selected = cy.getElementById(selectedNodeId);
        if (selected.length) {
          const hood = selected.neighborhood();
          cy.elements().addClass('dimmed');
          selected.removeClass('dimmed').addClass('spotlight-main');
          hood.nodes().removeClass('dimmed').addClass('spotlight-neighbor');
          hood.edges().removeClass('dimmed').addClass('spotlight-edge');
        }
      }
    });

    return () => {
      cy.destroy();
      cyInstance.current = null;
    };
  }, []);

  // Update Elements when nodes or edges change
  useEffect(() => {
    const cy = cyInstance.current;
    if (!cy) return;

    // Batch update Cytoscape elements
    cy.batch(() => {
      const existingNodeIds = new Set(cy.nodes().map((n) => n.id()));
      const existingEdgeIds = new Set(cy.edges().map((e) => e.id()));

      const incomingNodeIds = new Set(nodes.map((n) => n.id));
      const incomingEdgeIds = new Set(edges.map((e) => e.id));

      // Remove stale nodes and edges
      cy.nodes().forEach((n) => {
        if (!incomingNodeIds.has(n.id())) cy.remove(n);
      });
      cy.edges().forEach((e) => {
        if (!incomingEdgeIds.has(e.id())) cy.remove(e);
      });

      // Add or update nodes
      nodes.forEach((node) => {
        const nodeSize = node.attributes?.is_target ? 42 : 32;
        const priorityColor = getPriorityColor(node.priority_band);
        const nodeShape = getNodeShape(node.type);
        const baseBorder =
          node.priority_band && node.priority_band !== 'LOW'
            ? priorityColor
            : getNodeBaseBorder(node.type);

        const nodeData = {
          id: node.id,
          label: node.label,
          displayLabel: formatNodeLabel(node),
          type: node.type,
          priority_band: node.priority_band,
          priorityColor,
          baseBorder,
          nodeShape,
          nodeSize,
          epistemic_status: node.epistemic_status,
          raw: node,
        };

        if (existingNodeIds.has(node.id)) {
          const ele = cy.getElementById(node.id);
          ele.data(nodeData);
        } else {
          cy.add({
            group: 'nodes',
            data: nodeData,
          });
        }
      });

      // Add or update edges
      edges.forEach((edge) => {
        const lineStyle = edge.evidence_class === 'DERIVED' ? 'dashed' : 'solid';
        const edgeData = {
          id: edge.id,
          source: edge.source,
          target: edge.target,
          relationship_type: edge.relationship_type,
          evidence_class: edge.evidence_class,
          lineStyle,
          raw: edge,
        };

        // Only add if source and target nodes exist
        if (
          cy.getElementById(edge.source).length > 0 &&
          cy.getElementById(edge.target).length > 0
        ) {
          if (existingEdgeIds.has(edge.id)) {
            const ele = cy.getElementById(edge.id);
            ele.data(edgeData);
          } else {
            cy.add({
              group: 'edges',
              data: edgeData,
            });
          }
        }
      });
    });

    // Run layout smoothly if it's the initial load or expansion
    if (cy.nodes().length > 0) {
      const layout = cy.layout({
        name: 'cose',
        animate: true,
        animationDuration: 400,
        randomize: false,
        fit: true,
        padding: 40,
        nodeRepulsion: () => 8000,
        idealEdgeLength: () => 80,
        edgeElasticity: () => 100,
      } as LayoutOptions);
      layout.run();
    }
  }, [nodes, edges]);

  // Handle Selection & Spotlight Emphasis
  useEffect(() => {
    const cy = cyInstance.current;
    if (!cy) return;

    cy.elements().removeClass('selected spotlight-main spotlight-neighbor spotlight-edge dimmed');

    if (selectedNodeId) {
      const targetNode = cy.getElementById(selectedNodeId);
      if (targetNode.length) {
        targetNode.addClass('selected spotlight-main');
        const hood = targetNode.neighborhood();
        cy.elements().addClass('dimmed');
        targetNode.removeClass('dimmed');
        hood.nodes().removeClass('dimmed').addClass('spotlight-neighbor');
        hood.edges().removeClass('dimmed').addClass('spotlight-edge');
      }
    }

    if (selectedEdgeId) {
      const targetEdge = cy.getElementById(selectedEdgeId);
      if (targetEdge.length) {
        targetEdge.addClass('selected');
      }
    }
  }, [selectedNodeId, selectedEdgeId]);

  // Handle Pinned Entities
  useEffect(() => {
    const cy = cyInstance.current;
    if (!cy) return;

    cy.nodes().forEach((n) => {
      if (pinnedNodeIds.has(n.id())) {
        n.addClass('pinned');
      } else {
        n.removeClass('pinned');
      }
    });
  }, [pinnedNodeIds]);

  // Handle Path Highlights
  useEffect(() => {
    const cy = cyInstance.current;
    if (!cy) return;

    cy.elements().removeClass('path-active');

    if (pathHighlightNodeIds && pathHighlightNodeIds.size > 0) {
      pathHighlightNodeIds.forEach((nid) => {
        cy.getElementById(nid).addClass('path-active');
      });
    }

    if (pathHighlightEdgeIds && pathHighlightEdgeIds.size > 0) {
      pathHighlightEdgeIds.forEach((eid) => {
        cy.getElementById(eid).addClass('path-active');
      });
    }
  }, [pathHighlightNodeIds, pathHighlightEdgeIds]);

  // Handle Focus Mode
  useEffect(() => {
    const cy = cyInstance.current;
    if (!cy) return;

    if (isFocusMode && focusNodeId) {
      const focusNode = cy.getElementById(focusNodeId);
      if (focusNode.length) {
        const neighborhood = focusNode.closedNeighborhood();
        cy.elements().difference(neighborhood).addClass('filtered-out');
        neighborhood.removeClass('filtered-out');
        cy.animate({
          fit: { eles: neighborhood, padding: 50 },
          duration: 300,
        });
      }
    } else {
      cy.elements().removeClass('filtered-out');
    }
  }, [isFocusMode, focusNodeId]);

  // Handle Filters
  useEffect(() => {
    const cy = cyInstance.current;
    if (!cy || isFocusMode) return;

    cy.batch(() => {
      cy.nodes().forEach((n) => {
        const raw = n.data('raw') as GraphNode;
        if (!raw) return;

        let visible = true;

        // Entity type filter
        if (filters.entityTypes.size > 0 && !filters.entityTypes.has(raw.type)) {
          visible = false;
        }

        // Priority filter
        if (
          filters.priorityBands.size > 0 &&
          raw.priority_band &&
          !filters.priorityBands.has(raw.priority_band)
        ) {
          visible = false;
        }

        // ML Anomaly filter
        if (filters.onlyAnomaly && !raw.anomaly_signal) {
          visible = false;
        }

        if (visible) {
          n.removeClass('filtered-out');
        } else {
          n.addClass('filtered-out');
        }
      });

      cy.edges().forEach((e) => {
        const raw = e.data('raw') as GraphEdge;
        if (!raw) return;

        let visible = true;

        // Evidence class filter
        if (
          filters.evidenceClasses.size > 0 &&
          !filters.evidenceClasses.has(raw.evidence_class)
        ) {
          visible = false;
        }

        // Source or target filtered out
        const src = cy.getElementById(raw.source);
        const tgt = cy.getElementById(raw.target);
        if (src.hasClass('filtered-out') || tgt.hasClass('filtered-out')) {
          visible = false;
        }

        if (visible) {
          e.removeClass('filtered-out');
        } else {
          e.addClass('filtered-out');
        }
      });
    });
  }, [filters, isFocusMode]);

  // Handle Visual Modes
  useEffect(() => {
    const cy = cyInstance.current;
    if (!cy) return;

    cy.batch(() => {
      if (visualMode === 'PRIORITY') {
        cy.nodes().forEach((n) => {
          const raw = n.data('raw') as GraphNode;
          if (raw.priority_band === 'CRITICAL' || raw.priority_band === 'HIGH') {
            n.style('border-width', 5);
            n.style('border-color', getPriorityColor(raw.priority_band));
            n.removeClass('dimmed');
          } else {
            n.style('border-width', 1);
            n.addClass('dimmed');
          }
        });
      } else if (visualMode === 'ANOMALY') {
        cy.nodes().forEach((n) => {
          const raw = n.data('raw') as GraphNode;
          if (raw.anomaly_signal) {
            n.style('border-width', 5);
            n.style('border-color', '#a855f7'); // purple-500
            n.removeClass('dimmed');
          } else {
            n.addClass('dimmed');
          }
        });
      } else if (visualMode === 'EVIDENCE') {
        cy.edges().forEach((e) => {
          const raw = e.data('raw') as GraphEdge;
          if (raw.evidence_class === 'OBSERVED') {
            e.style('line-color', '#10b981'); // emerald
            e.style('target-arrow-color', '#10b981');
            e.style('width', 3);
          } else {
            e.style('line-color', '#f59e0b'); // amber
            e.style('target-arrow-color', '#f59e0b');
            e.style('width', 2);
          }
        });
      } else {
        // Reset to normal
        cy.nodes().forEach((n) => {
          const raw = n.data('raw') as GraphNode;
          const baseBorder =
            raw.priority_band && raw.priority_band !== 'LOW'
              ? getPriorityColor(raw.priority_band)
              : getNodeBaseBorder(raw.type);
          n.style('border-width', 2);
          n.style('border-color', baseBorder);
          n.removeClass('dimmed');
        });
        cy.edges().forEach((e) => {
          e.style('line-color', '#475569');
          e.style('target-arrow-color', '#475569');
          e.style('width', 2);
        });
      }
    });
  }, [visualMode]);

  // Handle Temporal Window Filtering
  useEffect(() => {
    const cy = cyInstance.current;
    if (!cy || !temporalWindow) return;

    const { start, end } = temporalWindow;
    cy.batch(() => {
      cy.edges().forEach((e) => {
        const raw = e.data('raw') as GraphEdge;
        if (raw.timestamp) {
          const ts = new Date(raw.timestamp).getTime();
          if (ts < start || ts > end) {
            e.addClass('dimmed');
          } else {
            e.removeClass('dimmed');
          }
        }
      });
    });
  }, [temporalWindow]);

  return (
    <div className="relative w-full h-full bg-investigative-950 overflow-hidden select-none">
      {/* Cytoscape Container */}
      <div ref={containerRef} className="w-full h-full" />

      {/* Floating Hover Tooltip */}
      {tooltip && (
        <div
          className="absolute z-50 pointer-events-none p-3 rounded-xl bg-slate-900/95 border border-slate-700 shadow-2xl backdrop-blur-md text-xs font-mono text-slate-200 max-w-xs space-y-1.5 transform -translate-x-1/2 -translate-y-full -mt-3"
          style={{
            left: `${tooltip.x}px`,
            top: `${tooltip.y}px`,
          }}
        >
          <div className="flex items-center justify-between gap-2 border-b border-slate-800 pb-1.5">
            <span className="font-bold text-sky-400 flex items-center gap-1.5">
              <Shield className="w-3.5 h-3.5 text-sky-400" />
              {tooltip.node.type}
            </span>
            <span
              className="px-1.5 py-0.5 rounded text-[10px] font-semibold"
              style={{
                backgroundColor: `${getPriorityColor(tooltip.node.priority_band)}20`,
                color: getPriorityColor(tooltip.node.priority_band),
                border: `1px solid ${getPriorityColor(tooltip.node.priority_band)}60`,
              }}
            >
              {tooltip.node.priority_band || 'LOW'} PRIORITY
            </span>
          </div>

          <div className="truncate text-slate-100 font-semibold">
            {tooltip.node.id}
          </div>

          {tooltip.node.country && (
            <div className="flex items-center gap-1.5 text-slate-400">
              <MapPin className="w-3 h-3 text-sky-400" />
              <span>Country: {tooltip.node.country}</span>
              {tooltip.node.asn && <span className="text-slate-500">• ASN {tooltip.node.asn}</span>}
            </div>
          )}

          {tooltip.node.priority_score !== undefined && (
            <div className="flex items-center justify-between text-slate-300">
              <span>Investigative Priority:</span>
              <span className="font-bold text-amber-400">
                {tooltip.node.priority_score.toFixed(1)} / 100
              </span>
            </div>
          )}

          {tooltip.node.anomaly_signal && (
            <div className="flex items-center gap-1 text-purple-400 text-[11px] font-semibold">
              <Zap className="w-3 h-3" />
              <span>ML Anomaly Signal Present</span>
            </div>
          )}

          <div className="text-[10px] text-slate-500 pt-1 border-t border-slate-800/80 flex items-center justify-between">
            <span>Double-click to expand</span>
            <span className="text-sky-400">Click for details</span>
          </div>
        </div>
      )}
    </div>
  );
};
