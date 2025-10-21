
#!/usr/bin/env python3
"""
APLICACIÓN PRINCIPAL: Migrador de Datos desde Access a MySQL

Este sistema migra datos desde archivos Microsoft Access (.accdb) 
a una base de datos MySQL utilizando un proceso robusto de 6 pasos secuenciales.

SISTEMA DE 6 PASOS:
==================
1. 📋 Validación archivo Access - Verifica existencia y accesibilidad
2. 📥 Extracción de datos - Lee tabla fuente completa
3. 🏗️ Creación tabla temporal - Inserta datos en MySQL con estructura específica
4. 🧹 Validaciones SQL críticas - Sentencias de limpieza y normalización
5. 🔄 Renombrado de tablas - Secuencia específica para poner en producción
6. 📅 Actualización configuración - Actualiza fecha en tabla config

CARACTERÍSTICAS PRINCIPALES:
===========================
- Manejo robusto de errores con logging detallado
- Validaciones exhaustivas de datos configurables
- Normalización automática de campos de texto y números
- Sistema de backup automático de datos existentes
- Configuración basada en archivos .env
- Soporte para cualquier tabla de Access con estructura compatible

CONFIGURACIÓN REQUERIDA (.env):
==============================
MYSQL_HOST=ip_servidor
MYSQL_DATABASE=nombre_bd
MYSQL_USER=usuario
MYSQL_PASSWORD=contraseña
ACCESS_FILE_PATH=ruta/al/archivo.accdb
UPDATE_DATE=fecha_actual

USO:
====
Modo interactivo (recomendado):
    python main.py

Modo directo:
    python main.py archivo.accdb
    python main.py --use-default

RESULTADO:
==========
- Tabla principal en producción con datos migrados
- Tabla backup como respaldo
- Tabla config actualizada con fecha de migración
- Log detallado en 'access_migration.log'

Autor: Sistema de Migración Access-MySQL
Versión: 6.0 - Sistema completo operacional
"""

import logging
import os
import sys
from pathlib import Path
import argparse
from datetime import datetime
from typing import Optional

# Importar módulos locales
from config import Config

