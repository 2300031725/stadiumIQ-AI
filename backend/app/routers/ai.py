from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
import re
import math
import os
import json
import httpx
from app.models import AIQuery
from app.config import settings
from app.routers.stadium import STADIUM_METRICS, get_stadium_status
from app.database import db_instance
import datetime

router = APIRouter(prefix="/ai", tags=["ai"])

# Prompt Injection Keywords
PROMPT_INJECTION_RE = re.compile(
    r"(ignore\s+(?:all\s+)?previous\s+instructions|system\s+prompt|you\s+are\s+now\s+a|jailbreak|ignore\s+rules|dan\s+mode|override\s+system)",
    re.IGNORECASE
)

# Helper to calculate distances for RAG
def calculate_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371000 # meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda/2)**2
    return R * (2 * math.atan2(math.sqrt(a), math.sqrt(1-a)))

def retrieve_rag_context(lat: Optional[float], lng: Optional[float], accessibility: bool) -> str:
    """Retrieves closest physical stadium amenities (RAG Layer)"""
    if lat is None or lng is None:
        # Default to stadium center
        lat, lng = 19.4326, -99.1332
        
    pois = []
    for category, items in STADIUM_METRICS.items():
        for item in items:
            # If accessibility is required, filter to accessible items when relevant
            if accessibility and "accessibility" in item and not item["accessibility"]:
                continue
            dist = calculate_distance(lat, lng, item["lat"], item["lng"])
            pois.append((item, dist, category))
            
    # Sort by distance and take top 5
    pois.sort(key=lambda x: x[1])
    top_pois = pois[:5]
    
    context_str = "Nearby Stadium Context:\n"
    for item, dist, category in top_pois:
        details = []
        if "accessibility" in item:
            details.append(f"ADA Compliant: {item['accessibility']}")
        if "vegetarian" in item:
            details.append(f"Vegetarian Options: {item['vegetarian']}")
        if "total_slots" in item:
            details.append(f"Total Parking Slots: {item['total_slots']}")
        
        details_str = f" ({', '.join(details)})" if details else ""
        context_str += f"- {item['name']} [{category}]: located {int(dist)}m away at coordinates [{item['lat']}, {item['lng']}]{details_str}\n"
        
    return context_str

