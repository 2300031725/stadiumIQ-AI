import React, { useState, useEffect, useRef } from 'react';
import { API_BASE } from '../config';
import { Mic, MicOff, Volume2, Send, HelpCircle, Sparkles } from 'lucide-react';

interface ChatMessage {
  sender: 'user' | 'assistant' | 'system';
  text: string;
  timestamp: Date;
}

interface ChatPanelProps {
  userRole: string;
  preferredLanguage: string;
  accessibilityNeeded: boolean;
  userLocation: [number, number];
  stadiumState: string;
  onNavigateToCoords: (lat: number, lng: number, name: string) => void;
}

const QUICK_PRESETS: Record<string, string[]> = {
  en: ["Where is Gate 5?", "Nearest wheelchair exit", "Report medical emergency", "Water refill stations"],
  es: ["¿Dónde está la Puerta 5?", "Salida para silla de ruedas", "Reportar emergencia médica", "Estación de agua gratis"],
  fr: ["Où est la porte 5?", "Sortie accessible en fauteuil roulant", "Signaler une urgence médicale", "Où recharger l'eau?"],
  ar: ["أين تقع البوابة 5؟", "مخرج كرسي متحرك", "الإبلاغ عن حالة طوارئ طبية", "محطة مياه مجانية"],
  hi: ["गेट 5 कहाँ है?", "व्हीलचेयर निकास मार्ग", "चिकित्सा आपातकाल रिपोर्ट करें", "पानी भरने का स्टेशन"]
};

