import pyodbc
import pandas as pd
import logging
from typing import Optional

class AccessReader:
    """Clase para leer archivos .accdb y extraer datos de tablas específicas"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def get_access_connection(self, db_path: str) -> pyodbc.Connection:
        """
        Establece conexión con la base de datos Access
        
        Args:
            db_path (str): Ruta al archivo .accdb
            
        Returns:
            pyodbc.Connection: Conexión a la base de datos
        """
        try:
            # Driver para archivos Access
            driver = "{Microsoft Access Driver (*.mdb, *.accdb)}"
            connection_string = f"DRIVER={driver};DBQ={db_path};"
            
            connection = pyodbc.connect(connection_string)
            self.logger.info(f"Conexión exitosa a: {db_path}")
            return connection
            
        except pyodbc.Error as e:
            self.logger.error(f"Error conectando a Access: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Error inesperado: {e}")
            raise
    
    def list_tables(self, db_path: str) -> list:
        """
        Lista todas las tablas disponibles en la base de datos Access
        
        Args:
            db_path (str): Ruta al archivo .accdb
            
        Returns:
            list: Lista de nombres de tablas
        """
        try:
            connection = self.get_access_connection(db_path)
            cursor = connection.cursor()
            
            # Obtener lista de tablas
            tables = [table.table_name for table in cursor.tables(tableType='TABLE')]
            
            connection.close()
            self.logger.info(f"Se encontraron {len(tables)} tablas")
            return tables
            
        except Exception as e:
            self.logger.error(f"Error listando tablas: {e}")
            raise
    
    def extract_table(self, db_path: str, table_name: str) -> pd.DataFrame:
        """
        Extrae una tabla específica de la base de datos Access
        
        Args:
            db_path (str): Ruta al archivo .accdb
            table_name (str): Nombre de la tabla a extraer
            
        Returns:
            pd.DataFrame: Datos de la tabla
        """
        try:
            connection = self.get_access_connection(db_path)
            
            # Leer tabla completa
            query = f"SELECT * FROM [{table_name}]"
            df = pd.read_sql(query, connection)
            
            connection.close()
            
            self.logger.info(f"Tabla '{table_name}' extraída exitosamente. Filas: {len(df)}, Columnas: {len(df.columns)}")
            return df
            
        except Exception as e:
            self.logger.error(f"Error extrayendo tabla '{table_name}': {e}")
            raise
    
    def get_table_schema(self, db_path: str, table_name: str) -> dict:
        """
        Obtiene el esquema de una tabla específica
        
        Args:
            db_path (str): Ruta al archivo .accdb
            table_name (str): Nombre de la tabla
            
        Returns:
            dict: Información del esquema de la tabla
        """
        try:
            connection = self.get_access_connection(db_path)
            cursor = connection.cursor()
            
            # Obtener información de columnas
            columns_info = []
            for column in cursor.columns(table=table_name):
                columns_info.append({
                    'column_name': column.column_name,
                    'data_type': column.type_name,
                    'size': column.column_size,
                    'nullable': column.nullable
                })
            
            connection.close()
            
            schema_info = {
                'table_name': table_name,
                'columns': columns_info,
                'total_columns': len(columns_info)
            }
            
            self.logger.info(f"Esquema de '{table_name}' obtenido exitosamente")
            return schema_info
            
        except Exception as e:
            self.logger.error(f"Error obteniendo esquema de '{table_name}': {e}")
            raise
    
    def validate_table_exists(self, db_path: str, table_name: str) -> bool:
        """
        Valida si una tabla existe en la base de datos
        
        Args:
            db_path (str): Ruta al archivo .accdb
            table_name (str): Nombre de la tabla a validar
            
        Returns:
            bool: True si la tabla existe, False si no
        """
        try:
            tables = self.list_tables(db_path)
            exists = table_name in tables
            
            if exists:
                self.logger.info(f"Tabla '{table_name}' encontrada")
            else:
                self.logger.warning(f"Tabla '{table_name}' no encontrada. Tablas disponibles: {tables}")
            
            return exists
            
        except Exception as e:
            self.logger.error(f"Error validando existencia de tabla '{table_name}': {e}")
            return False