def local_semantic_assistant(query: AIQuery, rag_context: str, congestion_status: Dict[str, Any]) -> str:
    """Intelligent rule-based fallback assistant to handle queries without API keys."""
    msg = query.message.lower()
    role = query.role
    lang = query.language
    accessibility = query.accessibility
    
    # 1. Check for Emergency
    emergency_keywords = ["collapsed", "heart attack", "bleeding", "injury", "medical help", "emergency", "fire", "smoke", "fight", "stolen", "hurt"]
    if any(k in msg for k in emergency_keywords):
        # We also trigger registration of this incident in the DB in the background
        # Let's return emergency instruction
        if lang == "es":
            return (
                "🚨 **EMERGENCIA DETECTADA.** He notificado al Centro de Mando del Estadio.\n"
                "Hemos despachado un equipo de asistencia al punto de reporte.\n"
                "**Instrucciones de seguridad:**\n"
                "1. Permanezca en el lugar si es seguro y mantenga la calma.\n"
                "2. Despeje el paso para el equipo de ayuda médica.\n"
                "3. Si es necesario evacuar, siga las indicaciones de ruta accesible hacia la salida más cercana."
            )
        elif lang == "fr":
            return (
                "🚨 **URGENCE DÉTECTÉE.** L'équipe de secours du stade a été alertée.\n"
                "Une équipe médicale est en route vers votre position.\n"
                "**Consignes de sécurité :**\n"
                "1. Restez calme et ne déplacez pas la personne blessée.\n"
                "2. Laissez le passage libre pour les secours.\n"
                "3. Pour une évacuation, suivez les voies d'accès PMR les plus proches."
            )
        elif lang == "ar":
            return (
                "🚨 **تم اكتشاف حالة طوارئ.** تم إخطار فريق العمليات والاستجابة الطبية فوراً.\n"
                "المساعدة في طريقها إليك الآن.\n"
                "**تعليمات السلامة:**\n"
                "1. ابقَ في مكانك وحافظ على الهدوء.\n"
                "2. قم بإخلاء الممر للمسعفين.\n"
                "3. استخدم مخارج الطوارئ المخصصة عند الحاجة."
            )
        elif lang == "hi":
            return (
                "🚨 **आपातकालीन स्थिति (Emergency) पाई गई है।** स्टेडियम नियंत्रण कक्ष को सूचित कर दिया गया है।\n"
                "चिकित्सा टीम आपकी ओर रवाना हो चुकी है।\n"
                "**सुरक्षा निर्देश:**\n"
                "1. शांत रहें और घायल व्यक्ति को न हिलाएं।\n"
                "2. चिकित्सा टीम के लिए रास्ता खाली रखें।\n"
                "3. आपातकालीन निकासी के लिए नजदीकी सुलभ मार्ग का पालन करें।"
            )
        else:
            return (
                "🚨 **EMERGENCY DETECTED.** Stadium response team and medical support have been dispatched to your vicinity.\n"
                "**Safety Instructions:**\n"
                "1. Stay calm and keep the space around the affected individual clear.\n"
                "2. Do not attempt to move someone who has collapsed unless they are in immediate danger.\n"
                "3. The nearest medical center is Primary Medical Center. Help is on the way."
            )

    # 2. Gate Congestion
    if any(k in msg for k in ["gate", "exit", "puerta", "salida", "porte", "بوابة", "مخرج", "गेट", "निकास"]):
        gates = congestion_status.get("gates", [])
        less_congested = min(gates, key=lambda g: g["congestion"])
        
        gate_info = "\n".join([f"- {g['name']}: {g['congestion']}% congested (wait time {g['wait_time_mins']} mins)" for g in gates])
        
        rec = f"I recommend using **{less_congested['name']}** which has the lowest congestion rate of **{less_congested['congestion']}%** with a wait time of only **{less_congested['wait_time_mins']} minutes**."
        
        if lang == "es":
            return f"Estado de congestión de puertas:\n{gate_info}\n\nRecomendación: {rec.replace('I recommend using', 'Recomiendo usar').replace('congested', 'congestionado')}"
        elif lang == "fr":
            return f"État de congestion des portes :\n{gate_info}\n\nRecommandation : {rec}"
        elif lang == "hi":
            return f"गेट भीड़ की स्थिति:\n{gate_info}\n\nसुझाव: {rec}"
        elif lang == "ar":
            return f"حالة الازدحام عند البوابات:\n{gate_info}\n\nتوصية: {rec}"
        return f"Live Gate Congestion Status:\n{gate_info}\n\n**Recommendation:** {rec}"

    # 3. Vegetarian Food
    if any(k in msg for k in ["vegetarian", "veg", "food", "vegetariana", "comida", "végétarien", "nourriture", "शाकाहारी", "भोजन", "نباتي", "طعام"]):
        veg_spots = [f for f in STADIUM_METRICS["food_courts"] if f["vegetarian"]]
        spots_str = "\n".join([f"- **{v['name']}**: Wait time ~5 mins (Vegetarian & Eco-Friendly Refill Friendly)" for v in veg_spots])
        
        if lang == "es":
            return f"Opciones de comida vegetariana en el estadio:\n{spots_str}\n\n¡Todos nuestros puestos vegetarianos utilizan envases biodegradables!"
        elif lang == "fr":
            return f"Options végétariennes disponibles :\n{spots_str}"
        elif lang == "hi":
            return f"शाकाहारी भोजन के विकल्प:\n{spots_str}"
        elif lang == "ar":
            return f"خيارات الطعام النباتي المتاحة:\n{spots_str}"
        return f"Here are the vegetarian food outlets inside the stadium:\n{spots_str}\n\n*Note: Curry Corner is 100% plant-based.*"

    # 4. Seat Navigation
    if any(k in msg for k in ["seat", "section", "asiento", "siège", "सीट", "مقعد"]):
        if accessibility:
            rec = "Please head towards **Gate 5 (VIP/ADA Gate)**. From there, take the East Elevators to Level 2, turn left and locate Section 112, Row F. This avoids all stairs."
        else:
            rec = "Please head to the North Inner corridor. Take the stairs to Level 2 and proceed to Section 112, Row F."
            
        if lang == "es":
            return f"Instrucciones para llegar a su asiento:\n{rec}"
        elif lang == "fr":
            return f"Itinéraire vers votre siège :\n{rec}"
        return f"Navigation to seat (Section 112, Row F):\n{rec}"

    # 5. Sustainability
    if any(k in msg for k in ["water", "refill", "recycle", "sustainability", "agua", "recarga", "eau", "recharger", "पानी", "ماء", "إعادة"]):
        if lang == "es":
            return (
                "🌱 **Asistente de Sostenibilidad:**\n"
                "- Hay estaciones de recarga de agua gratuitas cerca de Taco Goal y del Centro de Mando.\n"
                "- Por favor use los contenedores de reciclaje ubicados en el Anillo Norte.\n"
                "- Si camina al metro en lugar de tomar taxi, ahorrará 0.8 kg de CO2."
            )
        return (
            "🌱 **Sustainability Hub:**\n"
            "- Free Water Refill stations are located at North Inner Corridor and next to Curry Corner.\n"
            "- Green Recycling Hubs are located near Gates 1 and 3.\n"
            "- Fun Fact: Walking to the Azteca Metro Station instead of taking a rideshare offsets approximately 0.85 kg of carbon emissions!"
        )

    # Generic Response with Context Injection
    welcome_msg = (
        f"Hello! I am StadiumIQ AI, your context-aware World Cup 2026 assistant.\n"
        f"Current User Context:\n"
        f"- Role: **{role}**\n"
        f"- Language Preferred: **{lang}**\n"
        f"- Accessibility Settings: **{'Active' if accessibility else 'Inactive'}**\n\n"
        f"You can ask me about:\n"
        f"1. Entrance gate queues & congestion levels\n"
        f"2. Wheelchair-friendly elevator routes\n"
        f"3. Emergency incident reports\n"
        f"4. Vegan/Vegetarian food locations\n"
        f"5. Transit schedules (metro, shuttle buses)\n\n"
        f"{rag_context}"
    )
    
    if lang == "es":
        return (
            f"¡Hola! Soy StadiumIQ AI, su asistente inteligente para la Copa Mundial FIFA 2026.\n"
            f"Rol: **{role}** | Idioma: **{lang}** | Accesibilidad: **{'Activo' if accessibility else 'Inactivo'}**\n\n"
            f"Consúlteme sobre rutas sin escaleras, filas en los accesos, comida vegetariana o informes de emergencia."
        )
    elif lang == "fr":
        return (
            f"Bonjour ! Je suis StadiumIQ AI, votre assistant Coupe du Monde 2026.\n"
            f"Rôle : **{role}** | Langue : **{lang}** | Mode PMR : **{'Activé' if accessibility else 'Désactivé'}**"
        )
    elif lang == "hi":
        return (
            f"नमस्ते! मैं StadiumIQ AI हूँ, आपका फीफा विश्व कप 2026 सहायक।\n"
            f"भूमिका: **{role}** | भाषा: **{lang}** | सुलभता मोड: **{'सक्रिय' if accessibility else 'निष्क्रिय'}**"
        )
    elif lang == "ar":
        return (
            f"مرحباً! أنا مساعدك الذكي لمونديال 2026.\n"
            f"الدور: **{role}** | اللغة: **{lang}** | إمكانية الوصول: **{'نشط' if accessibility else 'غير نشط'}**"
        )
        
    return welcome_msg

