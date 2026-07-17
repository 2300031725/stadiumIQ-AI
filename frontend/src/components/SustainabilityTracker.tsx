import React, { useState } from 'react';
import { Leaf, Droplet, Calculator, Compass } from 'lucide-react';

export const SustainabilityTracker: React.FC = () => {
  const [distance, setDistance] = useState<number>(5);
  const [transitMode, setTransitMode] = useState<string>('metro');
  
  // Emission factors: kg of CO2 per km per passenger
  const emissionFactors: Record<string, number> = {
    walk: 0,
    metro: 0.028,
    bus: 0.068,
    rideshare: 0.170,
    car: 0.220
  };

  const currentEmissions = distance * (emissionFactors[transitMode] || 0);
  // Car baseline comparison to calculate savings
  const carEmissions = distance * emissionFactors.car;
  const savedEmissions = Math.max(0, carEmissions - currentEmissions);

  return (
    <div className="rounded-2xl border border-brand-dark/30 overflow-hidden glass-panel p-4 shadow-xl flex flex-col gap-4 text-xs">
      
      {/* Refills & Recycling Info */}
      <div>
        <h3 className="text-sm font-bold text-white flex items-center gap-1.5 mb-2.5">
          <Leaf className="w-4 h-4 text-brand-green" />
          Eco-Friendly Assistant
        </h3>
        <div className="grid grid-cols-2 gap-2 bg-brand-navy/30 p-2 rounded-lg border border-white/5">
          <div className="flex items-start gap-1.5">
            <Droplet className="w-4 h-4 text-brand-blue shrink-0" />
            <div>
              <p className="font-semibold text-slate-200">Water Stations</p>
              <p className="text-[10px] text-slate-400">Bring reusable bottles. Station A & B are located in Level 1 outer corridors.</p>
            </div>
          </div>
          <div className="flex items-start gap-1.5">
            <Compass className="w-4 h-4 text-brand-green shrink-0" />
            <div>
              <p className="font-semibold text-slate-200">Eco-Routes</p>
              <p className="text-[10px] text-slate-400">Use our green walking trails marked on map to bypass busy crowds.</p>
            </div>
          </div>
        </div>
      </div>

      <hr className="border-white/5" />

      {/* Carbon Calculator */}
      <div>
        <h3 className="text-sm font-bold text-white flex items-center gap-1.5 mb-2">
          <Calculator className="w-4 h-4 text-brand-gold" />
          Carbon Footprint Calculator
        </h3>
        <div className="space-y-3">
          <div>
            <label className="text-[11px] text-slate-400 block mb-1">Simulate travel distance (km):</label>
            <input 
              type="number" 
              min="1" 
              max="100"
              value={distance} 
              onChange={(e) => setDistance(Math.max(1, parseInt(e.target.value) || 0))}
              className="w-full glass-input p-2 rounded-lg text-xs" 
            />
          </div>
          <div>
            <label className="text-[11px] text-slate-400 block mb-1">Transit Method Selected:</label>
            <select 
              value={transitMode} 
              onChange={(e) => setTransitMode(e.target.value)}
              className="w-full glass-input p-2 rounded-lg text-xs"
            >
              <option value="walk">🏃 Walking / Bicycle</option>
              <option value="metro">🚇 Azteca Metro Train</option>
              <option value="bus">🚌 Shuttle Bus Loop</option>
              <option value="rideshare">🚗 Uber / Rideshare</option>
              <option value="car">🚘 Personal Gas Vehicle</option>
            </select>
          </div>

          <div className="bg-brand-navy/60 p-3 rounded-lg border border-white/5 space-y-2">
            <div className="flex justify-between items-center text-xs">
              <span className="text-slate-300">Emissions for this trip:</span>
              <span className="font-bold text-white">{currentEmissions.toFixed(2)} kg CO2</span>
            </div>
            
            {transitMode !== 'car' && (
              <div className="flex justify-between items-center text-xs border-t border-white/5 pt-2">
                <span className="text-brand-green font-medium">Offset Savings:</span>
                <span className="font-bold text-brand-green">-{savedEmissions.toFixed(2)} kg CO2</span>
              </div>
            )}
            
            <div className="text-[10px] text-slate-400 italic">
              {transitMode === 'walk' && "Awesome! You are producing 0 carbon emissions."}
              {transitMode === 'metro' && "Great choice! Metro offsets over 85% of carbon compared to private vehicles."}
              {transitMode === 'bus' && "Solid! Shared transit is significantly cleaner than private cars."}
              {transitMode === 'rideshare' && "Consider taking the Azteca Metro to offset an extra 0.7kg of CO2!"}
              {transitMode === 'car' && "Tip: Try transit alternatives to help keep World Cup 2026 sustainable."}
            </div>
          </div>
        </div>
      </div>

    </div>
  );
};
