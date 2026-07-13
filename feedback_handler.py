import urllib.parse
from sqlalchemy import create_engine, text
from datetime import datetime

class SQLFeedbackHandler:
    """
    Gestor de Feedback de Usuarios (Versión Producción).
    Responsabilidad: Guardar votos y proveer analíticas básicas.
    """
    
    def __init__(self, connection_string):
        self.engine = None
        
        try:
            # Configuración segura de la conexión
            params = urllib.parse.quote_plus(connection_string)
            self.engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")
            print("✅ FeedbackStore: Conectado a SQL Server.")
            
            # Autodiagnóstico al arrancar
            self._verify_table()
            
        except Exception as e:
            print(f"❌ Error crítico iniciando FeedbackStore: {e}")
            # No hacemos 'raise' aquí para no tumbar toda la app si solo falla el feedback
            self.engine = None

    def _verify_table(self):
        """Verifica que el esquema y la tabla existan."""
        if not self.engine: return
        try:
            with self.engine.connect() as conn:
                # Consulta de metadatos segura
                sql = text("""
                    SELECT COUNT(*) 
                    FROM INFORMATION_SCHEMA.TABLES 
                    WHERE TABLE_SCHEMA = 'Feedback' 
                    AND TABLE_NAME = 'UserFeedback'
                """)
                result = conn.execute(sql)
                
                if result.scalar() == 0:
                    print("⚠️ ADVERTENCIA: La tabla [Feedback].[UserFeedback] NO existe en SQL.")
                    print("   Ejecuta el script de creación de tablas.")
        except Exception as e:
            print(f"⚠️ No se pudo verificar la tabla de feedback: {e}")

    def save_vote(self, query, case_id, score, user_ip=None):
        """
        Registra un voto (+1 / -1).
        Retorna: True si tuvo éxito.
        """
        if not self.engine: return False
        
        # Validaciones de Datos (Sanitization)
        if not case_id: return False
        if int(score) not in [-1, 1]: 
            print(f"⚠️ Intento de voto inválido (Score: {score})")
            return False
        
        try:
            with self.engine.connect() as conn:
                # Query parametrizada (Anti-Injection)
                sql = text("""
                    INSERT INTO [Feedback].[UserFeedback] 
                    (Query, idIntervention, Score, UserIP, FeedbackDate)
                    VALUES 
                    (:query, :case_id, :score, :user_ip, :date)
                """)
                
                conn.execute(sql, {
                    'query': str(query)[:490], # Recortamos por seguridad
                    'case_id': int(case_id),
                    'score': int(score),
                    'user_ip': str(user_ip) if user_ip else 'Anon',
                    'date': datetime.now()
                })
                conn.commit()
                
            print(f"🗳️ Feedback guardado: Caso {case_id} | Voto {score}")
            return True
            
        except Exception as e:
            print(f"❌ Error guardando voto: {e}")
            return False

    def get_case_stats(self, case_id):
        """Devuelve estadísticas para mostrar en el frontend (Futuro)."""
        if not self.engine: return None
        try:
            with self.engine.connect() as conn:
                sql = text("""
                    SELECT 
                        SUM(CASE WHEN Score = 1 THEN 1 ELSE 0 END) as likes,
                        SUM(CASE WHEN Score = -1 THEN 1 ELSE 0 END) as dislikes
                    FROM [Feedback].[UserFeedback]
                    WHERE idIntervention = :cid
                """)
                row = conn.execute(sql, {'cid': case_id}).fetchone()
                if row:
                    return {'likes': row[0] or 0, 'dislikes': row[1] or 0}
        except Exception as e:
            print(f"Error stats: {e}")
        return {'likes': 0, 'dislikes': 0}