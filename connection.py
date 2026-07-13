import sys
from config import Config
from data_manager import DataManager
from search_engine import CaseSearchEngine
from llm_service import LLMService
# IMPORTANTE: Importamos el nuevo manejador de SQL que creamos
from vector_store import SQLVectorHandler 

print("🔌 Inicializando Servicios del Sistema FPM (Modo SQL Server)...")

# ====================================================
# 1. INICIALIZAR GESTORES DE DATOS (CONEXIÓN A SAUMA)
# ====================================================

# A. DataManager: 
# Se encarga de leer los textos completos (Problema, Solución) desde SAUMA.
try:
    data_manager = DataManager(Config.SQL_CONNECTION_STRING)
    print("✅ DataManager conectado a SQL Server.")
except Exception as e:
    print(f"❌ Error crítico conectando DataManager: {e}")
    sys.exit(1) # Detenemos el programa si no hay DB

# B. VectorStore: 
# Se encarga de leer los BLOBs binarios (Vectores) desde la tabla [Vector.Store].
try:
    vector_store = SQLVectorHandler(Config.SQL_CONNECTION_STRING)
    print("✅ VectorStore conectado a la tabla [Vector.Store].")
except Exception as e:
    print(f"❌ Error crítico conectando VectorStore: {e}")
    sys.exit(1)

# ====================================================
# 2. INICIALIZAR MOTORES DE INTELIGENCIA ARTIFICIAL
# ====================================================

# C. SearchEngine (El Cerebro Matemático):
# Inicialmente nace "vacío". Solo carga el modelo Transformer (MPNet), 
# pero aún no tiene los vectores de las fallas.
try:
    search_engine = CaseSearchEngine(model_identifier=Config.MODEL_PATH)
    print(f"✅ Motor de IA inicializado (Modelo: {Config.MODEL_PATH})")
except Exception as e:
    print(f"❌ Error cargando modelo de IA (Revisa la ruta en config.py): {e}")
    # Aquí no hacemos exit, porque quizás quieras debuggear sin IA
    search_engine = None

# D. LLM Service (Databricks Llama 3):
llm_service = LLMService()

# ====================================================
# 3. FASE DE CARGA DE MEMORIA (SQL -> RAM)
# ====================================================
# Aquí ocurre la magia: Sacamos los datos de SQL y se los damos al buscador.

if search_engine and vector_store:
    print("🧠 Cargando memoria semántica desde SQL Server...")
    try:
        # Paso 1: Descargar vectores crudos
        ids, vectors = vector_store.load_all_vectors()
        
        # Paso 2: Indexar en RAM
        if ids is not None and len(ids) > 0:
            search_engine.load_from_memory(ids, vectors)
            print(f"🚀 ¡Sistema Listo! {len(ids)} casos históricos indexados en RAM.")
        else:
            print("⚠️ ALERTA: La tabla [Vector.Store] está vacía.")
            print("   -> Ejecuta el script 'migrate_pkl_to_sql.py' para cargar los datos.")
            
    except Exception as e:
        print(f"❌ Error durante la carga de vectores: {e}")