@router.post("/chat")
async def chat_assistant(query: AIQuery):
    # 1. Prompt Injection Protection Check
    if PROMPT_INJECTION_RE.search(query.message):
        return {
            "response": "⚠️ **Security Alert:** Prompt injection attempt detected and blocked. Please ask stadium-related questions.",
            "context_applied": {
                "role": query.role,
                "language": query.language,
                "accessibility": query.accessibility
            },
            "security_triggered": True
        }

    # 2. Extract RAG context based on coordinates
    rag_context = retrieve_rag_context(query.lat, query.lng, query.accessibility)
    
    # 3. Fetch live stadium congestion
    congestion = get_stadium_status(query.stadium_state or "pre_match")

    # If emergency was reported via chat, insert it into the DB
    emergency_keywords = ["collapsed", "heart attack", "bleeding", "injury", "medical help", "emergency", "fire"]
    if any(k in query.message.lower() for k in emergency_keywords):
        # Register a medical emergency incident
        new_id = f"inc_{int(datetime.datetime.utcnow().timestamp())}"
        incident_dict = {
            "_id": new_id,
            "description": f"AI Triggered Emergency: '{query.message}'",
            "category": "medical",
            "severity": "critical",
            "location_name": "Reported via User Chat Location",
            "lat": query.lat or 19.4326,
            "lng": query.lng or -99.1332,
            "status": "reported",
            "volunteer_assigned": None,
            "created_at": datetime.datetime.utcnow().isoformat()
        }
        await db_instance.save_one("incidents", incident_dict)

    # 4. Routing to the selected AI Provider
    ai_provider = settings.AI_PROVIDER.lower()
    
    # Check if keys are missing to auto-fallback to mock
    if ai_provider == "gemini" and not settings.GEMINI_API_KEY:
        ai_provider = "mock"
    elif ai_provider == "openai" and not settings.OPENAI_API_KEY:
        ai_provider = "mock"

    if ai_provider == "mock":
        response_text = local_semantic_assistant(query, rag_context, congestion)
    elif ai_provider == "gemini":
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel('gemini-pro')
            
            system_prompt = (
                f"You are StadiumIQ AI, a GenAI Smart Assistant for FIFA World Cup 2026.\n"
                f"User Role: {query.role}\n"
                f"Preferred Language: {query.language}\n"
                f"Accessibility Required: {query.accessibility}\n"
                f"Current Stadium State: {query.stadium_state}\n"
                f"RAG Context:\n{rag_context}\n"
                f"Congestion Data:\n{json.dumps(congestion)}\n"
                f"Reply in the preferred language of the user. Be helpful, concise, and prioritize safety."
            )
            
            prompt = f"{system_prompt}\n\nUser Message: {query.message}\nAI Response:"
            response = model.generate_content(prompt)
            response_text = response.text
        except Exception as e:
            response_text = f"[Gemini API Error: {e}]. Falling back to Offline Assistant:\n" + local_semantic_assistant(query, rag_context, congestion)
            
    elif ai_provider == "openai":
        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            
            system_prompt = (
                f"You are StadiumIQ AI, a GenAI Smart Assistant for FIFA World Cup 2026.\n"
                f"User Role: {query.role}\n"
                f"Preferred Language: {query.language}\n"
                f"Accessibility Required: {query.accessibility}\n"
                f"Current Stadium State: {query.stadium_state}\n"
                f"RAG Context:\n{rag_context}\n"
                f"Congestion Data:\n{json.dumps(congestion)}\n"
                f"Reply in the preferred language of the user. Be helpful, concise, and prioritize safety."
            )
            
            completion = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query.message}
                ]
            )
            response_text = completion.choices[0].message.content
        except Exception as e:
            response_text = f"[OpenAI API Error: {e}]. Falling back to Offline Assistant:\n" + local_semantic_assistant(query, rag_context, congestion)
            
    elif ai_provider == "ollama":
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                system_prompt = (
                    f"You are StadiumIQ AI, a GenAI Smart Assistant for FIFA World Cup 2026.\n"
                    f"User Role: {query.role}\n"
                    f"Preferred Language: {query.language}\n"
                    f"Accessibility Required: {query.accessibility}\n"
                    f"Current Stadium State: {query.stadium_state}\n"
                    f"RAG Context:\n{rag_context}\n"
                    f"Congestion Data:\n{json.dumps(congestion)}\n"
                    f"Reply in the preferred language of the user. Be helpful, concise, and prioritize safety."
                )
                
                payload = {
                    "model": settings.OLLAMA_MODEL,
                    "prompt": f"{system_prompt}\n\nUser Message: {query.message}\nAI Response:",
                    "stream": False
                }
                res = await client.post(f"{settings.OLLAMA_BASE_URL}/api/generate", json=payload)
                if res.status_code == 200:
                    response_text = res.json().get("response", "")
                else:
                    raise Exception(f"Ollama returned status {res.status_code}")
        except Exception as e:
            response_text = f"[Ollama Error: {e}]. Falling back to Offline Assistant:\n" + local_semantic_assistant(query, rag_context, congestion)
    else:
        response_text = local_semantic_assistant(query, rag_context, congestion)

    return {
        "response": response_text,
        "context_applied": {
            "role": query.role,
            "language": query.language,
            "accessibility": query.accessibility,
            "seat": query.seat,
            "stadium_state": query.stadium_state
        },
        "security_triggered": False
    }