def setup_logging():
    """
    Configura el sistema de logging para toda la aplicación.
    
    Establece un sistema de logging dual que registra información tanto
    en archivo como en consola, con formato detallado que incluye timestamp,
    nombre del módulo, nivel y mensaje.
    
    Configuración aplicada:
    - Nivel de logging desde .env (default: INFO)
    - Archivo de log desde .env (default: access_migration.log)
    - Formato: YYYY-MM-DD HH:MM:SS - módulo - NIVEL - mensaje
    - Encoding UTF-8 para caracteres especiales
    
    Returns:
        logging.Logger: Logger configurado para el módulo principal
        
    Archivos generados:
    - access_migration.log: Registro completo de todas las operaciones
    """
    config = Config()
    
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(config.LOG_FILE, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info("Sistema de logging configurado")
    return logger

# Funciones auxiliares movidas a migration_steps.py

def migrate_data(access_file_path: str, validation_config_path: Optional[str] = None, 
                        interactive: bool = True) -> bool:
    """
    Función principal para migrar datos usando el sistema de 6 pasos
    
    Args:
        access_file_path (str): Ruta al archivo .accdb
        validation_config_path (str, optional): Ruta al archivo de validaciones (no usado actualmente)
        interactive (bool): Si preguntar al usuario en caso de errores de validación
        
    Returns:
        bool: True si la migración es exitosa, False si no
    """
    logger = logging.getLogger(__name__)
    
    try:
        from migration_steps import MigrationSteps
        
        logger.info("=== INICIANDO MIGRACIÓN DE 6 PASOS ===")
        logger.info(f"Archivo Access: {access_file_path}")
        
        steps = MigrationSteps()
        
        # Ejecutar migración completa de 6 pasos
        success, results = steps.run_full_migration(
            access_file_path=access_file_path,
            validation_config_path=validation_config_path,
            skip_validation_errors=not interactive  # Si no es interactivo, continuar con errores
        )
        
        # Mostrar resumen detallado
        logger.info("=== RESUMEN DE PASOS EJECUTADOS ===")
        for step_name, step_result in results.get('steps', {}).items():
            status = "✅" if step_result['success'] else "❌"
            logger.info(f"{status} {step_name}: {step_result['message']}")
        
        if success:
            logger.info(f"✅ MIGRACIÓN EXITOSA: {results.get('records_migrated', 0)} registros procesados")
            logger.info("🎯 Los 6 pasos fueron ejecutados:")
            logger.info("   1. ✅ Validación archivo Access")
            logger.info("   2. ✅ Extracción de datos")  
            logger.info("   3. ✅ Creación tabla temporal e inserción")
            logger.info("   4. ✅ Validaciones SQL críticas")
            logger.info("   5. ✅ Renombrado de tablas")
            logger.info("   6. ✅ Actualización tabla config")
        else:
            logger.error("❌ LA MIGRACIÓN FALLÓ")
            
            # Mostrar detalles de pasos fallidos
            for step_name, step_result in results.get('steps', {}).items():
                if not step_result.get('success', True):
                    logger.error(f"- FALLO EN {step_name}: {step_result.get('message', 'Error desconocido')}")
        
        return success
        
    except Exception as e:
        logger.error(f"Error durante la migración: {e}")
        return False

def main():
    """
    Función principal de la aplicación con soporte para modo interactivo y línea de comandos.
    
    Esta función maneja dos modos de operación:
    
    MODO INTERACTIVO (sin argumentos):
    - Muestra interfaz amigable con información de los 6 pasos
    - Presenta configuración actual (base de datos, fecha, archivo)
    - Permite usar archivo configurado en .env o especificar uno nuevo
    - Ejecución con confirmaciones y feedback visual
    
    MODO LÍNEA DE COMANDOS (con argumentos):
    - Soporte para archivos específicos o uso de configuración por defecto
    - Ejecución directa sin interacciones
    - Ideal para scripts automatizados o cron jobs
    
    Argumentos soportados:
    - archivo.accdb: Ruta específica al archivo Access
    - --use-default: Usar archivo configurado en .env
    - --interactive: Forzar modo interactivo (redundante)
    
    Proceso ejecutado:
    1. Configuración de logging
    2. Análisis de argumentos de línea de comandos
    3. Determinación del archivo Access a usar
    4. Ejecución de migración completa de 6 pasos
    5. Reporte de resultados finales
    
    Códigos de salida:
    - 0: Migración exitosa
    - 1: Error en la migración
    
    Ejemplos de uso:
        python main.py                          # Modo interactivo
        python main.py datos.accdb              # Archivo específico
        python main.py --use-default            # Usar .env
    """
    logger = setup_logging()
    
    # Configurar argumentos de línea de comandos
    parser = argparse.ArgumentParser(description='Migrar datos desde Access a MySQL')
    parser.add_argument('access_file', nargs='?', help='Ruta al archivo .accdb (opcional si está configurado en .env)')
    parser.add_argument('--validations', '-v', help='Ruta al archivo de configuración de validaciones', default=None)
    parser.add_argument('--interactive', '-i', action='store_true', help='Modo interactivo')
    parser.add_argument('--use-default', '-d', action='store_true', help='Usar archivo Access configurado por defecto')
    
    # Si no se proporcionan argumentos, usar modo interactivo
    if len(sys.argv) == 1:
        print("=== MIGRADOR DE DATOS ACCESS A MYSQL ===")
        print("De Access (.accdb) a MySQL")
        print()
        print("🔄 Sistema de migración de 6 pasos:")
        print("   1. Validación archivo Access") 
        print("   2. Extracción de datos")
        print("   3. Creación tabla temporal e inserción")
        print("   4. Validaciones SQL críticas")
        print("   5. Renombrado de tablas")
        print("   6. Actualización tabla config")
        print()
        
        config = Config()
        
        # Mostrar configuración actual
        print(f"📋 Configuración actual:")
        print(f"   Base de datos: {config.MYSQL_DATABASE}")
        print(f"   Fecha actualización: {config.UPDATE_DATE}")
        print()
        
        # Verificar si hay archivo Access configurado por defecto
        if config.has_default_access_file():
            print(f"📁 Archivo Access configurado: {config.ACCESS_FILE_PATH}")
            use_default = input("¿Usar el archivo configurado por defecto? (S/n): ").strip().lower()
            
            if use_default in ['', 's', 'si', 'sí', 'y', 'yes']:
                access_file = config.ACCESS_FILE_PATH
            else:
                access_file = input("Ingrese la ruta al archivo .accdb: ").strip()
        else:
            access_file = input("Ingrese la ruta al archivo .accdb: ").strip()
        
        if not access_file:
            print("Error: Debe proporcionar la ruta al archivo Access")
            return
        
        print(f"\n🚀 Iniciando migración de 6 pasos...")
        print(f"📁 Archivo: {access_file}")
        print("=" * 60)
        
        success = migrate_data(access_file, None, interactive=True)
        
    else:
        args = parser.parse_args()
        config = Config()
        
        # Determinar qué archivo Access usar
        if args.use_default and config.has_default_access_file():
            access_file = config.ACCESS_FILE_PATH
            print(f"Usando archivo configurado por defecto: {access_file}")
        elif args.access_file:
            access_file = args.access_file
        elif config.has_default_access_file():
            access_file = config.ACCESS_FILE_PATH
            print(f"No se especificó archivo, usando configurado por defecto: {access_file}")
        else:
            print("Error: Debe especificar la ruta al archivo .accdb o configurar ACCESS_FILE_PATH en .env")
            return
        
        success = migrate_data(access_file, None, interactive=False)
    
    if success:
        print("\n✅ Migración completada exitosamente")
        logger.info("=== MIGRACIÓN COMPLETADA EXITOSAMENTE ===")
    else:
        print("\n❌ La migración falló")
        logger.error("=== MIGRACIÓN FALLÓ ===")
        sys.exit(1)

if __name__ == "__main__":
    main() 