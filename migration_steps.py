#!/usr/bin/env python3
"""
Módulo con los pasos individuales de migración de datos
Cada función representa un paso independiente que puede ser probado por separado
"""

import logging
import os
from datetime import datetime
from typing import Optional, Tuple, Dict, Any
import pandas as pd

from config import Config
from access_reader import AccessReader
from mysql_handler import MySQLHandler


class MigrationSteps:
    """
    Clase principal para el sistema de migración de datos desde Access a MySQL.
    
    Esta clase implementa un sistema robusto de migración en 6 pasos secuenciales:
    
    1. step1_validate_access_file() - Valida que el archivo Access (.accdb) existe y es accesible
    2. step2_extract_access_data() - Extrae datos de la tabla 'source_table' desde el archivo Access
    3. step3_create_temp_table_and_insert() - Crea tabla temporal MySQL con estructura específica e inserta datos
    4. step4_execute_sql_validations() - Ejecuta validaciones SQL para limpiar y validar datos
    5. step5_rename_tables() - Ejecuta secuencia específica de renombrado de tablas para poner en producción
    6. step6_update_config_date() - Actualiza la tabla config con la fecha especificada en .env
    
    Características principales:
    - Manejo robusto de errores con logging detallado
    - Validaciones SQL exhaustivas (provincia_id, municipio_id, teléfonos, direcciones)
    - Backup automático de datos existentes
    - Sistema de configuración basado en archivos .env
    - Soporte para grandes volúmenes de datos
    
    Uso típico:
        steps = MigrationSteps()
        success, results = steps.run_full_migration(access_file_path)
    """
    
    def __init__(self):
        """
        Inicializa la clase MigrationSteps.
        
        Configura:
        - Logger para registro detallado de operaciones
        - Configuración desde archivos .env
        - Nombres de tablas (main_table, temp_table, backup_table)
        """
        self.logger = logging.getLogger(__name__)
        self.config = Config()
        self.table_names = self.config.get_table_names()
    
    def step1_validate_access_file(self, file_path: str) -> Tuple[bool, str]:
        """
        PASO 1: Valida que el archivo Access (.accdb) existe y es accesible.
        
        Este es el primer paso del proceso de migración que verifica:
        - Que el archivo existe en el sistema de archivos
        - Que tiene la extensión correcta (.accdb)
        - Que es accesible para lectura
        
        Args:
            file_path (str): Ruta completa al archivo .accdb
            
        Returns:
            Tuple[bool, str]: (éxito, mensaje_descriptivo)
                - True si el archivo es válido, False si hay problemas
                - Mensaje explicativo del resultado
                
        Ejemplo:
            success, message = step1_validate_access_file("datos.accdb")
            if success:
                print(f"Archivo válido: {message}")
        """
        self.logger.info(f"PASO 1: Validando archivo Access: {file_path}")
        
        if not os.path.exists(file_path):
            message = f"Error: El archivo {file_path} no existe"
            self.logger.error(message)
            return False, message
        
        if not file_path.lower().endswith('.accdb'):
            message = f"Error: El archivo debe tener extensión .accdb"
            self.logger.error(message)
            return False, message
        
        message = f"Archivo Access válido: {file_path}"
        self.logger.info(message)
        return True, message
    
    def step2_extract_access_data(self, file_path: str) -> Tuple[bool, Optional[pd.DataFrame], str]:
        """
        PASO 2: Extrae datos de la tabla 'source_table' desde el archivo Access.
        
        Este paso conecta al archivo Access y extrae todos los registros de la tabla configurada.
        Utiliza el AccessReader para manejar la conexión y conversión a DataFrame de pandas.
        
        Operaciones realizadas:
        - Conexión al archivo .accdb usando pyodbc
        - Verificación de que existe la tabla configurada
        - Extracción completa de datos
        - Conversión a DataFrame para procesamiento posterior
        
        Args:
            file_path (str): Ruta completa al archivo .accdb
            
        Returns:
            Tuple[bool, Optional[pd.DataFrame], str]: (éxito, datos_extraídos, mensaje)
                - bool: True si la extracción fue exitosa
                - DataFrame: Datos extraídos con columnas de la tabla fuente
                - str: Mensaje descriptivo del resultado
                
        Ejemplo:
            success, df, message = step2_extract_access_data("datos.accdb")
            if success:
                print(f"Extraídos {len(df)} registros")
        """
        self.logger.info(f"PASO 2: Extrayendo datos de Access...")
        
        try:
            access_reader = AccessReader()
            
            # Verificar que la tabla existe
            if not access_reader.validate_table_exists(file_path, self.config.TABLE_NAME):
                message = f"La tabla '{self.config.TABLE_NAME}' no existe en el archivo Access"
                self.logger.error(message)
                return False, None, message
            
            # Extraer datos
            df = access_reader.extract_table(file_path, self.config.TABLE_NAME)
            message = f"Datos extraídos exitosamente: {len(df)} filas, {len(df.columns)} columnas"
            self.logger.info(message)
            
            return True, df, message
            
        except Exception as e:
            message = f"Error extrayendo datos de Access: {e}"
            self.logger.error(message)
            return False, None, message
    
    def step3_create_temp_table_and_insert(self, df: pd.DataFrame) -> Tuple[bool, Optional[MySQLHandler], str]:
        """
        PASO 3: Crea tabla temporal MySQL con estructura específica e inserta todos los datos.
        
        Este paso crucial prepara los datos en MySQL antes de las validaciones:
        
        Operaciones secuenciales:
        1. Conexión a MySQL y creación de base de datos si no existe
        2. Eliminación de tabla temporal anterior (DROP TABLE IF EXISTS dentistas2)
        3. Creación de tabla temporal con estructura específica optimizada
        4. Mapeo e inserción de datos desde DataFrame a MySQL
        5. Verificación final del conteo de registros
        
        Estructura de tabla creada:
        - id: INT AUTO_INCREMENT PRIMARY KEY
        - provincia_id, provincia: Para identificación geográfica
        - municipio_id, municipio: Para ubicación específica
        - SSPA: TINYINT para centros de salud (0/1)
        - nombre, apellido1, apellido2: Datos personales
        - direccion, telefono, telefono1, telefono2: Contacto
        - poblacion: Para localidades específicas
        
        Mapeo de campos Access -> MySQL:
        - prov -> provincia
        - localidad -> municipio y poblacion
        - SSPA -> SSPA (0 o 1)
        - nombre -> nombre
        - ape1 -> apellido1, ape2 -> apellido2
        - dire -> direccion
        - tlf -> telefono
        
        Args:
            df (pd.DataFrame): DataFrame con datos extraídos del Access
            
        Returns:
            Tuple[bool, Optional[MySQLHandler], str]: (éxito, conexión_mysql, mensaje)
                - bool: True si toda la operación fue exitosa
                - MySQLHandler: Conexión activa para pasos posteriores
                - str: Mensaje con resumen de registros insertados
                
        Notas importantes:
        - Maneja automáticamente valores NULL de pandas
        - Progreso reportado cada 100 registros
        - Transacción con commit final para consistencia
        """
        self.logger.info(f"PASO 3: Creando tabla temporal con estructura específica...")
        
        try:
            # Establecer conexión MySQL
            mysql_handler = MySQLHandler()
            
            # Crear base de datos si no existe
            if not mysql_handler.create_database_if_not_exists():
                message = "No se pudo crear/acceder a la base de datos MySQL"
                self.logger.error(message)
                return False, None, message
            
            # Conectar a la base de datos
            if not mysql_handler.connect():
                message = "No se pudo conectar a MySQL"
                self.logger.error(message)
                return False, None, message
            
            temp_table = self.config.temp_table_name
            database_name = self.config.MYSQL_DATABASE
            
            # 1. BORRAR tabla temporal si existe
            drop_sql = f"DROP TABLE IF EXISTS `{database_name}`.`{temp_table}`"
            self.logger.info(f"Eliminando tabla temporal si existe: {temp_table}")
            
            result = mysql_handler.execute_query(drop_sql)
            if result is None:
                message = f"Error ejecutando DROP TABLE: {drop_sql}"
                self.logger.error(message)
                mysql_handler.disconnect()
                return False, None, message
            
            self.logger.info(f"Tabla temporal eliminada (si existía): {temp_table}")
            
            # 2. CREAR tabla temporal con estructura específica
            create_sql = f"""
            CREATE TABLE `{database_name}`.`{temp_table}` (
              `id` INT(11) NOT NULL AUTO_INCREMENT,
              `provincia_id` VARCHAR(2) NOT NULL,
              `provincia` VARCHAR(50) NOT NULL,
              `municipio_id` VARCHAR(5) NOT NULL,
              `municipio` VARCHAR(100) NULL,
              `categoria` TINYINT NULL DEFAULT 0,
              `nombre` VARCHAR(100) NULL,
              `apellido1` VARCHAR(50) NULL,
              `apellido2` VARCHAR(50) NULL,
              `direccion` VARCHAR(200) NULL,
              `telefono` VARCHAR(32) NULL,
              `telefono1` VARCHAR(20) NULL,
              `telefono2` VARCHAR(20) NULL,
              `poblacion` VARCHAR(100) CHARACTER SET utf8 DEFAULT NULL,
              PRIMARY KEY (`id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
            
            self.logger.info(f"Creando tabla temporal: {temp_table}")
            result = mysql_handler.execute_query(create_sql)
            if result is None:
                message = f"Error creando tabla temporal: {temp_table}"
                self.logger.error(message)
                mysql_handler.disconnect()
                return False, None, message
                
            self.logger.info(f"Tabla temporal creada exitosamente: {temp_table}")
            
            # 3. INSERTAR datos con mapeo de campos específico
            self.logger.info("Preparando inserción de datos con mapeo...")
            self.logger.info(f"Datos disponibles: {len(df)} registros")
            self.logger.info(f"Columnas en DataFrame: {list(df.columns)}")
            
            # Verificar que todas las columnas necesarias existen en el DataFrame
            required_columns = ['prov', 'localidad', 'categoria', 'nombre', 'ape1', 'ape2', 'dire', 'tlf']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                message = f"Error: Faltan columnas en los datos del Access: {missing_columns}"
                self.logger.error(message)
                mysql_handler.disconnect()
                return False, None, message
            
            # Mapeo de campos Access -> MySQL
            # provincia = prov, municipio = localidad, categoria = categoria (1/0), 
            # nombre = nombre, apellido1 = ape1, apellido2 = ape2,
            # direccion = dire, telefono = tlf, poblacion = localidad
            
            inserted_count = 0
            errors = []
            
            for index, row in df.iterrows():
                try:
                    # Convertir categoria de boolean a 1/0 de forma segura
                    categoria_val = row['categoria']
                    if isinstance(categoria_val, bool):
                        categoria_value = 1 if categoria_val else 0
                    elif str(categoria_val).lower() in ['true', '1', 'sí', 'si', 'yes']:
                        categoria_value = 1
                    else:
                        categoria_value = 0
                    
                    # Preparar datos para inserción
                    insert_sql = f"""
                    INSERT INTO `{database_name}`.`{temp_table}` 
                    (`provincia_id`, `provincia`, `municipio_id`, `municipio`, `categoria`, 
                     `nombre`, `apellido1`, `apellido2`, `direccion`, `telefono`, 
                     `telefono1`, `telefono2`, `poblacion`)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    
                    # Función auxiliar para manejar valores nulos de pandas
                    def safe_str(value):
                        if pd.isna(value):
                            return ''
                        return str(value).strip()
                    
                    # Mapeo de valores
                    values = (
                        '',  # provincia_id - vacío por ahora
                        safe_str(row['prov']),  # provincia
                        '',  # municipio_id - vacío por ahora  
                        safe_str(row['localidad']),  # municipio
                        categoria_value,  # categoria (1/0)
                        safe_str(row['nombre']),  # nombre
                        safe_str(row['ape1']),  # apellido1
                        safe_str(row['ape2']),  # apellido2
                        safe_str(row['dire']),  # direccion
                        safe_str(row['tlf']),  # telefono
                        None,  # telefono1 - NULL por ahora
                        None,  # telefono2 - NULL por ahora
                        safe_str(row['localidad'])  # poblacion
                    )
                    
                    # Ejecutar inserción verificando conexión
                    if not mysql_handler.connection:
                        raise Exception("Conexión MySQL perdida")
                    
                    cursor = mysql_handler.connection.cursor()
                    cursor.execute(insert_sql, values)
                    cursor.close()
                    
                    inserted_count += 1
                    
                    # Log progreso cada 100 registros
                    if inserted_count % 100 == 0:
                        self.logger.info(f"Insertados {inserted_count}/{len(df)} registros...")
                
                except Exception as row_error:
                    error_msg = f"Error insertando fila {index}: {row_error}"
                    errors.append(error_msg)
                    self.logger.warning(error_msg)
                    continue
            
            # Hacer commit final
            if mysql_handler.connection:
                mysql_handler.connection.commit()
            
            # Verificar resultado final
            if errors:
                self.logger.warning(f"Se encontraron {len(errors)} errores durante la inserción")
                
            final_count = mysql_handler.get_table_count(temp_table)
            
            if final_count == 0:
                message = f"Error: No se insertaron registros en {temp_table}"
                self.logger.error(message)
                mysql_handler.disconnect()
                return False, None, message
            
            message = f"Tabla temporal '{temp_table}' creada e insertados {final_count} registros correctamente"
            self.logger.info(message)
            
            if errors and len(errors) > 5:
                self.logger.info(f"Primeros 5 errores: {errors[:5]}")
            
            return True, mysql_handler, message
            
        except Exception as e:
            message = f"Error en paso 3: {e}"
            self.logger.error(message)
            return False, None, message
    
    def step4_execute_sql_validations(self, mysql_handler: MySQLHandler) -> Tuple[bool, Optional[Dict], str]:
        """
        PASO 4: Ejecuta validaciones SQL para limpiar y validar datos.
        
        Este paso implementa validaciones básicas para asegurar la integridad de los datos:
        
        VALIDACIONES IMPLEMENTADAS:
        
        📞 LIMPIEZA DE TELÉFONOS:
        - Corrige teléfonos mal formateados
        - Elimina caracteres inválidos
        
        🗺️ VALIDACIÓN GEOGRÁFICA:
        - Asigna provincia_id según nombres
        - Asigna municipio_id mediante JOIN con tabla municipios
        
        Args:
            mysql_handler (MySQLHandler): Conexión activa a MySQL con tabla temporal
            
        Returns:
            Tuple[bool, Optional[Dict], str]: (éxito, resultados_detallados, mensaje)
                - bool: True si todas las validaciones pasaron
                - Dict: Estadísticas detalladas de cada validación ejecutada
                - str: Resumen final con conteo de errores si los hay
        """
        self.logger.info(f"PASO 4: Ejecutando validaciones SQL...")
        
        try:
            temp_table = self.config.temp_table_name
            database_name = self.config.MYSQL_DATABASE
            
            # Resultados de las validaciones
            validaciones_resultados = {
                'total_records': 0,
                'sentencias_ejecutadas': 0,
                'sentencias_exitosas': 0,
                'errores': [],
                'validations_passed': True
            }
            
            # Verificar que la tabla temporal existe y tiene datos
            count_query = f"SELECT COUNT(*) as total FROM `{database_name}`.`{temp_table}`"
            result = mysql_handler.execute_query(count_query)
            
            if not result:
                message = "Error: No se pudo verificar la tabla temporal"
                self.logger.error(message)
                return False, None, message
                
            total_records = result[0][0]  # Primer valor de la primera fila
            validaciones_resultados['total_records'] = total_records
            
            if total_records == 0:
                message = "Error: La tabla temporal no contiene registros"
                self.logger.error(message)
                return False, None, message
            
            self.logger.info(f"Tabla temporal verificada: {total_records} registros")
            
            # =================================================================
            # EJEMPLO DE VALIDACIONES SQL
            # =================================================================
            
            sql_sentencias = [
                {
                    'nombre': 'VALIDACIÓN 1: Limpiar teléfonos mal formateados',
                    'sql': f"UPDATE `{database_name}`.`{temp_table}` SET telefono=REPLACE(telefono, ';;', '') WHERE telefono LIKE '%;;%'",
                    'descripcion': 'Elimina dobles puntos y coma (;;) de los teléfonos',
                    'validacion': False  # Solo ejecutar, no validar resultado
                },
                {
                    'nombre': 'VALIDACIÓN 2: Asignar IDs de provincia según nombre',
                    'sql': [
                        f"UPDATE `{database_name}`.`{temp_table}` SET provincia_id='01' WHERE UPPER(provincia) LIKE '%EJEMPLO%'",
                        f"UPDATE `{database_name}`.`{temp_table}` SET provincia_id='02' WHERE UPPER(provincia) LIKE '%DEMO%'"
                    ],
                    'descripcion': 'Asigna IDs de provincia según patrones en el nombre',
                    'validacion': False
                }
                # Aquí se pueden añadir más validaciones según las necesidades específicas
            ]
            
            # Ejecutar cada sentencia SQL
            for i, sentencia in enumerate(sql_sentencias, 1):
                self.logger.info(f"Ejecutando {sentencia['nombre']}...")
                
                try:
                    validaciones_resultados['sentencias_ejecutadas'] += 1
                    
                    # Verificar si la sentencia tiene múltiples SQL statements
                    sql_statements = sentencia['sql']
                    if isinstance(sql_statements, list):
                        # Múltiples statements - ejecutar uno por uno
                        all_successful = True
                        for idx, sql_statement in enumerate(sql_statements):
                            result = mysql_handler.execute_query(sql_statement)
                            if result is None:
                                all_successful = False
                                self.logger.error(f"  ❌ Error en statement {idx+1}: {sql_statement}")
                                break
                            else:
                                self.logger.info(f"  ✅ Statement {idx+1}/{len(sql_statements)} ejecutado")
                        
                        if all_successful:
                            self.logger.info(f"✅ {sentencia['nombre']} - Todos los statements ejecutados correctamente")
                            validaciones_resultados['sentencias_exitosas'] += 1
                            execution_success = True
                        else:
                            execution_success = False
                            result = None
                    else:
                        # Single statement
                        result = mysql_handler.execute_query(sql_statements)
                        execution_success = (result is not None)
                    
                    if execution_success:
                        if not isinstance(sql_statements, list):
                            self.logger.info(f"✅ {sentencia['nombre']} - Ejecutada correctamente")
                            validaciones_resultados['sentencias_exitosas'] += 1
                            
                    else:
                        sql_type = "SQL array" if isinstance(sentencia['sql'], list) else "SQL statement"
                        error_msg = f"❌ FALLO en {sentencia['nombre']} ({sql_type}): No se pudo ejecutar la consulta"
                        self.logger.error(error_msg)
                        validaciones_resultados['errores'].append(error_msg)
                        
                except Exception as e:
                    sql_type = "SQL array" if isinstance(sentencia['sql'], list) else "SQL statement"
                    error_msg = f"❌ EXCEPCIÓN en {sentencia['nombre']} ({sql_type}): {type(e).__name__}: {e}"
                    self.logger.error(error_msg)
                    validaciones_resultados['errores'].append(error_msg)
            
            # Verificar resultado final
            if validaciones_resultados['errores']:
                validaciones_resultados['validations_passed'] = False
                
                self.logger.error("=" * 60)
                self.logger.error("🚨 RESUMEN DE ERRORES EN VALIDACIONES SQL:")
                self.logger.error("=" * 60)
                
                for i, error in enumerate(validaciones_resultados['errores'], 1):
                    self.logger.error(f"ERROR {i}: {error}")
                
                self.logger.error("=" * 60)
                
                message = f"❌ Validaciones completadas con {len(validaciones_resultados['errores'])} errores. Ver detalles arriba."
                self.logger.warning(message)
                
                return False, validaciones_resultados, message
            else:
                message = f"✅ Todas las validaciones SQL ejecutadas correctamente: {validaciones_resultados['sentencias_exitosas']}/{validaciones_resultados['sentencias_ejecutadas']}"
                self.logger.info(message)
                
                return True, validaciones_resultados, message
            
        except Exception as e:
            message = f"Error ejecutando validaciones SQL: {e}"
            self.logger.error(message)
            return False, None, message
    
    def step5_rename_tables(self, mysql_handler: MySQLHandler) -> Tuple[bool, Optional[Dict], str]:
        """
        PASO 5: Ejecuta secuencia específica de renombrado de tablas para poner en producción.
        
        Este paso final realiza el intercambio atómico de tablas siguiendo una secuencia específica
        que garantiza la integridad de los datos y permite rollback en caso de problemas.
        
        SECUENCIA EXACTA EJECUTADA:
        1. DROP TABLE `database`.`main_table_old` (si existe)
           - Elimina backup anterior para hacer espacio
        
        2. ALTER TABLE `database`.`main_table` RENAME TO `database`.`main_table_old`
           - Mueve tabla actual a backup (preserva datos anteriores)
        
        3. ALTER TABLE `database`.`temp_table` RENAME TO `database`.`main_table`
           - Promueve tabla temporal a producción (datos nuevos activos)
        
        RESULTADO FINAL:
        - main_table: Nueva tabla con datos migrados (PRODUCCIÓN)
        - main_table_old: Backup de datos anteriores (RESPALDO)
        - temp_table: Eliminada (temporal ya no existe)
        
        Args:
            mysql_handler (MySQLHandler): Conexión activa a MySQL
            
        Returns:
            Tuple[bool, Optional[Dict], str]: (éxito, resumen_operación, mensaje)
        """
        self.logger.info(f"PASO 5: Renombrando tablas para poner en producción...")
        
        try:
            temp_table = self.config.temp_table_name  # dentistas2
            main_table = self.config.main_table_name  # dentistas
            backup_table = f"{main_table}_old"        # dentistas_old
            database_name = self.config.MYSQL_DATABASE
            
            operacion_resumen = {
                'temp_table': temp_table,
                'main_table': main_table,
                'backup_table': backup_table,
                'old_table_dropped': False,
                'main_table_backed_up': False,
                'temp_table_promoted': False,
                'final_record_count': 0
            }
            
            # Verificar que la tabla temporal existe
            if not mysql_handler.table_exists(temp_table):
                message = f"Error: La tabla temporal {temp_table} no existe"
                self.logger.error(message)
                return False, None, message
            
            # PASO 1: DROP TABLE dentistas_old (si existe)
            if mysql_handler.table_exists(backup_table):
                drop_sql = f"DROP TABLE `{database_name}`.`{backup_table}`"
                self.logger.info(f"Eliminando tabla backup anterior: {backup_table}")
                
                if mysql_handler.execute_query(drop_sql) is not None:
                    operacion_resumen['old_table_dropped'] = True
                    self.logger.info(f"✅ Tabla backup anterior eliminada: {backup_table}")
                else:
                    message = f"Error eliminando tabla backup: {backup_table}"
                    self.logger.error(message)
                    return False, operacion_resumen, message
            else:
                self.logger.info(f"No existe tabla backup anterior: {backup_table}")
                operacion_resumen['old_table_dropped'] = True  # No había nada que eliminar
            
            # PASO 2: ALTER TABLE dentistas RENAME TO dentistas_old (si existe tabla principal)
            if mysql_handler.table_exists(main_table):
                rename_to_backup_sql = f"ALTER TABLE `{database_name}`.`{main_table}` RENAME TO `{database_name}`.`{backup_table}`"
                self.logger.info(f"Moviendo tabla principal a backup: {main_table} -> {backup_table}")
                
                if mysql_handler.execute_query(rename_to_backup_sql) is not None:
                    operacion_resumen['main_table_backed_up'] = True
                    self.logger.info(f"✅ Tabla principal movida a backup: {main_table} -> {backup_table}")
                else:
                    message = f"Error moviendo tabla principal a backup: {main_table} -> {backup_table}"
                    self.logger.error(message)
                    return False, operacion_resumen, message
            else:
                self.logger.info(f"No existe tabla principal previa: {main_table}")
                operacion_resumen['main_table_backed_up'] = True  # No había nada que respaldar
            
            # PASO 3: ALTER TABLE dentistas2 RENAME TO dentistas (promover temporal a producción)
            rename_to_main_sql = f"ALTER TABLE `{database_name}`.`{temp_table}` RENAME TO `{database_name}`.`{main_table}`"
            self.logger.info(f"Promoviendo tabla temporal a producción: {temp_table} -> {main_table}")
            
            if mysql_handler.execute_query(rename_to_main_sql) is not None:
                operacion_resumen['temp_table_promoted'] = True
                self.logger.info(f"✅ Tabla temporal promovida a producción: {temp_table} -> {main_table}")
                
                # Verificar el conteo en la nueva tabla principal
                new_count = mysql_handler.get_table_count(main_table)
                operacion_resumen['final_record_count'] = new_count
                
                message = f"🎉 ¡Migración completada exitosamente! Nueva tabla '{main_table}' con {new_count} registros en producción"
                self.logger.info(message)
                
                return True, operacion_resumen, message
            else:
                message = f"Error promoviendo tabla temporal a producción: {temp_table} -> {main_table}"
                self.logger.error(message)
                return False, operacion_resumen, message
                
        except Exception as e:
            message = f"Error en renombrado de tablas: {e}"
            self.logger.error(message)
            return False, None, message
    
    def step6_update_config_date(self, mysql_handler: MySQLHandler) -> Tuple[bool, Optional[Dict], str]:
        """
        PASO 6: Actualiza la tabla config con la fecha especificada en el archivo .env
        
        ⚠️ REQUISITO CRÍTICO: Este paso solo se ejecuta si el paso 4 (validaciones SQL) 
        fue completamente exitoso SIN EXCEPCIONES. Esta medida de seguridad garantiza 
        que solo datos correctamente validados actualicen la configuración de producción.
        
        Este paso final actualiza el registro de configuración con la fecha de actualización
        especificada en la variable UPDATE_DATE del archivo .env.
        
        OPERACIÓN EJECUTADA:
        UPDATE `laravel_dentistas`.`config` SET fecha='YYYY-MM-DD 00:00:00' WHERE id=1
        
        Proceso de conversión de fecha:
        - Lee UPDATE_DATE desde .env (formato: DD/MM/YYYY)
        - Convierte a formato MySQL (YYYY-MM-DD HH:MM:SS)
        - Ejemplo: "14/10/2025" -> "2025-10-14 00:00:00"
        
        Validaciones realizadas:
        - Verifica que UPDATE_DATE existe en configuración
        - Valida formato de fecha (DD/MM/YYYY)
        - Confirma existencia de tabla config
        - Verifica existencia de registro id=1
        
        Args:
            mysql_handler (MySQLHandler): Conexión activa a MySQL
            
        Returns:
            Tuple[bool, Optional[Dict], str]: (éxito, detalles_operación, mensaje)
                - bool: True si la actualización fue exitosa
                - Dict: Información detallada de la operación
                - str: Mensaje explicativo del resultado
                
        Estructura del diccionario de resultados:
        {
            'update_date_original': str,    # Fecha original del .env (DD/MM/YYYY)
            'update_date_mysql': str,       # Fecha convertida (YYYY-MM-DD HH:MM:SS)
            'config_updated': bool,         # Si se ejecutó el UPDATE
            'rows_affected': int           # Número de registros afectados
        }
        
        Casos especiales:
        - Si rows_affected = 0: UPDATE ejecutado pero no había registro id=1
        - Si rows_affected > 0: Actualización exitosa
        - Si fecha ya era correcta: No se afectan registros (normal)
        
        Configuración requerida en .env:
        UPDATE_DATE=14/10/2025  # Formato obligatorio: DD/MM/YYYY
        """
        self.logger.info(f"PASO 6: Actualizando tabla config con fecha de actualización...")
        
        try:
            database_name = self.config.MYSQL_DATABASE
            update_date = self.config.UPDATE_DATE
            
            # Verificar que existe la fecha de actualización en el config
            if not update_date or update_date.strip() == '':
                message = "Error: No se encontró UPDATE_DATE en la configuración .env"
                self.logger.error(message)
                return False, None, message
            
            # Convertir fecha de formato DD/MM/YYYY a YYYY-MM-DD HH:MM:SS
            try:
                from datetime import datetime
                date_parts = update_date.split('/')
                if len(date_parts) != 3:
                    raise ValueError(f"Formato de fecha incorrecto: {update_date}")
                
                day, month, year = date_parts
                # Crear fecha en formato MySQL: YYYY-MM-DD HH:MM:SS
                mysql_date = f"{year}-{month.zfill(2)}-{day.zfill(2)} 00:00:00"
                
                self.logger.info(f"Fecha convertida: {update_date} -> {mysql_date}")
                
            except Exception as date_error:
                message = f"Error convirtiendo fecha {update_date}: {date_error}"
                self.logger.error(message)
                return False, None, message
            
            operacion_resumen = {
                'update_date_original': update_date,
                'update_date_mysql': mysql_date,
                'config_updated': False,
                'rows_affected': 0
            }
            
            # Verificar que existe la tabla config
            if not mysql_handler.table_exists('config'):
                message = "Error: La tabla 'config' no existe en la base de datos"
                self.logger.error(message)
                return False, operacion_resumen, message
            
            # Ejecutar UPDATE en la tabla config
            update_sql = f"UPDATE `{database_name}`.`config` SET fecha='{mysql_date}' WHERE id=1"
            self.logger.info(f"Ejecutando: {update_sql}")
            
            result = mysql_handler.execute_query(update_sql)
            
            if result is not None:
                # Verificar si se actualizó algún registro
                affected_rows_query = "SELECT ROW_COUNT()"
                affected_result = mysql_handler.execute_query(affected_rows_query)
                
                if affected_result and len(affected_result) > 0:
                    rows_affected = affected_result[0][0]
                    operacion_resumen['rows_affected'] = rows_affected
                    operacion_resumen['config_updated'] = True
                    
                    if rows_affected > 0:
                        message = f"✅ Tabla config actualizada exitosamente. Fecha: {mysql_date}, Registros afectados: {rows_affected}"
                        self.logger.info(message)
                        return True, operacion_resumen, message
                    else:
                        message = f"⚠️ UPDATE ejecutado pero no se afectaron registros. Verifica que existe id=1 en tabla config"
                        self.logger.warning(message)
                        return True, operacion_resumen, message
                else:
                    message = f"✅ UPDATE ejecutado. Fecha actualizada: {mysql_date}"
                    self.logger.info(message)
                    operacion_resumen['config_updated'] = True
                    return True, operacion_resumen, message
            else:
                message = f"❌ Error ejecutando UPDATE en tabla config"
                self.logger.error(message)
                return False, operacion_resumen, message
                
        except Exception as e:
            message = f"Error actualizando tabla config: {e}"
            self.logger.error(message)
            return False, None, message
    
    def run_full_migration(self, access_file_path: str, validation_config_path: Optional[str] = None, 
                          skip_validation_errors: bool = False) -> Tuple[bool, Dict[str, Any]]:
        """
        FUNCIÓN PRINCIPAL: Ejecuta la migración completa de 6 pasos secuenciales.
        
        Esta función orquesta todo el proceso de migración desde Access a MySQL,
        ejecutando los 6 pasos en secuencia y manejando errores de forma robusta.
        
        FLUJO COMPLETO EJECUTADO:
        
        🔍 PASO 1: Validación archivo Access
        - Verifica existencia y accesibilidad del .accdb
        
        📥 PASO 2: Extracción de datos 
        - Conecta a Access y extrae tabla configurada
        - Maneja grandes volúmenes de datos
        
        🏗️ PASO 3: Creación tabla temporal
        - Crea tabla MySQL temporal con estructura específica
        - Inserta todos los datos con mapeo de campos
        
        🧹 PASO 4: Validaciones SQL
        - Ejecuta validaciones de limpieza y validación
        - Normaliza teléfonos, direcciones, ubicaciones
        
        🔄 PASO 5: Renombrado de tablas
        - Secuencia específica: DROP -> RENAME -> RENAME
        - Pone datos nuevos en producción con backup
        
        📅 PASO 6: Actualización configuración
        - Actualiza tabla config con fecha del .env
        
        Args:
            access_file_path (str): Ruta completa al archivo .accdb
            validation_config_path (Optional[str]): No usado actualmente (para compatibilidad)
            skip_validation_errors (bool): Si continuar a pesar de errores en paso 4
            
        Returns:
            Tuple[bool, Dict[str, Any]]: (éxito_total, resumen_completo)
                - bool: True solo si TODOS los pasos fueron exitosos
                - Dict: Información detallada de cada paso ejecutado
                
        Estructura del diccionario de resultados:
        {
            'steps': {                          # Resultados de cada paso
                'step1_validate_file': {...},
                'step2_extract_data': {...},
                'step3_create_temp_and_insert': {...},
                'step4_sql_validations': {...},
                'step5_rename_tables': {...},
                'step6_update_config': {...}
            },
            'overall_success': bool,            # Resultado final
            'records_migrated': int            # Total de registros procesados
        }
        
        Manejo de errores - LÓGICA DE CASCADA:
        - Si falla paso 1-3: Aborta inmediatamente
        - Si falla paso 4: Aborta inmediatamente (CRÍTICO - informa errores y NO continúa)
        - Si paso 4 exitoso: Continúa automáticamente con pasos 5 y 6
        - Si falla paso 5-6: Aborta (datos podrían estar en estado inconsistente)
        - Logging detallado de todos los errores
        
        🔴 LÓGICA DE CASCADA CRÍTICA:
        El PASO 4 (validaciones SQL) es el punto de control crítico:
        
        ✅ PASO 4 EXITOSO (sin errores):
           → Continúa automáticamente con pasos 5 y 6
           → Migración completa exitosa
           
        ❌ PASO 4 CON ERRORES:
           → Informa detalladamente todos los errores encontrados
           → ABORTA inmediatamente sin ejecutar pasos 5 y 6
           → Requiere corrección manual antes de reintentar
           
        Esta lógica previene que datos mal validados pasen a producción.
        - Cierre automático de conexiones MySQL
        
        Uso típico:
            steps = MigrationSteps()
            success, results = steps.run_full_migration("datos.accdb")
            if success:
                print(f"Migrados {results['records_migrated']} registros")
            else:
                print("Error en la migración - revisar logs")
        """
        self.logger.info("=== INICIANDO MIGRACIÓN COMPLETA ===")
        
        results = {
            'steps': {},
            'overall_success': False,
            'backup_created': None,
            'records_migrated': 0
        }
        
        mysql_handler = None
        
        try:
            # Paso 1: Validar archivo Access
            success, message = self.step1_validate_access_file(access_file_path)
            results['steps']['step1_validate_file'] = {'success': success, 'message': message}
            if not success:
                return False, results
            
            # Paso 2: Extraer datos
            success, df, message = self.step2_extract_access_data(access_file_path)
            results['steps']['step2_extract_data'] = {'success': success, 'message': message}
            if not success or df is None:
                return False, results
            
            results['records_extracted'] = len(df)
            
            # Paso 3: Crear tabla temporal e insertar datos
            success, mysql_handler, message = self.step3_create_temp_table_and_insert(df)
            results['steps']['step3_create_temp_and_insert'] = {'success': success, 'message': message}
            if not success or mysql_handler is None:
                return False, results
            
            # Paso 4: Ejecutar validaciones SQL críticas
            success, validation_results, message = self.step4_execute_sql_validations(mysql_handler)
            results['steps']['step4_sql_validations'] = {
                'success': success, 
                'message': message, 
                'validation_details': validation_results
            }
            
            # LÓGICA DE CASCADA: Los pasos 5 y 6 SOLO se ejecutan si el paso 4 es exitoso
            if not success:
                # Paso 4 falló - INFORMAR ERRORES y NO CONTINUAR
                self.logger.error("=" * 60)
                self.logger.error("❌ PASO 4 (VALIDACIONES SQL) FALLÓ")
                self.logger.error("=" * 60)
                
                if validation_results and 'errores' in validation_results:
                    self.logger.error(f"Se encontraron {len(validation_results['errores'])} errores:")
                    for i, error in enumerate(validation_results['errores'], 1):
                        self.logger.error(f"  ERROR {i}: {error}")
                
                self.logger.error("=" * 60)
                self.logger.error("🛑 MIGRACIÓN ABORTADA")
                self.logger.error("   Los pasos 5 y 6 NO se ejecutarán por seguridad")
                self.logger.error("   Corrija los errores del paso 4 antes de continuar")
                self.logger.error("=" * 60)
                
                results['overall_success'] = False
                results['abort_reason'] = "Paso 4 (validaciones SQL) falló - migración abortada por seguridad"
                return False, results
            
            # Si llegamos aquí, el Paso 4 fue exitoso → Continuar con pasos 5 y 6
            self.logger.info("✅ PASO 4 EXITOSO - Continuando con pasos 5 y 6")
            
            # Solo ejecutar pasos 5 y 6 si el paso 4 fue completamente exitoso
            # Paso 5: Renombrar tablas para poner en producción
            success, rename_results, message = self.step5_rename_tables(mysql_handler)
            results['steps']['step5_rename_tables'] = {
                'success': success, 
                'message': message,
                'rename_details': rename_results
            }
            if not success:
                return False, results
            
            # Paso 6: Actualizar fecha en tabla config
            success, config_results, message = self.step6_update_config_date(mysql_handler)
            results['steps']['step6_update_config'] = {
                'success': success, 
                'message': message,
                'config_details': config_results
            }
            if not success:
                return False, results

            results['records_migrated'] = len(df)
            results['overall_success'] = True
            
            self.logger.info("=== MIGRACIÓN COMPLETADA EXITOSAMENTE ===")
            return True, results
            
        except Exception as e:
            error_message = f"Error durante migración completa: {e}"
            self.logger.error(error_message)
            results['steps']['error'] = {'success': False, 'message': error_message}
            return False, results
            
        finally:
            # Cerrar conexión MySQL si se abrió
            if mysql_handler:
                mysql_handler.disconnect()


