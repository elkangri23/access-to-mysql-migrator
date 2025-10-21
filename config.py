# Configuración de la aplicación
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

class Config:
    """Configuración de la aplicación para manejo de bases de datos"""
    
    # Configuración MySQL
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'migration_db')
    
    # Configuración de tablas
    TABLE_NAME = os.getenv('SOURCE_TABLE_NAME', 'source_data')
    TABLE_TEMP = os.getenv('MYSQL_TABLE_TEMP', 'temp_data')
    TABLE_TO_RENAME = os.getenv('MYSQL_TABLE_PRODUCTION', 'production_data')
    TABLE_TO_RENAME_SUFFIX = os.getenv('MYSQL_TABLE_BACKUP_SUFFIX', '_old')
    
    # Configuración de archivos
    ACCESS_FILE_PATH = os.getenv('ACCESS_FILE_PATH', '')
    
    # Configuración de fecha de actualización
    UPDATE_DATE = os.getenv('UPDATE_DATE', '')
    
    # Configuración de logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'access_migration.log')
    
    # Configuración de validación
    VALIDATION_CONFIG_FILE = 'validations.json'
    
    @classmethod
    def get_mysql_connection_params(cls):
        """Retorna los parámetros de conexión MySQL como diccionario - Optimizado para compatibilidad general"""
        return {
            'host': cls.MYSQL_HOST,
            'port': cls.MYSQL_PORT,
            'user': cls.MYSQL_USER,
            'password': cls.MYSQL_PASSWORD,
            'database': cls.MYSQL_DATABASE,
            'charset': 'utf8mb4',
            'collation': 'utf8mb4_unicode_ci',
            # Parámetros optimizados para compatibilidad general
            'compress': True,        # Protocolo comprimido
            'ssl_disabled': True,    # Sin SSL por defecto
            'autocommit': True       # Autocommit habilitado
        }
    
    @property
    def temp_table_name(self):
        """Retorna el nombre de la tabla temporal"""
        return self.TABLE_TEMP
    
    @property
    def main_table_name(self):
        """Retorna el nombre de la tabla principal"""
        return self.TABLE_TO_RENAME
    
    @classmethod
    def get_table_names(cls):
        """Retorna los nombres de las tablas a utilizar"""
        return {
            'main': cls.TABLE_TO_RENAME,  # Tabla principal en producción
            'temp': cls.TABLE_TEMP,       # Tabla temporal para nuevos datos
            'backup': f"{cls.TABLE_TO_RENAME}{cls.TABLE_TO_RENAME_SUFFIX}",  # Tabla de backup
            'source': cls.TABLE_NAME      # Tabla origen en Access
        }
    
    @classmethod
    def get_access_config(cls):
        """Retorna la configuración para archivos Access"""
        return {
            'file_path': cls.ACCESS_FILE_PATH,
            'table_name': cls.TABLE_NAME
        }
    
    @classmethod
    def has_default_access_file(cls):
        """Verifica si hay un archivo Access configurado por defecto"""
        return bool(cls.ACCESS_FILE_PATH and cls.ACCESS_FILE_PATH.strip())