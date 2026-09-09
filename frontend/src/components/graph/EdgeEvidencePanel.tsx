import React from 'react';
import {
  Link2,
  Clock,
  FileText,
  AlertTriangle,
  Copy,
  Check,
  Hash,
  ShieldCheck,
  ArrowRight,
} from 'lucide-react';
import { GraphEdge } from '../../types/investigation';

interface EdgeEvidencePanelProps {
  edge: GraphEdge;
  onSelectNode: (type: string, id: string) => void;
}

export const EdgeEvidencePanel: React.FC<EdgeEvidencePanelProps> = ({
  edge,
  onSelectNode,
}) => {
  const [copied, setCopied] = React.useState(false);

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const isObserved = edge.evidence_class === 'OBSERVED';

  return (
    <div className="space-y-6 text-xs font-mono text-slate-300">
      {/* Header */}
      <div className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <span
            className={`px-2 py-0.5 rounded text-[10px] font-bold tracking-wider uppercase ${
              isObserved
                ? 'bg-emerald-950/80 text-emerald-400 border border-emerald-800'
                : 'bg-amber-950/80 text-amber-400 border border-amber-800'
            }`}
          >
            {edge.evidence_class} EVIDENCE
          </span>
          <span className="text-[10px] text-slate-500 font-mono">
            Key: {edge.id.slice(0, 16)}...
          </span>
        </div>

        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Link2 className="w-4 h-4 text-sky-400" />
          <span>{edge.relationship_type}</span>
        </h3>
      </div>

      {/* Connected Entities Junction */}
      <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 space-y-3">
        <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
          Relationship Endpoint Entities
        </div>

        <div className="flex items-center justify-between gap-2">
          <div className="flex-1 p-2 rounded-lg bg-slate-900 border border-slate-800 overflow-hidden">
            <span className="text-[10px] text-slate-500 block">SOURCE</span>
            <button
              onClick={() =>
                onSelectNode(
                  edge.source.includes('.') ? 'IP' : edge.source.length === 64 ? 'TRANSACTION' : 'ADDRESS',
                  edge.source
                )
              }
              className="text-sky-400 hover:text-sky-300 font-bold truncate block w-full text-left"
            >
              {edge.source}
            </button>
          </div>

          <ArrowRight className="w-4 h-4 text-slate-600 flex-shrink-0" />

          <div className="flex-1 p-2 rounded-lg bg-slate-900 border border-slate-800 overflow-hidden">
            <span className="text-[10px] text-slate-500 block">TARGET</span>
            <button
              onClick={() =>
                onSelectNode(
                  edge.target.includes('.') ? 'IP' : edge.target.length === 64 ? 'TRANSACTION' : 'ADDRESS',
                  edge.target
                )
              }
              className="text-sky-400 hover:text-sky-300 font-bold truncate block w-full text-left"
            >
              {edge.target}
            </button>
          </div>
        </div>
      </div>

      {/* Evidence & Provenance Details */}
      <div className="space-y-3">
        <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
          <ShieldCheck className="w-3.5 h-3.5 text-sky-400" />
          <span>Provenance & Observation</span>
        </div>

        <div className="space-y-2 text-xs">
          {edge.timestamp && (
            <div className="flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800/80">
              <span className="text-slate-400 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-slate-500" />
                Observation Time:
              </span>
              <span className="text-slate-200">
                {new Date(edge.timestamp).toLocaleString()}
              </span>
            </div>
          )}

          {edge.txid && (
            <div className="flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800/80">
              <span className="text-slate-400 flex items-center gap-1.5">
                <Hash className="w-3.5 h-3.5 text-slate-500" />
                Transaction ID:
              </span>
              <span className="text-slate-200 truncate max-w-[140px]">
                {edge.txid.slice(0, 16)}...
              </span>
            </div>
          )}

          {edge.correlation_id && (
            <div className="flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800/80">
              <span className="text-slate-400 flex items-center gap-1.5">
                <FileText className="w-3.5 h-3.5 text-slate-500" />
                Correlation ID:
              </span>
              <span className="text-slate-200 truncate max-w-[140px]">
                {edge.correlation_id}
              </span>
            </div>
          )}

          {edge.attributes?.amount_satoshis !== undefined && (
            <div className="flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800/80">
              <span className="text-slate-400">Amount:</span>
              <span className="text-amber-400 font-bold">
                {Number(edge.attributes.amount_satoshis).toLocaleString()} Satoshis
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Forensic Disclaimer */}
      <div className="p-3 rounded-xl bg-amber-950/30 border border-amber-800/50 space-y-2">
        <div className="flex items-center gap-1.5 text-amber-300 font-semibold text-[11px]">
          <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
          <span>Forensic Attribution Caveat</span>
        </div>
        <p className="text-[11px] text-amber-400/80 leading-relaxed">
          {edge.caveats ||
            'Network-layer observation of an IP does not prove that the IP originated or controlled a Bitcoin transaction. An IP may represent relay/propagation telemetry. Graph co-observation does not establish legal criminal association.'}
        </p>
      </div>

      {/* Copy Edge ID */}
      <button
        onClick={() => handleCopy(edge.id)}
        className="w-full py-2 px-3 rounded-lg bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-300 flex items-center justify-center gap-2 text-xs transition-colors"
      >
        {copied ? (
          <>
            <Check className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-emerald-400 font-semibold">Copied Edge ID</span>
          </>
        ) : (
          <>
            <Copy className="w-3.5 h-3.5" />
            <span>Copy Relationship Identifier</span>
          </>
        )}
      </button>
    </div>
  );
};
