import numpy as np
import urllib.parse
import os
import time
from sqlalchemy import create_engine, text
from sentence_transformers import SentenceTransformer

class SQLVectorHandler:
    """
    Gestor de Búsqueda Vectorial en SQL Server.
    Encargado de:
    1. Convertir texto a números (Embeddings).
    2. Comparar esos números con la base de datos.
    """
    
    def __init__(self, connection_string):
        if not connection_string:
            raise ValueError("❌ SQLVectorHandler requiere una cadena de conexión.")

        # 1. Conexión a Base de Datos
        try:
            params = urllib.parse.quote_plus(connection_string)
            self.engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")
            print("🔌 VectorStore: Conexión SQL lista.")
        except Exception as e:
            print(f"❌ Error conectando SQL en VectorStore: {e}")

        # 2. Cargar Modelo de IA (Optimizado para evitar descarga constante)
        # Busca primero en carpeta local 'modelo_prisma', si no, baja de internet.
        local_path = './modelo_prisma'
        model_name = 'paraphrase-multilingual-mpnet-base-v2'
        
        print("🧠 Cargando modelo de IA...")
        if os.path.exists(local_path):
            try:
                self.model = SentenceTransformer(local_path)
                print(f"✅ Modelo cargado desde disco local ({local_path})")
            except:
                self.model = SentenceTransformer(model_name)
                print(f"⚠️ Error local, descargando {model_name}...")
        else:
            print(f"🌐 Descargando modelo {model_name} de HuggingFace...")
            self.model = SentenceTransformer(model_name)

    def search_ids_only(self, query_text, top_k=500):
        """
        LA FUNCIÓN QUE FALTABA.
        Realiza la búsqueda semántica y devuelve solo los IDs y su Score.
        """
        if not query_text: return []

        try:
            # 1. Convertir la pregunta del usuario a vectores
            query_vector = self.model.encode(query_text).astype(np.float32)

            # 2. Traer TODOS los vectores de la DB para comparar
            # (Nota: En producción masiva usaríamos un índice FAISS o Vector DB nativa,
            # pero para 24k registros, NumPy en memoria es suficientemente rápido).
            
            sql = text("SELECT case_ref_id, vector_blob FROM [Vector.Store]")
            
            candidates = []
            
            with self.engine.connect() as conn:
                results = conn.execute(sql)
                
                # Leemos los datos
                # Optimizamos convirtiendo todo a matrices de numpy de golpe si es posible,
                # pero el bucle es más seguro para evitar errores de memoria.
                for row in results:
                    db_id = row[0]
                    blob = row[1]
                    
                    # Descomprimir binario a array numpy
                    db_vector = np.frombuffer(blob, dtype=np.float32)
                    
                    # Cálculo de Similitud Coseno (Manual optimizado)
                    # Dot Product (Producto punto) funciona bien si los vectores están normalizados
                    similarity = np.dot(query_vector, db_vector)
                    
                    if similarity > 0.1: # Filtro mínimo para no traer basura
                        candidates.append({
                            'id': db_id,
                            'similarity': float(similarity)
                        })

            # 3. Ordenar por similitud (Mayor a menor)
            candidates.sort(key=lambda x: x['similarity'], reverse=True)

            # 4. Devolver solo los Top K
            return candidates[:top_k]

        except Exception as e:
            print(f"❌ Error en búsqueda vectorial: {e}")
            return []