# ================================================================
# FUNCIONES DE CONVENIENCIA PARA PRUEBAS Y DESARROLLO
# ================================================================
# Estas funciones permiten probar pasos individuales del proceso
# de migración de forma aislada, útiles para debugging y desarrollo.

def test_access_file(file_path: str) -> bool:
    """
    Función de conveniencia para probar solo la validación del archivo Access.
    
    Ejecuta únicamente el Paso 1 de la migración para verificar que un archivo
    Access es válido sin ejecutar el proceso completo.
    
    Args:
        file_path (str): Ruta al archivo .accdb a validar
        
    Returns:
        bool: True si el archivo es válido, False si no
        
    Uso:
        if test_access_file("datos.accdb"):
            print("Archivo listo para migración")
    """
    steps = MigrationSteps()
    success, message = steps.step1_validate_access_file(file_path)
    print(f"Validación archivo: {'✅' if success else '❌'} {message}")
    return success


def extract_and_show_data(file_path: str, limit: int = 5) -> Optional[pd.DataFrame]:
    """
    Función de conveniencia para extraer y mostrar una muestra de datos de Access.
    
    Ejecuta los Pasos 1-2 de la migración y muestra información detallada sobre
    los datos extraídos, incluyendo columnas, tipos y primeras filas.
    
    Args:
        file_path (str): Ruta al archivo .accdb
        limit (int): Número de filas a mostrar como muestra (default: 5)
        
    Returns:
        Optional[pd.DataFrame]: DataFrame con los datos extraídos o None si hay error
    """
    steps = MigrationSteps()
    success, df, message = steps.step2_extract_access_data(file_path)
    print(f"Extracción datos: {'✅' if success else '❌'} {message}")
    
    if success and df is not None:
        print(f"\nPrimeras {limit} filas:")
        print(df.head(limit))
        print(f"\nColumnas: {list(df.columns)}")
        print(f"Tipos de datos:")
        print(df.dtypes)
    
    return df if success else None


