import os
import time
from flask import Flask, render_template, request, jsonify

# Configuración y Servicios
from config import Config
from data_manager import DataManager
from search_engine import CaseSearchEngine
from llm_service import LLMService
from feedback_handler import SQLFeedbackHandler

app = Flask(__name__)
app.config.from_object(Config)

# ==========================================
# INICIALIZACIÓN DE SERVICIOS
# ==========================================

print("🔌 Iniciando Servicios del Backend...")

# 1. Gestor de Datos (Lee SQL + JSONs de catálogos)
data_manager = DataManager(Config.SQL_CONNECTION_STRING)

# 2. Motor de Búsqueda Vectorial (Sincroniza SQL -> RAM)
search_engine = CaseSearchEngine()
try:
    search_engine.initialize()
    print("✅ Motor Vectorial listo.")
except Exception as e:
    print(f"⚠️ Alerta: El motor vectorial inició con errores: {e}")

# 3. Servicio de IA Generativa (Databricks)
llm_service = LLMService()

# 4. Gestor de Feedback (SQL Server)
feedback_db = SQLFeedbackHandler(Config.SQL_CONNECTION_STRING)


# ==========================================
# RUTAS Y CONTROLADORES
# ==========================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/filters', methods=['GET'])
def get_filters():
    """Devuelve el árbol de Fábricas -> Áreas para los selectores."""
    try:
        filters_tree = data_manager.get_filter_tree()
        return jsonify(filters_tree)
    except Exception as e:
        print(f"⚠️ Error obteniendo filtros: {e}")
        return jsonify({})

@app.route('/search', methods=['POST'])
def search_endpoint():
    start_time = time.time()
    
    # 1. Recibir datos del Frontend
    data = request.get_json(force=True, silent=True) or {}
    query = data.get('query', '').strip()
    filters = data.get('filters', {})
    page = int(data.get('page', 1))
    page_size = int(data.get('page_size', 10))

    if not query: 
        return jsonify({"results": [], "total_results": 0})

    # 2. Búsqueda Vectorial (Traemos candidatos por similitud matemática)
    # Traemos 500 candidatos para luego filtrar por planta/área
    ia_results = search_engine.search(query, top_k=500)
    
    if not ia_results: 
        return jsonify({"results": [], "total_results": 0})

    # Mapa rápido de ID -> Similitud
    ids_scores = {item['id']: item['similarity'] for item in ia_results}
    ids_list = list(ids_scores.keys())

    # 3. Recuperar Textos Completos (DataManager cruza IDs con SQL)
    full_cases = data_manager.get_cases_by_ids(ids_list)

    candidates = []
    
    # Normalizamos los filtros que vienen del frontend
    req_factory = str(filters.get('factory', '')).strip()
    req_area = str(filters.get('area', '')).strip()

    # 4. Procesamiento, Filtrado y Scoring
    for caso in full_cases:
        c_id = caso.get('id')
        
        # --- FILTROS ESTRICTOS ---
        # Si el usuario eligió planta y este caso no coincide, lo saltamos
        if req_factory and req_factory != "Todas las Fábricas":
            if str(caso.get('factory', '')).strip() != req_factory:
                continue
                
        if req_area and req_area != "Todas las Áreas":
            if str(caso.get('area', '')).strip() != req_area:
                continue

        # --- CÁLCULO DE CONFIANZA ---
        raw_sim = float(ids_scores.get(c_id, 0.0))
        sim_val = max(0.0, min(raw_sim, 1.0)) # Clamp entre 0 y 1
        
        # Aquí podrías sumar puntos si el caso tiene muchos votos positivos
        # Por ahora usamos solo la similitud vectorial
        confianza_final = round(sim_val * 100, 1)

        # UMBRAL DE CALIDAD: Ignorar basura (menos del 30% de similitud)
        if confianza_final < 30.0: 
            continue 

        final_item = {
            "id": c_id,
            "problem": caso.get('problem', 'Sin descripción'),
            "solution": caso.get('solution', 'Sin solución'),
            "factory": caso.get('factory', 'N/A'),
            "area": caso.get('area', 'N/A'),
            "date": caso.get('date', ''),
            "confidence": confianza_final
        }
        candidates.append(final_item)

    # 5. Ordenar por confianza descendente
    candidates.sort(key=lambda x: x['confidence'], reverse=True)
    
    # 6. IA Generativa (Llama 3) - Solo en la primera página
    ai_summary = ""
    if page == 1 and candidates:
        top_context = candidates[:5] # Le damos a la IA los top 5 casos
        if llm_service:
            # Ejecutamos la llamada en segundo plano (simulado) o directo
            # Si Databricks tarda, esto frena la respuesta. 
            # Para MVP está bien, para Prod usaríamos Celery/Async.
            try:
                ai_summary = llm_service.generar_respuesta(query, top_context)
            except Exception as e:
                print(f"Error IA Generativa: {e}")

    # 7. Paginación
    total = len(candidates)
    start = (page - 1) * page_size
    end = start + page_size
    
    return jsonify({
        "results": candidates[start:end],
        "total_results": total,
        "page": page,
        "time_ms": int((time.time() - start_time) * 1000),
        "ai_answer": ai_summary 
    })

@app.route('/feedback', methods=['POST'])
def save_feedback():
    """Endpoint para guardar votos en SQL Server."""
    try:
        data = request.get_json(force=True, silent=True) or {}
        
        # Datos básicos
        query = data.get('query', '')
        result_id = data.get('result_id')
        raw_score = int(data.get('score', 0))
        
        # MAPPING: El Frontend manda 1 (Like) o 0 (Dislike).
        # Nuestra tabla SQL espera 1 o -1.
        score = 1 if raw_score == 1 else -1
        
        # IP del usuario (útil para auditoría)
        user_ip = request.remote_addr

        # Guardar en SQL usando el handler nuevo
        success = feedback_db.save_vote(query, result_id, score, user_ip)

        if success:
            return jsonify({"status": "success", "msg": "Feedback guardado en SQL"})
        else:
            return jsonify({"status": "error", "msg": "No se pudo guardar"}), 500
            
    except Exception as e:
        print(f"❌ Error crítico en ruta /feedback: {e}")
        return jsonify({"status": "error"}), 500

if __name__ == '__main__':
    print(f"🌐 Servidor Web Activo en http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)