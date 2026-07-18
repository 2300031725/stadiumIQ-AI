import React, { useState, useEffect } from 'react';
import { StadiumMap } from './components/StadiumMap';
import { AIChatPanel } from './components/AIChatPanel';
import { CrowdStatus } from './components/CrowdStatus';
import { OrganizerDashboard } from './components/OrganizerDashboard';
import { SustainabilityTracker } from './components/SustainabilityTracker';
import { 
  Languages, Eye, Shield, MapPin, 
  ChevronRight, LogOut, Sparkles, Accessibility
} from 'lucide-react';

import { API_BASE } from './config';

export default function App() {
  // Auth state
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
  const [username, setUsername] = useState<string>(localStorage.getItem('username') || '');
  const [userRole, setUserRole] = useState<string>(localStorage.getItem('role') || 'Fan');
  
  // Auth form states
  const [isLoginMode, setIsLoginMode] = useState(true);
  const [formUser, setFormUser] = useState('');
  const [formPass, setFormPass] = useState('');
  const [formRole, setFormRole] = useState('Fan');
  
  // Settings & Accessibility
  const [preferredLanguage, setPreferredLanguage] = useState<string>('en');
  const [accessibilityNeeded, setAccessibilityNeeded] = useState<boolean>(false);
  const [fontSize, setFontSize] = useState<string>('normal'); // normal, large, xlarge
  const [highContrast, setHighContrast] = useState<boolean>(false);

  // Stadium & Navigation states
  const [stadiumState, setStadiumState] = useState<string>('pre_match');
  const [stadiumData, setStadiumData] = useState<any>({});
  const [userLocation, setUserLocation] = useState<[number, number]>([19.4326, -99.1300]); // Gate 2 default
  const [destinationName, setDestinationName] = useState<string>('');
  const [routeCoordinates, setRouteCoordinates] = useState<[number, number][]>([]);
  const [routeSteps, setRouteSteps] = useState<string[]>([]);
  const [routeInfo, setRouteInfo] = useState<any>(null);
  
  // Incidents
  const [incidents, setIncidents] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  // Fetch Stadium Status
  const fetchStadiumStatus = async (stage: string) => {
    setIsLoading(true);
    try {
      const res = await fetch(`${API_BASE}/stadium/status?state=${stage}`);
      const data = await res.json();
      setStadiumData(data);
    } catch (e) {
      console.error("Error fetching stadium data:", e);
    } finally {
      setIsLoading(false);
    }
  };

  // Fetch Incidents
  const fetchIncidents = async () => {
    try {
      const res = await fetch(`${API_BASE}/incidents/list`);
      const data = await res.json();
      setIncidents(data);
    } catch (e) {
      console.error("Error fetching incidents:", e);
    }
  };

  useEffect(() => {
    fetchStadiumStatus(stadiumState);
  }, [stadiumState]);

  useEffect(() => {
    if (token) {
      fetchIncidents();
      const interval = setInterval(fetchIncidents, 10000); // Poll incidents
      return () => clearInterval(interval);
    }
  }, [token]);

  // Auth: Bypass for testing
  const handleBypass = () => {
    localStorage.setItem('token', 'demo-bypass-token');
    localStorage.setItem('username', 'DemoUser');
    localStorage.setItem('role', 'Organizer');
    setToken('demo-bypass-token');
    setUsername('DemoUser');
    setUserRole('Organizer');
  };

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formUser.trim() || !formPass.trim()) return;

    try {
      const endpoint = isLoginMode ? '/auth/login' : '/auth/register';
      const payload = isLoginMode 
        ? { username: formUser, password: formPass }
        : { username: formUser, password: formPass, role: formRole, preferred_language: preferredLanguage, accessibility_needed: accessibilityNeeded };

      const response = await fetch(`${API_BASE}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const data = await response.json();
      if (response.ok) {
        localStorage.setItem('token', data.access_token);
        localStorage.setItem('username', data.username);
        localStorage.setItem('role', data.role);
        setToken(data.access_token);
        setUsername(data.username);
        setUserRole(data.role);
        setPreferredLanguage(data.preferred_language);
        setAccessibilityNeeded(data.accessibility_needed);
      } else {
        alert(data.detail || "Authentication Failed");
      }
    } catch (e) {
      console.error(e);
      alert("Error connecting to auth server.");
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    localStorage.removeItem('role');
    setToken(null);
    setUsername('');
    setUserRole('Fan');
    setRouteCoordinates([]);
    setRouteSteps([]);
    setDestinationName('');
  };

  // Click on map to set user location
  const handleMapClick = (lat: number, lng: number) => {
    setUserLocation([lat, lng]);
  };

  // Route to selected point of interest
  const handleSelectDestination = async (lat: number, lng: number, name: string) => {
    setDestinationName(name);
    try {
      const response = await fetch(`${API_BASE}/navigation/route`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          start_lat: userLocation[0],
          start_lng: userLocation[1],
          end_lat: lat,
          end_lng: lng,
          accessibility: accessibilityNeeded
        })
      });

      const data = await response.json();
      if (response.ok) {
        setRouteCoordinates(data.route_coordinates.map((c: any) => [c[0], c[1]]));
        setRouteSteps(data.steps || []);
        setRouteInfo({
          distance: data.distance_meters,
          mins: data.estimated_mins,
          features: data.accessibility_features
        });
      }
    } catch (e) {
      console.error(e);
    }
  };

  // Role quick toggling for evaluation ease
  const changeRole = (newRole: string) => {
    setUserRole(newRole);
    localStorage.setItem('role', newRole);
  };

  const toggleAccessibility = () => {
    const nextVal = !accessibilityNeeded;
    setAccessibilityNeeded(nextVal);
    // Re-trigger navigation if route active
    if (destinationName && routeCoordinates.length > 0) {
      // Find the last coordinate representing the end destination
      const endC = routeCoordinates[routeCoordinates.length - 1];
      handleSelectDestination(endC[0], endC[1], destinationName);
    }
  };

  if (!token) {
    return (
      <div className="min-h-screen bg-brand-navy flex flex-col items-center justify-center p-4">
        {/* World Cup themed title */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-gold/10 border border-brand-gold/25 text-brand-gold text-xs font-semibold mb-3">
            <Sparkles className="w-3.5 h-3.5" />
            <span>FIFA World Cup 2026 Smart Venues</span>
          </div>
          <h1 className="text-4xl font-extrabold tracking-tight text-white">StadiumIQ <span className="text-brand-gold">AI</span></h1>
          <p className="text-slate-400 text-sm mt-2 max-w-md">
            GenAI Smart Stadium Assistant supporting indoor navigation, congestion analytics, sustainability, and emergency response.
          </p>
        </div>

        {/* Login/Register Form */}
        <div className="w-full max-w-md p-6 rounded-2xl glass-panel shadow-2xl border border-white/5">
          <h2 className="text-xl font-bold text-white mb-4 text-center">
            {isLoginMode ? "Login to Venue Console" : "Create World Cup Fan ID"}
          </h2>
          
          <form onSubmit={handleAuthSubmit} className="space-y-4">
            <div>
              <label className="block text-xs text-slate-400 font-semibold mb-1">Username</label>
              <input
                type="text"
                value={formUser}
                onChange={(e) => setFormUser(e.target.value)}
                className="w-full glass-input p-2.5 rounded-lg text-sm"
                placeholder="e.g. john_doe"
                required
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 font-semibold mb-1">Password</label>
              <input
                type="password"
                value={formPass}
                onChange={(e) => setFormPass(e.target.value)}
                className="w-full glass-input p-2.5 rounded-lg text-sm"
                placeholder="••••••••"
                required
              />
            </div>

            {!isLoginMode && (
              <>
                <div>
                  <label className="block text-xs text-slate-400 font-semibold mb-1">Assigned Role</label>
                  <select
                    value={formRole}
                    onChange={(e) => setFormRole(e.target.value)}
                    className="w-full glass-input p-2.5 rounded-lg text-sm"
                  >
                    <option value="Fan">Fan</option>
                    <option value="Volunteer">Volunteer</option>
                    <option value="Organizer">Event Organizer</option>
                    <option value="Security">Security Staff</option>
                    <option value="Operations">Operations Team</option>
                  </select>
                </div>
                <div className="flex items-center gap-2 py-2">
                  <input
                    type="checkbox"
                    checked={accessibilityNeeded}
                    onChange={(e) => setAccessibilityNeeded(e.target.checked)}
                    id="acc_box"
                    className="rounded bg-slate-800 border-slate-700 text-brand-gold focus:ring-brand-gold"
                  />
                  <label htmlFor="acc_box" className="text-xs text-slate-300 font-semibold flex items-center gap-1">
                    <Accessibility className="w-3.5 h-3.5 text-brand-gold" /> Requires Accessibility Assistance (Wheelchair, elevator paths)
                  </label>
                </div>
              </>
            )}

            <button
              type="submit"
              className="w-full bg-brand-gold hover:bg-yellow-600 text-brand-navy font-bold py-2.5 rounded-lg transition text-sm shadow-md"
            >
              {isLoginMode ? "Sign In" : "Register Fan ID"}
            </button>
          </form>

          <div className="flex flex-col gap-2.5 mt-6 border-t border-white/5 pt-4">
            <button
              onClick={() => setIsLoginMode(!isLoginMode)}
              className="text-xs text-brand-gold hover:underline text-center font-medium"
            >
              {isLoginMode ? "No Fan ID? Create one here" : "Already registered? Login"}
            </button>

            <button
              onClick={handleBypass}
              className="w-full bg-slate-800 hover:bg-slate-750 text-slate-200 py-2 rounded-lg text-xs font-semibold border border-slate-700/50 transition flex items-center justify-center gap-1.5"
            >
              ⚡ Run with Demo Bypass (Organizer Account)
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div 
      className={`min-h-screen flex flex-col font-sans ${highContrast ? 'high-contrast-mode' : 'bg-brand-navy text-slate-100'}`}
      style={{ fontSize: fontSize === 'xlarge' ? '18px' : fontSize === 'large' ? '16px' : '14px' }}
    >
      
      {/* Header bar */}
      <header className="glass-panel border-b border-white/10 px-4 py-3 flex flex-wrap items-center justify-between gap-4 z-[1001] sticky top-0">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-brand-gold to-brand-green flex items-center justify-center font-extrabold text-brand-navy shadow-md">
            IQ
          </div>
          <div>
            <h1 className="text-base font-bold text-white tracking-tight flex items-center gap-1.5">
              StadiumIQ AI
              <span className="text-[10px] bg-brand-green/20 text-brand-green px-1.5 py-0.5 rounded border border-brand-green/30 uppercase font-semibold">FIFA 2026</span>
            </h1>
            <p className="text-[10px] text-slate-400">Smart Operations & Crowd Intelligence Console</p>
          </div>
        </div>

        {/* Global Controls */}
        <div className="flex items-center gap-3 flex-wrap">
          {/* Language Selector */}
          <div className="flex items-center gap-1 bg-brand-dark/60 p-1.5 rounded-lg border border-white/5">
            <Languages className="w-3.5 h-3.5 text-brand-gold" />
            <select
              value={preferredLanguage}
              onChange={(e) => setPreferredLanguage(e.target.value)}
              className="bg-transparent border-none text-[10px] font-bold text-slate-200 focus:ring-0 outline-none cursor-pointer"
            >
              <option value="en">English (EN)</option>
              <option value="es">Español (ES)</option>
              <option value="fr">Français (FR)</option>
              <option value="ar">العربية (AR)</option>
              <option value="hi">हिन्दी (HI)</option>
            </select>
          </div>

          {/* Accessibility Settings */}
          <div className="flex items-center gap-2">
            <button
              onClick={toggleAccessibility}
              className={`p-2 rounded-lg border flex items-center gap-1.5 text-[10px] font-bold transition ${
                accessibilityNeeded 
                  ? 'bg-brand-gold/20 border-brand-gold text-brand-gold' 
                  : 'bg-brand-dark/60 border-white/5 text-slate-400 hover:text-white'
              }`}
              title="Toggle Wheelchair Friendly routing"
              aria-label="Toggle accessible routing"
            >
              <Accessibility className="w-3.5 h-3.5" />
              ♿ ADA Route
            </button>

            <button
              onClick={() => {
                if (fontSize === 'normal') setFontSize('large');
                else if (fontSize === 'large') setFontSize('xlarge');
                else setFontSize('normal');
              }}
              className="p-2 rounded-lg border text-[10px] font-bold bg-brand-dark/60 border-white/5 text-slate-400 hover:text-white transition flex items-center gap-1.5"
              title="Adjust Font Size Scale"
              aria-label="Adjust font size scale"
            >
              <span>A<sup>+</sup></span>
              <span className="text-[8px] uppercase tracking-wider">{fontSize}</span>
            </button>

            <button
              onClick={() => setHighContrast(!highContrast)}
              className={`p-2 rounded-lg border text-xs transition ${
                highContrast 
                  ? 'bg-brand-blue/20 border-brand-blue text-brand-blue' 
                  : 'bg-brand-dark/60 border-white/5 text-slate-400 hover:text-white'
              }`}
              title="Toggle High Contrast Mode"
              aria-label="Toggle high contrast mode"
            >
              <Eye className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="h-4 w-px bg-white/10" />

          {/* Tester Role Quick Switcher */}
          <div className="flex items-center gap-1 bg-brand-dark/60 p-1 rounded-lg border border-white/5">
            <span className="text-[9px] text-slate-400 px-1 font-semibold">Test Role:</span>
            {['Fan', 'Volunteer', 'Organizer'].map(role => (
              <button
                key={role}
                onClick={() => changeRole(role)}
                className={`text-[9px] font-semibold px-2 py-1 rounded transition ${
                  userRole === role 
                    ? 'bg-brand-blue text-white shadow-md' 
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {role}
              </button>
            ))}
          </div>

          {/* Logged in User Indicator */}
          <div className="flex items-center gap-2 pl-2">
            <div className="text-right">
              <p className="text-[10px] font-bold text-white">{username || "DemoUser"}</p>
              <p className="text-[8px] text-slate-400 uppercase font-medium tracking-wider">{userRole}</p>
            </div>
            <button
              onClick={handleLogout}
              className="p-1.5 bg-brand-red/10 border border-brand-red/20 text-brand-red rounded-lg hover:bg-brand-red/20 transition"
              title="Logout"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Grid Layout */}
      <main className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-4 p-4 min-h-0">
        
        {/* Column 1: AI Chat (4 Grid Spans) */}
        <section className="lg:col-span-3 flex flex-col gap-4">
          <AIChatPanel
            userRole={userRole}
            preferredLanguage={preferredLanguage}
            accessibilityNeeded={accessibilityNeeded}
            userLocation={userLocation}
            stadiumState={stadiumState}
            onNavigateToCoords={(lat, lng, name) => handleSelectDestination(lat, lng, name)}
          />
          <CrowdStatus
            stadiumData={stadiumData}
            currentStage={stadiumState}
            onStageChange={setStadiumState}
            isLoading={isLoading}
          />
        </section>

        {/* Column 2: Leaflet Interactive Map & Directions (5 Grid Spans) */}
        <section className="lg:col-span-5 flex flex-col gap-4">
          <div className="flex-1 min-h-[400px]">
            <StadiumMap
              stadiumData={stadiumData}
              routeCoordinates={routeCoordinates}
              incidents={incidents}
              userLocation={userLocation}
              onMapClick={handleMapClick}
              onSelectDestination={handleSelectDestination}
            />
          </div>

          {/* Navigation Directions Cards */}
          {destinationName && (
            <div className="glass-panel p-4 rounded-2xl border border-brand-dark/30 shadow-md">
              <div className="flex justify-between items-start mb-2.5">
                <div>
                  <h3 className="text-xs font-bold text-white flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-brand-gold" />
                    Route to {destinationName}
                  </h3>
                  {routeInfo && (
                    <p className="text-[10px] text-slate-400 mt-0.5">
                      Distance: <strong>{routeInfo.distance}m</strong> • Time: <strong>{routeInfo.mins} mins walk</strong>
                    </p>
                  )}
                </div>
                
                {accessibilityNeeded && routeInfo?.features?.length > 0 && (
                  <div className="flex gap-1 text-[9px] bg-brand-green/10 text-brand-green border border-brand-green/30 px-1.5 py-0.5 rounded font-bold">
                    ♿ Wheelchair Paths Active
                  </div>
                )}
              </div>

              <div className="max-h-[100px] overflow-y-auto space-y-1.5 text-[11px] pr-1">
                {routeSteps.map((step, idx) => (
                  <div key={idx} className="flex gap-1.5 text-slate-300">
                    <ChevronRight className="w-3 h-3 text-brand-gold shrink-0 mt-0.5" />
                    <span>{step}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>

        {/* Column 3: Organizer Command & Eco Calculator (4 Grid Spans) */}
        <section className="lg:col-span-4 flex flex-col gap-4">
          {userRole === 'Organizer' ? (
            <OrganizerDashboard
              stadiumState={stadiumState}
              incidents={incidents}
              onRefreshIncidents={fetchIncidents}
              userLocation={userLocation}
            />
          ) : (
            <div className="rounded-2xl border border-brand-dark/30 overflow-hidden glass-panel p-5 shadow-xl flex-1 flex flex-col items-center justify-center text-center">
              <Shield className="w-12 h-12 text-slate-600 mb-2.5" />
              <h3 className="text-sm font-bold text-white">Organizer Command Console Locked</h3>
              <p className="text-slate-400 text-[11px] mt-1 max-w-xs leading-relaxed">
                You are currently in the <strong>{userRole}</strong> view. Switch the test role selector in the header to <strong>Organizer</strong> to view incident dispatch tables and AI allocations.
              </p>
            </div>
          )}
          <SustainabilityTracker />
        </section>

      </main>

    </div>
  );
}