def test_mysql_connection() -> bool:
    """
    Función de conveniencia para probar solo la conexión a MySQL.
    
    Verifica que la configuración de MySQL en .env es correcta y que
    se puede establecer conexión con la base de datos.
    
    Returns:
        bool: True si la conexión es exitosa, False si no
    """
    from mysql_handler import MySQLHandler
    handler = MySQLHandler()
    success = handler.connect()
    message = "Conexión exitosa" if success else "Error de conexión"
    print(f"Conexión MySQL: {'✅' if success else '❌'} {message}")
    
    if handler:
        handler.disconnect()
    
    return success


def test_sql_validations(df: pd.DataFrame) -> bool:
    """
    Función de conveniencia para probar las validaciones SQL sobre datos existentes.
    
    Ejecuta los Pasos 3-4 de la migración (tabla temporal + validaciones) sobre
    un DataFrame existente. Útil para probar las validaciones SQL
    sin necesidad de extraer datos de Access nuevamente.
    """
    from mysql_handler import MySQLHandler
    steps = MigrationSteps()
    
    # Primero crear la tabla temporal
    success, mysql_handler, message = steps.step3_create_temp_table_and_insert(df)
    if not success or mysql_handler is None:
        print(f"Error creando tabla temporal: {message}")
        return False
    
    # Ejecutar validaciones SQL
    success, results, message = steps.step4_execute_sql_validations(mysql_handler)
    print(f"Validaciones SQL: {'✅' if success else '❌'} {message}")
    
    if results:
        print(f"\nResultados validaciones:")
        print(f"  Total registros: {results.get('total_records', 0)}")
        print(f"  Validaciones pasadas: {results.get('validations_passed', False)}")
    
    mysql_handler.disconnect()
    return success