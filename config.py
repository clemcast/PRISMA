import os
import json
from dotenv import load_dotenv

# Cargamos las variables del archivo .env al sistema
load_dotenv()

class Config:
    """Configuración centralizada de la aplicación."""
    
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    UPLOADS_FOLDER = os.path.join(BASE_DIR, 'uploads')
    
    # --- 1. SEGURIDAD ---
    SECRET_KEY = os.environ.get('SECRET_KEY') or "fpm-secure-key"
    
    # --- 2. BASE DE DATOS SQL SERVER ---
    DB_SERVER = os.environ.get('DB_SERVER')
    DB_NAME = os.environ.get('DB_NAME')
    DB_USER = os.environ.get('DB_USER')
    DB_PASSWORD = os.environ.get('DB_PASSWORD')
    
    # Construimos la cadena de conexión usando las variables del .env
    SQL_CONNECTION_STRING = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={DB_SERVER};DATABASE={DB_NAME};UID={DB_USER};PWD={DB_PASSWORD}"

    # --- 3. RUTA DEL MODELO LOCAL (IA VECTORIAL) ---
    # 👇 ESTA ES LA LÍNEA QUE TE FALTABA 👇
    MODEL_FOLDER = os.environ.get('MODEL_FOLDER') or os.path.join(BASE_DIR, 'local_model', 'paraphrase-multilingual-mpnet-base-v2')

    # --- 4. CONFIGURACIÓN LLM (DATABRICKS) ---
    DATABRICKS_HOST = os.environ.get('DATABRICKS_HOST')
    DATABRICKS_TOKEN = os.environ.get('DATABRICKS_TOKEN')
    LLM_ENDPOINT = "databricks-meta-llama-3-3-70b-instruct"