export const AIChatPanel: React.FC<ChatPanelProps> = ({
  userRole,
  preferredLanguage,
  accessibilityNeeded,
  userLocation,
  stadiumState,
  onNavigateToCoords
}) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  // Speech Recognition setup
  const recognitionRef = useRef<any>(null);

  useEffect(() => {
    // Add introductory message
    const welcomeText = {
      en: "Hello! I am StadiumIQ AI, your context-aware World Cup 2026 assistant. How can I help you navigate the venue, report issues, or locate amenities?",
      es: "¡Hola! Soy StadiumIQ AI, su asistente inteligente para la Copa Mundial FIFA 2026. ¿Cómo le puedo ayudar a navegar por el estadio, reportar incidentes o localizar servicios?",
      fr: "Bonjour ! Je suis StadiumIQ AI, votre assistant Coupe du Monde 2026. Comment puis-je vous aider ?",
      ar: "مرحباً! أنا مساعدك الذكي لمونديال 2026. كيف يمكنني مساعدتك في الملاحة أو الإبلاغ عن الحالات؟",
      hi: "नमस्ते! मैं StadiumIQ AI हूँ, आपका फीफा विश्व कप 2026 सहायक। मैं आपकी क्या मदद कर सकता हूँ?"
    }[preferredLanguage] || "Hello! I am StadiumIQ AI.";

    setMessages([
      { sender: 'assistant', text: welcomeText, timestamp: new Date() }
    ]);
  }, [preferredLanguage]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Speech Recognition Initialize
  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (SpeechRecognition) {
      const rec = new SpeechRecognition();
      rec.continuous = false;
      rec.interimResults = false;
      rec.lang = preferredLanguage === 'es' ? 'es-ES' : 
                 preferredLanguage === 'fr' ? 'fr-FR' :
                 preferredLanguage === 'hi' ? 'hi-IN' :
                 preferredLanguage === 'ar' ? 'ar-SA' : 'en-US';

      rec.onresult = (event: any) => {
        const text = event.results[0][0].transcript;
        setInput(text);
        setIsListening(false);
      };

      rec.onerror = () => {
        setIsListening(false);
      };

      rec.onend = () => {
        setIsListening(false);
      };

      recognitionRef.current = rec;
    }
  }, [preferredLanguage]);

  const toggleListening = () => {
    if (!recognitionRef.current) {
      alert("Speech recognition is not supported in this browser.");
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      setIsListening(true);
      recognitionRef.current.start();
    }
  };

  // Text-To-Speech (Speech Synthesis) helper
  const speakResponse = (text: string) => {
    if (!window.speechSynthesis) return;
    window.speechSynthesis.cancel(); // stop current reading
    
    const cleanText = text.replace(/[#*`_🚨⚠️]/g, '');
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.lang = preferredLanguage === 'es' ? 'es-ES' : 
                     preferredLanguage === 'fr' ? 'fr-FR' : 
                     preferredLanguage === 'hi' ? 'hi-IN' : 
                     preferredLanguage === 'ar' ? 'ar-SA' : 'en-US';
    
    window.speechSynthesis.speak(utterance);
  };

  const handleSend = async (textToSend: string) => {
    if (!textToSend.trim()) return;

    // Add user message
    const userMsg: ChatMessage = { sender: 'user', text: textToSend, timestamp: new Date() };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);

    try {
      // Connect to FastAPI AI Router
      const response = await fetch(`${API_BASE}/ai/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: textToSend,
          role: userRole,
          language: preferredLanguage,
          lat: userLocation[0],
          lng: userLocation[1],
          accessibility: accessibilityNeeded,
          stadium_state: stadiumState
        })
      });

      const data = await response.json();
      
      const assistantMsg: ChatMessage = {
        sender: 'assistant',
        text: data.response,
        timestamp: new Date()
      };
      
      setMessages((prev) => [...prev, assistantMsg]);
      
      // Auto-read aloud for accessibility users
      if (accessibilityNeeded) {
        speakResponse(data.response);
      }
      
      // Handle navigation triggers from the response (e.g. if coordinates are returned)
      // Since coordinates might be parsed inside, we can extract them for mapping if needed
      // For this demo, let's parse coordinate strings if returned, or we search for tags
      if (textToSend.toLowerCase().includes('gate 5') || textToSend.includes('Puerta 5') || textToSend.includes('porte 5')) {
        onNavigateToCoords(19.4340, -99.1310, "Gate 5 (VIP/ADA)");
      } else if (textToSend.toLowerCase().includes('water') || textToSend.includes('estación de agua') || textToSend.includes('recharger l\'eau')) {
        onNavigateToCoords(19.4332, -99.1318, "Water Refill Station A");
      } else if (textToSend.toLowerCase().includes('medical') || textToSend.includes('emergencia') || textToSend.includes('urgence')) {
        onNavigateToCoords(19.4330, -99.1325, "Primary Medical Center");
      }

    } catch (error) {
      console.error(error);
      setMessages((prev) => [...prev, {
        sender: 'system',
        text: "Error connecting to AI Assistant. Ensure the FastAPI backend is running.",
        timestamp: new Date()
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full rounded-2xl border border-brand-dark/30 overflow-hidden glass-panel shadow-xl">
      {/* Context Badge header */}
      <div className="bg-brand-dark/80 px-4 py-2 border-b border-white/5 flex items-center justify-between text-[11px] text-slate-400">
        <div className="flex items-center gap-1.5 font-semibold text-brand-gold">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Active Context Mode</span>
        </div>
        <div className="flex gap-2">
          <span className="bg-brand-blue/20 text-brand-blue border border-brand-blue/30 px-1.5 py-0.5 rounded capitalize">{userRole}</span>
          <span className="bg-brand-gold/20 text-brand-gold border border-brand-gold/30 px-1.5 py-0.5 rounded uppercase">{preferredLanguage}</span>
          {accessibilityNeeded && <span className="bg-brand-green/20 text-brand-green border border-brand-green/30 px-1.5 py-0.5 rounded">♿ ADA</span>}
        </div>
      </div>

      {/* Messages Window - Accessible dynamic log for screen readers */}
      <div 
        className="flex-1 overflow-y-auto p-4 space-y-3 min-h-[300px]" 
        aria-live="polite" 
        role="log"
      >
        {messages.map((m, idx) => (
          <div key={idx} className={`flex ${m.sender === 'user' ? 'justify-end' : m.sender === 'system' ? 'justify-center' : 'justify-start'}`}>
            <div className={`max-w-[85%] rounded-xl px-3 py-2 text-sm shadow-md leading-relaxed relative group ${
              m.sender === 'user' 
                ? 'bg-brand-blue text-white rounded-tr-none' 
                : m.sender === 'system'
                ? 'bg-brand-red/15 border border-brand-red/30 text-brand-red text-center py-1 rounded-md max-w-full text-xs font-semibold'
                : 'bg-brand-dark text-slate-100 border border-white/5 rounded-tl-none'
            }`}>
              {/* Parse headers/alert styles inside markdown simply */}
              <div className="whitespace-pre-line select-text">
                {m.text}
              </div>

              {/* TTS Read Aloud Icon */}
              {m.sender === 'assistant' && (
                <button 
                  onClick={() => speakResponse(m.text)}
                  className="absolute bottom-1 right-2 opacity-0 group-hover:opacity-100 transition text-slate-400 hover:text-brand-gold p-1"
                  title="Read aloud"
                  aria-label="Read response aloud"
                >
                  <Volume2 className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          </div>
        ))}
        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-brand-dark rounded-xl px-4 py-2.5 rounded-tl-none border border-white/5 flex gap-1.5 items-center">
              <span className="w-2 h-2 rounded-full bg-brand-gold animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-2 h-2 rounded-full bg-brand-gold animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="w-2 h-2 rounded-full bg-brand-gold animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Preset suggestions */}
      <div className="px-4 py-2 border-t border-white/5 flex flex-wrap gap-1.5 bg-brand-navy/30">
        {(QUICK_PRESETS[preferredLanguage] || QUICK_PRESETS.en).map((preset, idx) => (
          <button
            key={idx}
            onClick={() => handleSend(preset)}
            className="text-[10px] bg-slate-800 hover:bg-slate-700 text-slate-300 px-2 py-1 rounded-full border border-slate-700/60 transition flex items-center gap-1 font-medium"
          >
            <HelpCircle className="w-3 h-3 text-brand-gold" />
            {preset}
          </button>
        ))}
      </div>

      {/* Input panel */}
      <div className="p-3 bg-brand-dark/50 border-t border-white/5 flex gap-2">
        <button
          onClick={toggleListening}
          className={`p-2 rounded-lg border flex items-center justify-center transition focus-visible:ring-2 focus-visible:ring-brand-gold outline-none ${
            isListening 
              ? 'bg-red-500/20 border-red-500/30 text-red-500 animate-pulse' 
              : 'bg-slate-800 border-slate-700 text-slate-300 hover:bg-slate-755'
          }`}
          title={isListening ? "Listening..." : "Speak command (Voice Assist)"}
          aria-label={isListening ? "Stop listening to voice command" : "Start listening to voice command"}
        >
          {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
        </button>

        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend(input)}
          placeholder={preferredLanguage === 'es' ? "Escribe un mensaje..." : preferredLanguage === 'fr' ? "Écrivez un message..." : "Type stadium queries..."}
          className="flex-1 glass-input rounded-lg px-3 py-1.5 text-sm focus-visible:ring-2 focus-visible:ring-brand-gold outline-none"
          aria-label="Stadium query message"
        />

        <button
          onClick={() => handleSend(input)}
          className="p-2 bg-brand-gold hover:bg-yellow-600 text-brand-navy rounded-lg transition flex items-center justify-center font-bold focus-visible:ring-2 focus-visible:ring-brand-gold outline-none"
          aria-label="Send message query"
        >
          <Send className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
