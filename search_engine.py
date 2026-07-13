import pandas as pd
import numpy as np
import pyodbc
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from config import Config
import urllib.parse

class CaseSearchEngine:
    """
    Motor de Búsqueda Vectorial (Versión SQL).
    Carga vectores desde la base de datos en lugar de un archivo .pkl.
    """

    def __init__(self):
        # Ya no pide rutas de CSV, todo sale del Config (SQL)
        self.model = None
        self.vector_index = None  
        self.id_map = []          
        self.connection_string = Config.SQL_CONNECTION_STRING

    def initialize(self):
        """Carga modelo y sincroniza vectores."""
        print("🧠 SearchEngine: Cargando modelo Transformer...")
        self.model = SentenceTransformer(Config.MODEL_FOLDER)
        
        # Sincronizamos y cargamos
        self._sync_missing_vectors()
        self._load_index_from_sql()

    def _get_db_connection(self):
        # Codificamos la contraseña igual que en DataManager
        params = urllib.parse.quote_plus(self.connection_string)
        conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={Config.DB_SERVER};DATABASE={Config.DB_NAME};UID={Config.DB_USER};PWD={Config.DB_PASSWORD}"
        return pyodbc.connect(conn_str)

    def _sync_missing_vectors(self):
        """Genera vectores para casos nuevos y los guarda en SQL."""
        print("🔄 SearchEngine: Buscando casos sin vectorizar...")
        
        sql_missing = """
        SELECT i.idIntervention, i.Detail, i.Solution 
        FROM [Intervention].[Intervention] i
        LEFT JOIN [Intervention].[VectorStore] v ON i.idIntervention = v.case_ref_id
        WHERE v.vector_id IS NULL 
        AND i.Active = 1
        AND i.Detail IS NOT NULL
        """
        
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()
            df_missing = pd.read_sql(sql_missing, conn)
            
            if df_missing.empty:
                print("✅ Todos los casos están vectorizados.")
                conn.close()
                return

            print(f"⚠️ Vectorizando {len(df_missing)} casos nuevos...")
            
            texts = (df_missing['Detail'] + ". Solución: " + df_missing['Solution'].fillna('')).tolist()
            embeddings = self.model.encode(texts, convert_to_numpy=True).astype('float32')
            
            sql_insert = """
            INSERT INTO [Intervention].[VectorStore] 
            (case_ref_id, vector_blob, model_version, created_at) 
            VALUES (?, ?, ?, GETDATE())
            """
            
            count = 0
            for idx, row in df_missing.iterrows():
                case_id = int(row['idIntervention'])
                vector_bytes = embeddings[idx].tobytes() 
                cursor.execute(sql_insert, (case_id, vector_bytes, 'v1'))
                count += 1
                
            conn.commit()
            print(f"✅ Sincronización completa: {count} vectores guardados.")
            
        except Exception as e:
            print(f"❌ Error sincronizando vectores: {e}")
        finally:
            if 'conn' in locals(): conn.close()

    def _load_index_from_sql(self):
        """Descarga los BLOBs de SQL a la RAM."""
        print("📥 SearchEngine: Descargando índice vectorial...")
        
        sql_load = "SELECT case_ref_id, vector_blob FROM [Intervention].[VectorStore]"
        
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()
            cursor.execute(sql_load)
            rows = cursor.fetchall()
            
            if not rows:
                print("⚠️ La base de vectores está vacía.")
                return

            vectors_list = []
            self.id_map = []
            
            for row in rows:
                case_id = row.case_ref_id
                blob = row.vector_blob
                vector = np.frombuffer(blob, dtype=np.float32)
                vectors_list.append(vector)
                self.id_map.append(case_id)
            
            self.vector_index = np.vstack(vectors_list)
            print(f"✅ Índice cargado en RAM: {self.vector_index.shape[0]} vectores.")
            
        except Exception as e:
            print(f"❌ Error cargando índice: {e}")
        finally:
            if 'conn' in locals(): conn.close()

    def search(self, query_text, top_k=10):
        """Busca similitudes usando coseno."""
        if self.vector_index is None or self.model is None:
            return []

        query_vec = self.model.encode([query_text], convert_to_numpy=True).astype('float32')
        similarities = cosine_similarity(query_vec, self.vector_index)[0]
        top_indices = similarities.argsort()[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            score = float(similarities[idx])
            case_id = self.id_map[idx]
            results.append({
                'id': case_id,
                'similarity': score
            })
                
        return results