import pandas as pd
import json
import os
import urllib.parse
from sqlalchemy import create_engine, text
from config import Config

class DataManager:
    """
    Gestor de Datos Híbrido:
    - Datos Transaccionales (Casos) -> SQL Server
    - Catálogos (Plantas y Áreas) -> Archivos JSON (para velocidad y estabilidad)
    """
    
    def __init__(self, connection_string=None):
        self.connection_string = connection_string
        self.df = pd.DataFrame()
        
        # Diccionarios para traducción rápida (ID -> Nombre)
        self.factory_map = {} 
        self.area_map = {}  
        
        self.engine = None

        # 1. Configurar Motor SQL
        if self.connection_string:
            try:
                # Codificamos caracteres especiales en la contraseña
                params = urllib.parse.quote_plus(self.connection_string)
                self.engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")
                print("🔌 DataManager: Motor SQL configurado.")
            except Exception as e:
                print(f"❌ Error crítico configurando SQL Engine: {e}")
        
        # 2. Cargar Catálogos (Desde JSONs locales)
        self._load_factories_json()
        self._load_areas_json()    # <--- USA EL JSON QUE GENERASTE
        
        # 3. Cargar Datos Transaccionales (Desde SQL)
        self._load_from_db()

    def _load_factories_json(self):
        """Carga el catálogo de Plantas desde uploads/factories.json"""
        json_path = os.path.join('uploads', 'factories.json')
        self.factory_map = {}
        
        if os.path.exists(json_path):
            try:
                with open(json_path, 'r', encoding='utf-8-sig') as f:
                    data = json.load(f)
                    for item in data:
                        # Buscamos ID y Nombre con variantes comunes
                        fid = item.get('ID') or item.get('id')
                        fname = item.get('Name') or item.get('name') or item.get('Nombre')
                        
                        if fid and fname:
                            # Guardamos como string y entero para asegurar el cruce
                            self.factory_map[str(fid)] = fname
                            try: self.factory_map[int(fid)] = fname
                            except: pass
                            
                print(f"✅ Catálogo Fábricas: {len(self.factory_map)//2} registros cargados.")
            except Exception as e:
                print(f"❌ Error leyendo factories.json: {e}")
        else:
            print("⚠️ No existe factories.json (Se verán IDs numéricos).")

    def _load_areas_json(self):
        """Carga el catálogo de Áreas desde uploads/areas.json"""
        json_path = os.path.join('uploads', 'areas.json')
        self.area_map = {}
        
        if os.path.exists(json_path):
            try:
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data:
                        # El script generador usa 'id' y 'name'
                        aid = item.get('id') or item.get('idArea')
                        aname = item.get('name') or item.get('Name')
                        
                        if aid and aname:
                            self.area_map[str(aid)] = aname
                            try: self.area_map[int(aid)] = aname
                            except: pass
                            
                print(f"✅ Catálogo Áreas: {len(self.area_map)//2} registros cargados.")
            except Exception as e:
                print(f"❌ Error leyendo areas.json: {e}")
        else:
            print("⚠️ No existe areas.json (Se verán IDs numéricos).")

    def _load_from_db(self):
        """Descarga los casos desde SQL Server."""
        if not self.engine: return

        # Query optimizada con nombres REALES de tu tabla
        # VITAL: Mantenemos Active=1 y ShiftDate
        sql = """
        SELECT 
            idIntervention as id,
            Detail as problema, 
            Solution as solucion, 
            idFactory, 
            idArea as area,
            ShiftDate as fecha,
            0 as votos
        FROM [Intervention].[Intervention]
        WHERE Active = 1
        """
        
        try:
            print("⏳ DataManager: Descargando casos de SQL...")
            with self.engine.connect() as conn:
                self.df = pd.read_sql(text(sql), conn)
            
            # Post-procesamiento
            self.df['id'] = pd.to_numeric(self.df['id'], errors='coerce').fillna(0).astype(int)
            self.df.fillna("N/A", inplace=True)
            
            # Normalización de texto para evitar errores visuales
            self.df['problema'] = self.df['problema'].astype(str).replace('nan', 'Sin detalle')
            self.df['solucion'] = self.df['solucion'].astype(str).replace('nan', 'Sin solución')

            print(f"✅ DataManager: {len(self.df)} casos cargados en memoria.")
            
        except Exception as e:
            print(f"❌ Error ejecutando Query SQL: {e}")

    def _standardize_record(self, raw_record):
        """Convierte IDs a Nombres para enviar al Frontend."""
        
        # 1. TRADUCCIÓN FÁBRICA
        raw_fid = raw_record.get('idFactory')
        factory_name = self.factory_map.get(raw_fid) or self.factory_map.get(str(raw_fid))
        if not factory_name: factory_name = f"Planta {raw_fid}"

        # 2. TRADUCCIÓN ÁREA (¡Aquí está la magia del JSON!)
        raw_area = raw_record.get('area')
        area_name = self.area_map.get(raw_area) or self.area_map.get(str(raw_area))
        if not area_name: area_name = str(raw_area)

        return {
            'id': raw_record.get('id'),
            'problem': raw_record.get('problema', 'Sin detalle'),
            'solution': raw_record.get('solucion', 'Sin solución'),
            'factory': factory_name,
            'area': area_name,        # <--- Nombre real traducido
            'date': str(raw_record.get('fecha', '')), # <--- Fecha preservada
            'similarity': 0,
            'confidence': 0
        }

    # --- API Pública ---

    def get_cases_by_ids(self, ids_list):
        """Recupera casos completos dado una lista de IDs."""
        if not ids_list or self.df.empty: return []
        
        clean_ids = [int(i) for i in ids_list]
        filtered = self.df[self.df['id'].isin(clean_ids)]
        
        # Convertimos a diccionario y estandarizamos (traducimos) cada uno
        return [self._standardize_record(r) for r in filtered.to_dict('records')]

    def get_filter_tree(self):
        """Genera el árbol Fábrica -> Áreas para el menú de filtros."""
        if self.df.empty: return {}

        tree = {}
        # Iteramos sobre pares únicos (Fábrica, Área)
        unique_pairs = self.df[['idFactory', 'area']].drop_duplicates()
        
        for _, row in unique_pairs.iterrows():
            fid = row['idFactory']
            aid = row['area']
            
            # Traducimos usando los mapas cargados
            fname = self.factory_map.get(fid) or self.factory_map.get(str(fid)) or f"Planta {fid}"
            aname = self.area_map.get(aid) or self.area_map.get(str(aid)) or str(aid)
            
            if fname not in tree: tree[fname] = []
            if aname not in tree[fname]: tree[fname].append(aname)
            
        # Ordenamos todo alfabéticamente
        return {k: sorted(v) for k, v in sorted(tree.items())}