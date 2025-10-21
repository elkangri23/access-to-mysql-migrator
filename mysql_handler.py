import mysql.connector
from mysql.connector import Error
import pandas as pd
import logging
from typing import Optional, Dict, List
from config import Config

class MySQLHandler:
    """Clase para manejar operaciones con MySQL"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.connection = None
        self.config = Config()
    
    def connect(self) -> bool:
        """
        Establece conexión con MySQL
        
        Returns:
            bool: True si la conexión es exitosa, False si no
        """
        try:
            self.connection = mysql.connector.connect(**self.config.get_mysql_connection_params())
            
            if self.connection.is_connected():
                self.logger.info("Conexión exitosa a MySQL")
                return True
            else:
                self.logger.error("No se pudo conectar a MySQL")
                return False
                
        except Error as e:
            self.logger.error(f"Error conectando a MySQL: {e}")
            return False
    
    def disconnect(self):
        """Cierra la conexión con MySQL"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            self.logger.info("Conexión a MySQL cerrada")
    
    def create_database_if_not_exists(self) -> bool:
        """
        Crea la base de datos si no existe
        
        Returns:
            bool: True si se crea o ya existe, False si hay error
        """
        try:
            # Conectar sin especificar base de datos
            temp_params = self.config.get_mysql_connection_params()
            del temp_params['database']
            
            temp_connection = mysql.connector.connect(**temp_params)
            cursor = temp_connection.cursor()
            
            # Crear base de datos si no existe
            create_db_query = f"CREATE DATABASE IF NOT EXISTS {self.config.MYSQL_DATABASE} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            cursor.execute(create_db_query)
            
            temp_connection.commit()
            cursor.close()
            temp_connection.close()
            
            self.logger.info(f"Base de datos '{self.config.MYSQL_DATABASE}' asegurada")
            return True
            
        except Error as e:
            self.logger.error(f"Error creando base de datos: {e}")
            return False
    
    def table_exists(self, table_name: str) -> bool:
        """
        Verifica si una tabla existe
        
        Args:
            table_name (str): Nombre de la tabla
            
        Returns:
            bool: True si existe, False si no
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            query = "SHOW TABLES LIKE %s"
            cursor.execute(query, (table_name,))
            result = cursor.fetchone()
            cursor.close()
            
            exists = result is not None
            self.logger.info(f"Tabla '{table_name}' {'existe' if exists else 'no existe'}")
            return exists
            
        except Error as e:
            self.logger.error(f"Error verificando existencia de tabla '{table_name}': {e}")
            return False
    
    def create_table_from_dataframe(self, df: pd.DataFrame, table_name: str) -> bool:
        """
        Crea una tabla basada en la estructura de un DataFrame
        
        Args:
            df (pd.DataFrame): DataFrame con los datos
            table_name (str): Nombre de la tabla a crear
            
        Returns:
            bool: True si se crea exitosamente, False si no
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            
            # Generar CREATE TABLE statement
            columns_sql = []
            for column in df.columns:
                # Inferir tipo de dato MySQL basado en pandas dtype
                dtype = df[column].dtype
                if dtype == 'object':
                    sql_type = "TEXT"
                elif dtype == 'int64':
                    sql_type = "BIGINT"
                elif dtype == 'float64':
                    sql_type = "DOUBLE"
                elif dtype == 'bool':
                    sql_type = "BOOLEAN"
                elif 'datetime' in str(dtype):
                    sql_type = "DATETIME"
                else:
                    sql_type = "TEXT"
                
                columns_sql.append(f"`{column}` {sql_type}")
            
            create_table_sql = f"""
            CREATE TABLE IF NOT EXISTS `{table_name}` (
                {', '.join(columns_sql)}
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
            
            cursor.execute(create_table_sql)
            self.connection.commit()
            cursor.close()
            
            self.logger.info(f"Tabla '{table_name}' creada exitosamente")
            return True
            
        except Error as e:
            self.logger.error(f"Error creando tabla '{table_name}': {e}")
            return False
    
    def insert_dataframe(self, df: pd.DataFrame, table_name: str, if_exists: str = 'replace') -> bool:
        """
        Inserta datos de un DataFrame en una tabla MySQL
        
        Args:
            df (pd.DataFrame): DataFrame con los datos
            table_name (str): Nombre de la tabla
            if_exists (str): Qué hacer si la tabla existe ('replace', 'append', 'fail')
            
        Returns:
            bool: True si se inserta exitosamente, False si no
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            # Usar pandas to_sql para insertar datos
            from sqlalchemy import create_engine
            
            # Crear engine de SQLAlchemy
            connection_string = f"mysql+mysqlconnector://{self.config.MYSQL_USER}:{self.config.MYSQL_PASSWORD}@{self.config.MYSQL_HOST}:{self.config.MYSQL_PORT}/{self.config.MYSQL_DATABASE}"
            engine = create_engine(connection_string)
            
            # Insertar datos
            df.to_sql(table_name, con=engine, if_exists=if_exists, index=False, method='multi', chunksize=1000)
            
            self.logger.info(f"Datos insertados en tabla '{table_name}'. Filas: {len(df)}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error insertando datos en '{table_name}': {e}")
            return False
    
    def drop_table(self, table_name: str) -> bool:
        """
        Elimina una tabla
        
        Args:
            table_name (str): Nombre de la tabla a eliminar
            
        Returns:
            bool: True si se elimina exitosamente, False si no
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            drop_sql = f"DROP TABLE IF EXISTS `{table_name}`"
            cursor.execute(drop_sql)
            self.connection.commit()
            cursor.close()
            
            self.logger.info(f"Tabla '{table_name}' eliminada")
            return True
            
        except Error as e:
            self.logger.error(f"Error eliminando tabla '{table_name}': {e}")
            return False
    
    def rename_table(self, old_name: str, new_name: str) -> bool:
        """
        Renombra una tabla
        
        Args:
            old_name (str): Nombre actual de la tabla
            new_name (str): Nuevo nombre de la tabla
            
        Returns:
            bool: True si se renombra exitosamente, False si no
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            rename_sql = f"RENAME TABLE `{old_name}` TO `{new_name}`"
            cursor.execute(rename_sql)
            self.connection.commit()
            cursor.close()
            
            self.logger.info(f"Tabla renombrada de '{old_name}' a '{new_name}'")
            return True
            
        except Error as e:
            self.logger.error(f"Error renombrando tabla de '{old_name}' a '{new_name}': {e}")
            return False
    
    def execute_query(self, query: str, params: tuple = None) -> Optional[List]:
        """
        Ejecuta una consulta SQL personalizada
        
        Args:
            query (str): Consulta SQL a ejecutar
            params (tuple, optional): Parámetros para la consulta
            
        Returns:
            List: Resultados de la consulta o None si es un error
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            # Si es una consulta SELECT, retornar resultados
            if query.strip().upper().startswith('SELECT'):
                results = cursor.fetchall()
                cursor.close()
                return results
            else:
                # Para otras consultas, hacer commit
                self.connection.commit()
                cursor.close()
                return []
            
        except Error as e:
            self.logger.error(f"Error ejecutando consulta: {e}")
            return None
    
    def get_table_count(self, table_name: str) -> int:
        """
        Obtiene el número de filas en una tabla
        
        Args:
            table_name (str): Nombre de la tabla
            
        Returns:
            int: Número de filas en la tabla
        """
        try:
            query = f"SELECT COUNT(*) FROM `{table_name}`"
            result = self.execute_query(query)
            
            if result:
                return result[0][0]
            else:
                return 0
                
        except Exception as e:
            self.logger.error(f"Error obteniendo conteo de '{table_name}': {e}")
            return 0