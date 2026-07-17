import React, { useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';

// Setup Map Center (Aztec Stadium)
const CENTER_LAT = 19.4326;
const CENTER_LNG = -99.1332;

// Custom Leaflet helper to update map view when props change
const MapController = ({ center, zoom }: { center: [number, number]; zoom: number }) => {
  const map = useMap();
  useEffect(() => {
    map.setView(center, zoom);
  }, [center, zoom, map]);
  return null;
};

// Custom SVG Icons Generator to avoid asset path errors and create stunning visual cues
const createSvgIcon = (color: string, iconChar: string, isEmergency = false) => {
  const pulsingClass = isEmergency ? 'animate-ping' : '';
  const html = `
    <div class="relative flex items-center justify-center w-8 h-8 rounded-full shadow-lg border border-white/20" style="background-color: ${color};">
      ${isEmergency ? `<div class="absolute inset-0 rounded-full bg-red-500 opacity-75 ${pulsingClass}"></div>` : ''}
      <span class="relative text-white font-bold text-xs select-none">${iconChar}</span>
    </div>
  `;
  return L.divIcon({
    html,
    className: 'custom-leaflet-icon',
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    popupAnchor: [0, -16]
  });
};

interface MapProps {
  stadiumData: any;
  routeCoordinates: [number, number][];
  incidents: any[];
  userLocation: [number, number];
  onMapClick: (lat: number, lng: number) => void;
  onSelectDestination: (lat: number, lng: number, name: string) => void;
}

export const StadiumMap: React.FC<MapProps> = ({
  stadiumData,
  routeCoordinates,
  incidents,
  userLocation,
  onMapClick,
  onSelectDestination
}) => {

  // Create markers list dynamically
  const gates = stadiumData.gates || [];
  const food = stadiumData.food_courts || [];
  const restrooms = stadiumData.restrooms || [];
  const medical = stadiumData.medical_centers || [];
  const transit = stadiumData.transit || [];
  const eco = stadiumData.eco_stations || [];

  return (
    <div className="w-full h-full relative rounded-2xl overflow-hidden shadow-2xl border border-brand-dark/30 dark-map">
      {/* Map instructions floating card */}
      <div className="absolute top-4 left-4 z-[1000] glass-panel p-3 rounded-lg text-xs max-w-xs shadow-md pointer-events-none">
        <p className="font-semibold text-brand-gold">📍 Interactive Stadium Map</p>
        <p className="text-slate-300 mt-1">
          • Click anywhere to set your location.<br />
          • Click any POI pin to route from your location.
        </p>
      </div>

      <MapContainer
        center={[CENTER_LAT, CENTER_LNG]}
        zoom={16}
        scrollWheelZoom={true}
        className="w-full h-full"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <MapController center={userLocation || [CENTER_LAT, CENTER_LNG]} zoom={17} />

        {/* Map Click Listener Component */}
        <MapEventsHandler onMapClick={onMapClick} />

        {/* User Current Location Marker */}
        <Marker
          position={userLocation}
          icon={createSvgIcon('#3b82f6', '👤')}
        >
          <Popup>
            <div className="text-xs">
              <p className="font-bold text-brand-blue">Your Location</p>
              <p className="text-slate-400">Lat: {userLocation[0].toFixed(5)}, Lng: {userLocation[1].toFixed(5)}</p>
            </div>
          </Popup>
        </Marker>

        {/* Gates Markers */}
        {gates.map((g: any) => {
          // Color depends on congestion: green (<50), yellow (50-80), red (>80)
          const color = g.congestion > 80 ? '#ef4444' : g.congestion > 50 ? '#f59e0b' : '#10b981';
          return (
            <Marker
              key={g.id}
              position={[g.lat, g.lng]}
              icon={createSvgIcon(color, '🚪')}
            >
              <Popup>
                <div className="p-1">
                  <h4 className="font-bold text-white text-sm">{g.name}</h4>
                  <p className="text-xs text-slate-300 mt-1">Congestion: <span className="font-semibold" style={{ color }}>{g.congestion}%</span></p>
                  <p className="text-xs text-slate-300">Wait Time: <span className="font-semibold">{g.wait_time_mins} mins</span></p>
                  <p className="text-xs text-slate-400 mt-1">{g.accessibility ? '♿ Wheelchair Accessible' : '⚠️ Stairs Only'}</p>
                  <button
                    onClick={() => onSelectDestination(g.lat, g.lng, g.name)}
                    className="mt-2 w-full text-center text-xs py-1 px-2 rounded bg-brand-gold hover:bg-yellow-600 text-brand-navy font-semibold transition"
                  >
                    Route Here
                  </button>
                </div>
              </Popup>
            </Marker>
          );
        })}

        {/* Food Courts */}
        {food.map((f: any) => (
          <Marker
            key={f.id}
            position={[f.lat, f.lng]}
            icon={createSvgIcon('#f97316', '🍔')}
          >
            <Popup>
              <div className="p-1">
                <h4 className="font-bold text-white text-sm">{f.name}</h4>
                <p className="text-xs text-slate-300 mt-1">Wait Time: {f.wait_time_mins} mins</p>
                <div className="flex gap-2 mt-1">
                  {f.vegetarian && <span className="text-[10px] bg-green-500/20 text-green-400 px-1.5 py-0.5 rounded">🥗 Veg</span>}
                  {f.eco_friendly && <span className="text-[10px] bg-emerald-500/20 text-emerald-400 px-1.5 py-0.5 rounded">🌱 Eco</span>}
                </div>
                <button
                  onClick={() => onSelectDestination(f.lat, f.lng, f.name)}
                  className="mt-2 w-full text-center text-xs py-1 px-2 rounded bg-brand-gold hover:bg-yellow-600 text-brand-navy font-semibold transition"
                >
                  Route Here
                </button>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Restrooms */}
        {restrooms.map((r: any) => (
          <Marker
            key={r.id}
            position={[r.lat, r.lng]}
            icon={createSvgIcon('#06b6d4', 'WC')}
          >
            <Popup>
              <div className="p-1">
                <h4 className="font-bold text-white text-sm">{r.name}</h4>
                <p className="text-xs text-slate-300 mt-1">Wait Time: {r.wait_time_mins} mins</p>
                <p className="text-xs text-slate-400 mt-0.5">{r.accessibility ? '♿ Wheelchair Accessible' : '⚠️ No Elevators'}</p>
                <button
                  onClick={() => onSelectDestination(r.lat, r.lng, r.name)}
                  className="mt-2 w-full text-center text-xs py-1 px-2 rounded bg-brand-gold hover:bg-yellow-600 text-brand-navy font-semibold transition"
                >
                  Route Here
                </button>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Medical Center */}
        {medical.map((m: any) => (
          <Marker
            key={m.id}
            position={[m.lat, m.lng]}
            icon={createSvgIcon('#ef4444', '➕')}
          >
            <Popup>
              <div className="p-1">
                <h4 className="font-bold text-white text-sm">{m.name}</h4>
                <p className="text-xs text-slate-300">Open 24/7 • Trauma & First Aid</p>
                <button
                  onClick={() => onSelectDestination(m.lat, m.lng, m.name)}
                  className="mt-2 w-full text-center text-xs py-1 px-2 rounded bg-brand-gold hover:bg-yellow-600 text-brand-navy font-semibold transition"
                >
                  Route Here
                </button>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Transit */}
        {transit.map((t: any) => (
          <Marker
            key={t.id}
            position={[t.lat, t.lng]}
            icon={createSvgIcon('#8b5cf6', t.type === 'metro' ? '🚇' : '🚌')}
          >
            <Popup>
              <div className="p-1">
                <h4 className="font-bold text-white text-sm">{t.name}</h4>
                <p className="text-xs text-slate-300 capitalize">Type: {t.type}</p>
                <p className="text-xs text-slate-300">Congestion: {t.congestion}%</p>
                <p className="text-xs text-slate-400">Intervals: Every {t.frequency_mins} mins</p>
                <button
                  onClick={() => onSelectDestination(t.lat, t.lng, t.name)}
                  className="mt-2 w-full text-center text-xs py-1 px-2 rounded bg-brand-gold hover:bg-yellow-600 text-brand-navy font-semibold transition"
                >
                  Route Here
                </button>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Eco Stations */}
        {eco.map((e: any) => (
          <Marker
            key={e.id}
            position={[e.lat, e.lng]}
            icon={createSvgIcon('#10b981', e.name.includes('Water') ? '💧' : '♻️')}
          >
            <Popup>
              <div className="p-1">
                <h4 className="font-bold text-white text-sm">{e.name}</h4>
                <p className="text-xs text-slate-300">{e.name.includes('Water') ? 'Free Drinking Water Refill' : 'Recycling & Compost station'}</p>
                <button
                  onClick={() => onSelectDestination(e.lat, e.lng, e.name)}
                  className="mt-2 w-full text-center text-xs py-1 px-2 rounded bg-brand-gold hover:bg-yellow-600 text-brand-navy font-semibold transition"
                >
                  Route Here
                </button>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Incidents Overlays (flashing emergency markers) */}
        {incidents.filter((inc) => inc.status !== 'resolved').map((inc: any) => (
          <Marker
            key={inc.id}
            position={[inc.lat, inc.lng]}
            icon={createSvgIcon('#ef4444', '🚨', true)}
          >
            <Popup>
              <div className="p-1">
                <h4 className="font-bold text-red-500 text-sm">🚨 Emergency Incident</h4>
                <p className="text-xs text-white font-semibold mt-1 capitalize">Severity: {inc.severity}</p>
                <p className="text-xs text-slate-300 mt-1">{inc.description}</p>
                <p className="text-xs text-slate-400 mt-0.5">Location: {inc.location_name}</p>
                <p className="text-[10px] text-slate-400 mt-1">Status: {inc.status}</p>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Navigation Route Line */}
        {routeCoordinates && routeCoordinates.length > 1 && (
          <Polyline
            positions={routeCoordinates}
            color="#f59e0b"
            weight={5}
            opacity={0.8}
            dashArray="10, 10"
          />
        )}
      </MapContainer>
    </div>
  );
};

// Event hook inside leaflet context to capture clicks on tiles/base map
const MapEventsHandler = ({ onMapClick }: { onMapClick: (lat: number, lng: number) => void }) => {
  useMapEvents({
    click(e) {
      onMapClick(e.latlng.lat, e.latlng.lng);
    }
  });
  return null;
};
