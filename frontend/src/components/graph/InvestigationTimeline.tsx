import React, { useState, useEffect, useRef } from 'react';
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
  Clock,
  X,
} from 'lucide-react';

interface InvestigationTimelineProps {
  isOpen: boolean;
  onClose: () => void;
  minTimestamp: number;
  maxTimestamp: number;
  currentWindow: { start: number; end: number };
  onWindowChange: (window: { start: number; end: number }) => void;
  temporalFindingMarkers?: Array<{
    id: string;
    timestamp: number;
    title: string;
    type: string;
  }>;
  onSelectFinding?: (findingId: string) => void;
}

export const InvestigationTimeline: React.FC<InvestigationTimelineProps> = ({
  isOpen,
  onClose,
  minTimestamp,
  maxTimestamp,
  currentWindow,
  onWindowChange,
  temporalFindingMarkers = [],
  onSelectFinding,
}) => {
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState<number>(1);
  const playIntervalRef = useRef<any>(null);

  const duration = Math.max(1000, maxTimestamp - minTimestamp);

  // Playback timer
  useEffect(() => {
    if (isPlaying) {
      const stepDuration = Math.max(1000, Math.floor(duration / 60)) * speed;
      playIntervalRef.current = setInterval(() => {
        const nextEnd = currentWindow.end + stepDuration;
        if (nextEnd >= maxTimestamp) {
          setIsPlaying(false);
          onWindowChange({ start: currentWindow.start, end: maxTimestamp });
        } else {
          onWindowChange({ start: currentWindow.start, end: nextEnd });
        }
      }, 500);
    } else {
      if (playIntervalRef.current) {
        clearInterval(playIntervalRef.current);
        playIntervalRef.current = null;
      }
    }

    return () => {
      if (playIntervalRef.current) {
        clearInterval(playIntervalRef.current);
      }
    };
  }, [isPlaying, speed, duration, maxTimestamp, onWindowChange]);

  if (!isOpen) return null;

  const handleStepForward = () => {
    const stepDuration = Math.max(1000, Math.floor(duration / 30));
    onWindowChange({
      start: currentWindow.start,
      end: Math.min(maxTimestamp, currentWindow.end + stepDuration),
    });
  };

  const handleStepBackward = () => {
    const stepDuration = Math.max(1000, Math.floor(duration / 30));
    onWindowChange({
      start: currentWindow.start,
      end: Math.max(minTimestamp + 1000, currentWindow.end - stepDuration),
    });
  };

  const handleReset = () => {
    setIsPlaying(false);
    onWindowChange({
      start: minTimestamp,
      end: maxTimestamp,
    });
  };

  const handleSliderChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = Number(e.target.value);
    onWindowChange({
      start: minTimestamp,
      end: val,
    });
  };

  const formatTimestamp = (ts: number) => {
    if (!ts || isNaN(ts)) return 'N/A';
    return new Date(ts).toLocaleString();
  };

  return (
    <div className="h-20 border-t border-slate-800 bg-investigative-900/95 backdrop-blur-md px-4 py-2 flex flex-col justify-between z-30 font-mono select-none">
      {/* Top row: controls and date label */}
      <div className="flex items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-2">
          <Clock className="w-3.5 h-3.5 text-sky-400" />
          <span className="font-bold text-slate-300">TEMPORAL TIMELINE</span>
          <span className="text-slate-500">•</span>
          <span className="text-slate-400 text-[11px]">
            Window: <span className="text-sky-300">{formatTimestamp(currentWindow.start)}</span> →{' '}
            <span className="text-amber-300">{formatTimestamp(currentWindow.end)}</span>
          </span>
        </div>

        {/* Playback action buttons */}
        <div className="flex items-center gap-1.5">
          <button
            onClick={handleStepBackward}
            title="Step Backward"
            className="p-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors"
          >
            <SkipBack className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={() => setIsPlaying(!isPlaying)}
            title={isPlaying ? 'Pause Playback' : 'Start Playback'}
            className="px-2.5 py-1 rounded bg-sky-600 hover:bg-sky-500 text-white font-semibold flex items-center gap-1 transition-colors shadow-md shadow-sky-500/20"
          >
            {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            <span className="text-[11px]">{isPlaying ? 'PAUSE' : 'PLAY'}</span>
          </button>

          <button
            onClick={handleStepForward}
            title="Step Forward"
            className="p-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors"
          >
            <SkipForward className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={handleReset}
            title="Reset to Full Time Window"
            className="p-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>

          {/* Speed Selector */}
          <div className="flex items-center bg-slate-950 rounded border border-slate-800 p-0.5 ml-1">
            {[1, 2, 5].map((s) => (
              <button
                key={s}
                onClick={() => setSpeed(s)}
                className={`px-1.5 py-0.5 rounded text-[10px] ${
                  speed === s
                    ? 'bg-slate-800 text-sky-400 font-bold'
                    : 'text-slate-500 hover:text-slate-300'
                }`}
              >
                {s}x
              </button>
            ))}
          </div>

          <button
            onClick={onClose}
            title="Close Timeline"
            className="p-1 rounded text-slate-400 hover:text-slate-200 hover:bg-slate-800 ml-2"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Bottom row: Interactive Range Slider & Finding Markers */}
      <div className="relative w-full flex items-center py-1">
        <input
          type="range"
          min={minTimestamp}
          max={maxTimestamp}
          value={currentWindow.end}
          onChange={handleSliderChange}
          className="w-full h-1.5 bg-slate-950 rounded-lg appearance-none cursor-pointer accent-sky-500"
        />

        {/* Temporal finding markers overlay */}
        {temporalFindingMarkers.map((marker) => {
          const pct = Math.max(
            0,
            Math.min(100, ((marker.timestamp - minTimestamp) / duration) * 100)
          );
          return (
            <button
              key={marker.id}
              onClick={() => onSelectFinding && onSelectFinding(marker.id)}
              title={`${marker.type}: ${marker.title} (${formatTimestamp(marker.timestamp)})`}
              style={{ left: `${pct}%` }}
              className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-2.5 h-2.5 rounded-full bg-amber-400 border border-slate-900 hover:scale-150 transition-transform shadow-lg shadow-amber-500/50"
            />
          );
        })}
      </div>
    </div>
  );
};
