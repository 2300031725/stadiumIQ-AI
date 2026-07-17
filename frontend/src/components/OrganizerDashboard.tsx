import React, { useState, useEffect } from 'react';
import { ShieldAlert, Award, UserCheck, Flame, Send, Check } from 'lucide-react';

interface Incident {
  id: string;
  description: string;
  category: string;
  severity: string;
  location_name: string;
  lat: number;
  lng: number;
  status: string;
  volunteer_assigned: string | null;
  created_at: string;
}

interface Volunteer {
  id: string;
  name: string;
  role: string;
  location: string;
  status: string;
}

interface Recommendation {
  id: string;
  target_location: string;
  volunteers_needed: number;
  priority: string;
  reason: string;
}

interface OrganizerProps {
  stadiumState: string;
  incidents: Incident[];
  onRefreshIncidents: () => void;
  userLocation: [number, number];
}

export const OrganizerDashboard: React.FC<OrganizerProps> = ({
  stadiumState,
  incidents,
  onRefreshIncidents,
  userLocation
}) => {
  const [volunteers, setVolunteers] = useState<Volunteer[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [selectedIncident, setSelectedIncident] = useState<string>('');
  const [selectedVolunteer, setSelectedVolunteer] = useState<string>('');
  const [isDispatching, setIsDispatching] = useState(false);

  // New Incident Manual State
  const [newDesc, setNewDesc] = useState('');
  const [newCat, setNewCat] = useState('medical');
  const [newSev, setNewSev] = useState('medium');
  const [newLocName, setNewLocName] = useState('Gate 3 Corridor');
  const [isReporting, setIsReporting] = useState(false);

  const fetchVolunteers = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/v1/volunteers/list');
      const data = await res.json();
      setVolunteers(data);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchRecommendations = async () => {
    try {
      const res = await fetch(`http://localhost:8000/api/v1/volunteers/recommendations?stadium_state=${stadiumState}`);
      const data = await res.json();
      setRecommendations(data.recommendations || []);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchVolunteers();
    fetchRecommendations();
  }, [stadiumState, incidents]);

  const handleDispatch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedIncident || !selectedVolunteer) return;
    setIsDispatching(true);
    try {
      const response = await fetch(`http://localhost:8000/api/v1/incidents/${selectedIncident}/dispatch?volunteer_name=${encodeURIComponent(selectedVolunteer)}`, {
        method: 'POST'
      });
      if (response.ok) {
        onRefreshIncidents();
        setSelectedIncident('');
        setSelectedVolunteer('');
        alert("Volunteer Dispatched Successfully!");
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsDispatching(false);
    }
  };

  const handleResolve = async (incidentId: string) => {
    try {
      const response = await fetch(`http://localhost:8000/api/v1/incidents/${incidentId}/resolve`, {
        method: 'POST'
      });
      if (response.ok) {
        onRefreshIncidents();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleReportIncident = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newDesc.trim()) return;
    setIsReporting(true);
    try {
      // Use current user location or stadium center
      const response = await fetch('http://localhost:8000/api/v1/incidents/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          description: newDesc,
          category: newCat,
          severity: newSev,
          location_name: newLocName,
          lat: userLocation[0] || 19.4326,
          lng: userLocation[1] || -99.1332
        })
      });
      if (response.ok) {
        setNewDesc('');
        setNewLocName('Gate 3 Corridor');
        onRefreshIncidents();
        alert("Incident Reported!");
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsReporting(false);
    }
  };

  return (
    <div className="rounded-2xl border border-brand-dark/30 overflow-hidden glass-panel p-4 shadow-xl flex flex-col gap-4 text-xs">
      
      {/* AI Recommendations */}
      <div>
        <h3 className="text-sm font-bold text-white flex items-center gap-1.5 mb-2">
          <Award className="w-4 h-4 text-brand-gold animate-pulse" />
          GenAI Dispatch Allocation
        </h3>
        <div className="space-y-2 max-h-[160px] overflow-y-auto pr-1">
          {recommendations.map((rec) => {
            const prioColor = rec.priority === 'CRITICAL' ? 'text-red-500 bg-red-500/10' : 
                             rec.priority === 'HIGH' ? 'text-orange-400 bg-orange-400/10' : 'text-slate-400 bg-slate-400/10';
            return (
              <div key={rec.id} className="p-2 bg-brand-navy/55 border border-white/5 rounded-lg">
                <div className="flex justify-between items-center">
                  <span className="font-bold text-slate-200">{rec.target_location}</span>
                  <span className={`text-[9px] px-1.5 py-0.5 rounded font-bold uppercase ${prioColor}`}>{rec.priority}</span>
                </div>
                <p className="text-[10px] text-slate-400 mt-1">{rec.reason}</p>
                <div className="mt-1.5 flex justify-between items-center text-[10px] text-slate-300">
                  <span>Reassign: <strong className="text-brand-gold">{rec.volunteers_needed} staff</strong></span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <hr className="border-white/5" />

      {/* Manual Dispatch Form */}
      <div>
        <h3 className="text-sm font-bold text-white mb-2">Assign Volunteer</h3>
        <form onSubmit={handleDispatch} className="space-y-2">
          <div>
            <select
              value={selectedIncident}
              onChange={(e) => setSelectedIncident(e.target.value)}
              className="w-full glass-input p-2 rounded-lg text-xs"
              required
            >
              <option value="">-- Select Active Incident --</option>
              {incidents.filter(i => i.status === 'reported').map(i => (
                <option key={i.id} value={i.id}>
                  [{i.category.toUpperCase()}] {i.description.substring(0, 20)}... ({i.location_name})
                </option>
              ))}
            </select>
          </div>
          <div>
            <select
              value={selectedVolunteer}
              onChange={(e) => setSelectedVolunteer(e.target.value)}
              className="w-full glass-input p-2 rounded-lg text-xs"
              required
            >
              <option value="">-- Select Available Volunteer --</option>
              {volunteers.map(v => (
                <option key={v.id} value={v.name}>{v.name} ({v.role} - {v.location})</option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            disabled={isDispatching}
            className="w-full bg-brand-blue hover:bg-blue-600 text-white font-bold py-2 rounded-lg transition"
          >
            {isDispatching ? "Dispatching..." : "Confirm Dispatch"}
          </button>
        </form>
      </div>

      <hr className="border-white/5" />

      {/* Incident Log */}
      <div>
        <h3 className="text-sm font-bold text-white flex items-center gap-1.5 mb-2">
          <ShieldAlert className="w-4 h-4 text-brand-red" />
          Active Incident Log
        </h3>
        <div className="space-y-2 max-h-[160px] overflow-y-auto pr-1">
          {incidents.length === 0 ? (
            <p className="text-[10px] text-slate-500 italic text-center py-2">No incidents reported</p>
          ) : (
            incidents.map((inc) => (
              <div key={inc.id} className="p-2 bg-slate-900/60 border border-white/5 rounded-lg flex flex-col gap-1.5">
                <div className="flex justify-between items-start">
                  <div>
                    <span className="font-bold text-slate-200 capitalize">[{inc.category}]</span>
                    <span className="text-[9px] text-slate-500 ml-2">{new Date(inc.created_at).toLocaleTimeString()}</span>
                  </div>
                  <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold capitalize ${
                    inc.status === 'resolved' ? 'bg-green-500/10 text-green-400' :
                    inc.status === 'dispatched' ? 'bg-blue-500/10 text-blue-400' : 'bg-red-500/10 text-red-400'
                  }`}>
                    {inc.status}
                  </span>
                </div>
                <p className="text-[10px] text-slate-300">{inc.description}</p>
                <p className="text-[9px] text-slate-400 font-medium">📍 {inc.location_name}</p>
                
                {inc.volunteer_assigned && (
                  <p className="text-[10px] text-slate-400 font-semibold flex items-center gap-1">
                    <UserCheck className="w-3 h-3 text-brand-blue" />
                    Assigned: {inc.volunteer_assigned}
                  </p>
                )}

                {inc.status !== 'resolved' && (
                  <button
                    onClick={() => handleResolve(inc.id)}
                    className="self-end mt-1 px-2 py-1 rounded bg-brand-green/20 hover:bg-brand-green/30 text-brand-green text-[9px] font-bold flex items-center gap-1 transition"
                  >
                    <Check className="w-2.5 h-2.5" /> Resolve
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      </div>

      <hr className="border-white/5" />

      {/* Manual Report Emergency */}
      <div>
        <h3 className="text-sm font-bold text-white flex items-center gap-1.5 mb-2">
          <Flame className="w-4 h-4 text-brand-red animate-pulse" />
          Report Emergency/Incident
        </h3>
        <form onSubmit={handleReportIncident} className="space-y-2">
          <input
            type="text"
            placeholder="Incident Description..."
            value={newDesc}
            onChange={(e) => setNewDesc(e.target.value)}
            className="w-full glass-input p-2 rounded-lg text-xs"
            required
          />
          <div className="grid grid-cols-2 gap-2">
            <select
              value={newCat}
              onChange={(e) => setNewCat(e.target.value)}
              className="glass-input p-1.5 rounded-lg text-xs"
            >
              <option value="medical">Medical</option>
              <option value="security">Security</option>
              <option value="crowd">Crowd</option>
              <option value="structure">Structure</option>
            </select>
            <select
              value={newSev}
              onChange={(e) => setNewSev(e.target.value)}
              className="glass-input p-1.5 rounded-lg text-xs"
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
          </div>
          <input
            type="text"
            placeholder="Location detail (e.g. Gate 3 Outer)"
            value={newLocName}
            onChange={(e) => setNewLocName(e.target.value)}
            className="w-full glass-input p-2 rounded-lg text-xs"
            required
          />
          <button
            type="submit"
            disabled={isReporting}
            className="w-full bg-brand-red/90 hover:bg-brand-red text-white py-1.5 rounded-lg font-bold transition flex items-center justify-center gap-1.5"
          >
            <Send className="w-3.5 h-3.5" /> Submit Emergency
          </button>
        </form>
      </div>

    </div>
  );
};
