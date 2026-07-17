import React from 'react';
import { Users, Clock, Calendar, RefreshCw } from 'lucide-react';

interface CrowdStatusProps {
  stadiumData: any;
  currentStage: string;
  onStageChange: (stage: string) => void;
  isLoading: boolean;
}

export const CrowdStatus: React.FC<CrowdStatusProps> = ({
  stadiumData,
  currentStage,
  onStageChange,
  isLoading
}) => {
  const gates = stadiumData.gates || [];
  const parking = stadiumData.parking || [];
  const summary = stadiumData.summary || {};

  return (
    <div className="rounded-2xl border border-brand-dark/30 overflow-hidden glass-panel p-4 shadow-xl flex flex-col gap-4">
      
      {/* Simulation Controller */}
      <div>
        <div className="flex justify-between items-center mb-2">
          <h3 className="text-sm font-bold text-white flex items-center gap-1.5">
            <RefreshCw className={`w-4 h-4 text-brand-gold ${isLoading ? 'animate-spin' : ''}`} />
            Match Stage Simulator
          </h3>
          <span className="text-[10px] bg-brand-gold/10 text-brand-gold border border-brand-gold/20 px-1.5 py-0.5 rounded font-medium capitalize">
            {currentStage.replace('_', ' ')}
          </span>
        </div>
        
        <div className="grid grid-cols-3 gap-1.5 bg-brand-navy/60 p-1 rounded-lg border border-white/5">
          {[
            { id: "pre_match", label: "Pre-Match Entry" },
            { id: "live_match", label: "During Match" },
            { id: "exit", label: "Post-Match Exit" }
          ].map((stage) => (
            <button
              key={stage.id}
              onClick={() => onStageChange(stage.id)}
              className={`text-[10px] font-semibold py-1.5 rounded transition ${
                currentStage === stage.id
                  ? 'bg-brand-gold text-brand-navy'
                  : 'text-slate-400 hover:text-white hover:bg-white/5'
              }`}
            >
              {stage.label}
            </button>
          ))}
        </div>
      </div>

      <hr className="border-white/5" />

      {/* Stadium Summary Stats */}
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-brand-navy/40 p-2.5 rounded-lg border border-white/5">
          <p className="text-[10px] text-slate-400">Match Overview</p>
          <p className="text-xs font-bold text-white mt-0.5">{summary.match_info || "FIFA Group Stage"}</p>
        </div>
        <div className="bg-brand-navy/40 p-2.5 rounded-lg border border-white/5">
          <p className="text-[10px] text-slate-400">Attendees inside</p>
          <p className="text-xs font-bold text-white mt-0.5 flex items-center gap-1">
            <Users className="w-3.5 h-3.5 text-brand-blue" />
            {summary.active_attendees?.toLocaleString() || "82,450"}
          </p>
        </div>
      </div>

      {/* Live Gate Congestion Bars */}
      <div>
        <h4 className="text-xs font-semibold text-brand-gold mb-2.5 flex items-center gap-1">
          <Clock className="w-3.5 h-3.5" /> Entry Gate Congestion
        </h4>
        <div className="space-y-2.5">
          {gates.map((g: any) => {
            const isHigh = g.congestion > 80;
            const isMed = g.congestion > 50 && g.congestion <= 80;
            const barColor = isHigh ? 'bg-red-500' : isMed ? 'bg-amber-500' : 'bg-emerald-500';
            const textColor = isHigh ? 'text-red-400 font-bold' : isMed ? 'text-amber-400 font-medium' : 'text-emerald-400';
            
            return (
              <div key={g.id} className="text-xs">
                <div className="flex justify-between items-center text-[11px] mb-1">
                  <span className="text-slate-300 font-medium">{g.name}</span>
                  <span className={`text-[10px] ${textColor}`}>
                    {g.congestion}% ({g.wait_time_mins}m wait)
                  </span>
                </div>
                <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-white/5">
                  <div 
                    className={`h-full rounded-full transition-all duration-500 ${barColor}`} 
                    style={{ width: `${g.congestion}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Parking Availability */}
      <div>
        <h4 className="text-xs font-semibold text-brand-blue mb-2 flex items-center gap-1">
          <Calendar className="w-3.5 h-3.5" /> Parking Slot Availability
        </h4>
        <div className="grid grid-cols-2 gap-2">
          {parking.map((p: any) => {
            const availRatio = p.available_slots / p.total_slots;
            const borderCol = availRatio < 0.15 ? 'border-red-500/30' : 'border-white/5';
            return (
              <div key={p.id} className={`bg-brand-navy/30 p-2 rounded-lg border ${borderCol}`}>
                <p className="text-[10px] text-slate-400 truncate">{p.name}</p>
                <p className="text-xs font-bold text-white mt-1">{p.available_slots} / {p.total_slots} left</p>
                <p className="text-[9px] text-slate-400 mt-0.5">{p.occupancy_percent}% occupied</p>
              </div>
            );
          })}
        </div>
      </div>

    </div>
  );
};
