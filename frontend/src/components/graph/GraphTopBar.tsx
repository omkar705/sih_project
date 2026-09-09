import React, { useState, useEffect, useRef } from 'react';
import {
  Search,
  ZoomIn,
  ZoomOut,
  Maximize2,
  RotateCcw,
  Target,
  Route,
  Filter,
  PanelRightClose,
  PanelRightOpen,
  Clock,
  Zap,
  Shield,
  Layers,
  Sparkles,
  X,
  Loader2,
} from 'lucide-react';
import { VisualMode, EntitySearchItem } from '../../types/investigation';
import { investigationApi } from '../../services/investigationApi';

interface GraphTopBarProps {
  visualMode: VisualMode;
  onSetVisualMode: (mode: VisualMode) => void;
  isFocusMode: boolean;
  onToggleFocusMode: () => void;
  isFiltersOpen: boolean;
  onToggleFilters: () => void;
  isContextOpen: boolean;
  onToggleContext: () => void;
  isTimelineOpen: boolean;
  onToggleTimeline: () => void;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onFitView: () => void;
  onRelayout: () => void;
  onOpenPathModal: () => void;
  onSelectEntity: (type: string, id: string) => void;
}

export const GraphTopBar: React.FC<GraphTopBarProps> = ({
  visualMode,
  onSetVisualMode,
  isFocusMode,
  onToggleFocusMode,
  isFiltersOpen,
  onToggleFilters,
  isContextOpen,
  onToggleContext,
  isTimelineOpen,
  onToggleTimeline,
  onZoomIn,
  onZoomOut,
  onFitView,
  onRelayout,
  onOpenPathModal,
  onSelectEntity,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<EntitySearchItem[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const searchContainerRef = useRef<HTMLDivElement>(null);

  // Debounced search
  useEffect(() => {
    if (!searchQuery.trim() || searchQuery.length < 2) {
      setSearchResults([]);
      setIsDropdownOpen(false);
      return;
    }

    const timer = setTimeout(async () => {
      setIsSearching(true);
      try {
        const res = await investigationApi.searchEntities(searchQuery.trim(), 8);
        setSearchResults(res.items);
        setIsDropdownOpen(true);
      } catch (err) {
        console.error('Search error:', err);
      } finally {
        setIsSearching(false);
      }
    }, 250);

    return () => clearTimeout(timer);
  }, [searchQuery]);

  // Click outside closes dropdown
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (
        searchContainerRef.current &&
        !searchContainerRef.current.contains(e.target as Node)
      ) {
        setIsDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelectItem = (item: EntitySearchItem) => {
    onSelectEntity(item.entity_type, item.entity_id);
    setIsDropdownOpen(false);
    setSearchQuery('');
  };

  const visualModes: Array<{ mode: VisualMode; label: string; icon: React.ReactNode }> = [
    { mode: 'NORMAL', label: 'Topology', icon: <Layers className="w-3.5 h-3.5" /> },
    { mode: 'PRIORITY', label: 'Priority', icon: <Shield className="w-3.5 h-3.5" /> },
    { mode: 'ANOMALY', label: 'ML Anomaly', icon: <Zap className="w-3.5 h-3.5" /> },
    { mode: 'TEMPORAL', label: 'Temporal', icon: <Clock className="w-3.5 h-3.5" /> },
    { mode: 'EVIDENCE', label: 'Evidence', icon: <Sparkles className="w-3.5 h-3.5" /> },
  ];

  return (
    <div className="h-14 border-b border-slate-800 bg-investigative-900/90 backdrop-blur-md px-4 flex items-center justify-between gap-4 z-40">
      {/* Left: Investigation Search */}
      <div ref={searchContainerRef} className="relative w-72 sm:w-80">
        <div className="relative flex items-center">
          <Search className="absolute left-3 w-4 h-4 text-slate-400 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onFocus={() => {
              if (searchResults.length > 0) setIsDropdownOpen(true);
            }}
            placeholder="Search IP, TXID, or Address..."
            className="w-full bg-slate-950/90 border border-slate-700/80 rounded-lg pl-9 pr-8 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500 font-mono"
          />
          {isSearching && (
            <Loader2 className="w-3.5 h-3.5 animate-spin text-sky-400 absolute right-7" />
          )}
          {searchQuery && (
            <button
              onClick={() => {
                setSearchQuery('');
                setSearchResults([]);
              }}
              className="absolute right-2.5 text-slate-400 hover:text-slate-200"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {/* Autocomplete Dropdown */}
        {isDropdownOpen && searchResults.length > 0 && (
          <div className="absolute top-full left-0 right-0 mt-1.5 bg-slate-900 border border-slate-700 rounded-lg shadow-2xl overflow-hidden z-50 divide-y divide-slate-800/80">
            {searchResults.map((item) => (
              <button
                key={`${item.entity_type}-${item.entity_id}`}
                onClick={() => handleSelectItem(item)}
                className="w-full px-3 py-2 text-left hover:bg-slate-800/80 flex items-center justify-between gap-2 text-xs transition-colors"
              >
                <div className="truncate">
                  <div className="flex items-center gap-1.5">
                    <span className="text-[10px] font-mono px-1 py-0.5 rounded bg-slate-800 text-sky-400 font-semibold">
                      {item.entity_type}
                    </span>
                    <span className="font-mono text-slate-200 truncate">{item.entity_id}</span>
                  </div>
                </div>
                {item.priority_band && (
                  <span
                    className={`text-[9px] font-semibold px-1.5 py-0.5 rounded ${
                      item.priority_band === 'CRITICAL'
                        ? 'bg-rose-950 text-rose-400 border border-rose-800'
                        : item.priority_band === 'HIGH'
                        ? 'bg-amber-950 text-amber-400 border border-amber-800'
                        : 'bg-sky-950 text-sky-400 border border-sky-800'
                    }`}
                  >
                    {item.priority_band}
                  </span>
                )}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Center: Visual Mode Switcher */}
      <div className="hidden md:flex items-center bg-slate-950/80 p-1 rounded-lg border border-slate-800">
        {visualModes.map(({ mode, label, icon }) => {
          const isActive = visualMode === mode;
          return (
            <button
              key={mode}
              onClick={() => onSetVisualMode(mode)}
              className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium transition-all ${
                isActive
                  ? 'bg-sky-600 text-white shadow-md shadow-sky-500/20 font-semibold'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              {icon}
              <span>{label}</span>
            </button>
          );
        })}
      </div>

      {/* Right: Graph Action Controls */}
      <div className="flex items-center gap-1.5 sm:gap-2">
        {/* Focus Mode Button */}
        <button
          onClick={onToggleFocusMode}
          title={isFocusMode ? 'Exit Focus Mode' : 'Focus Mode (Neighborhood Isolation)'}
          className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-xs font-medium transition-colors ${
            isFocusMode
              ? 'bg-amber-500/20 border-amber-500 text-amber-300'
              : 'bg-slate-900 border-slate-700/80 text-slate-300 hover:bg-slate-800'
          }`}
        >
          <Target className="w-3.5 h-3.5" />
          <span className="hidden lg:inline">{isFocusMode ? 'Exit Focus' : 'Focus'}</span>
        </button>

        {/* Path Investigation Button */}
        <button
          onClick={onOpenPathModal}
          title="Investigate Bounded Path Between Entities"
          className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700/80 text-slate-300 hover:bg-slate-800 text-xs font-medium transition-colors"
        >
          <Route className="w-3.5 h-3.5 text-sky-400" />
          <span className="hidden lg:inline">Find Path</span>
        </button>

        {/* Canvas Tools Divider */}
        <div className="h-4 w-px bg-slate-800 mx-0.5" />

        {/* Zoom Controls */}
        <button
          onClick={onZoomIn}
          title="Zoom In"
          className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          <ZoomIn className="w-3.5 h-3.5" />
        </button>
        <button
          onClick={onZoomOut}
          title="Zoom Out"
          className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          <ZoomOut className="w-3.5 h-3.5" />
        </button>
        <button
          onClick={onFitView}
          title="Fit to Viewport"
          className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          <Maximize2 className="w-3.5 h-3.5" />
        </button>
        <button
          onClick={onRelayout}
          title="Re-run Force Layout"
          className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          <RotateCcw className="w-3.5 h-3.5" />
        </button>

        {/* Panel Toggles Divider */}
        <div className="h-4 w-px bg-slate-800 mx-0.5" />

        {/* Filters Toggle */}
        <button
          onClick={onToggleFilters}
          title="Toggle Investigation Filters"
          className={`p-1.5 rounded-lg border transition-colors ${
            isFiltersOpen
              ? 'bg-sky-600/20 border-sky-500 text-sky-300'
              : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <Filter className="w-3.5 h-3.5" />
        </button>

        {/* Timeline Toggle */}
        <button
          onClick={onToggleTimeline}
          title="Toggle Temporal Timeline"
          className={`p-1.5 rounded-lg border transition-colors ${
            isTimelineOpen
              ? 'bg-sky-600/20 border-sky-500 text-sky-300'
              : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <Clock className="w-3.5 h-3.5" />
        </button>

        {/* Context Panel Toggle */}
        <button
          onClick={onToggleContext}
          title="Toggle Context Intelligence Panel"
          className={`p-1.5 rounded-lg border transition-colors ${
            isContextOpen
              ? 'bg-sky-600/20 border-sky-500 text-sky-300'
              : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          {isContextOpen ? (
            <PanelRightClose className="w-3.5 h-3.5" />
          ) : (
            <PanelRightOpen className="w-3.5 h-3.5" />
          )}
        </button>
      </div>
    </div>
  );
};
