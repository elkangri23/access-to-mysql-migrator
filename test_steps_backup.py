#!/usr/bin/env python3
"""
Script para probar los pasos de migración individualmente
Permite ejecutar y probar cada paso por separado
"""

import sys
import argparse
from migration_steps import (
    MigrationSteps, 
    test_access_file, 
    extract_and_show_data, 
    test_mysql_connection,
    test_sql_validations
)
from config import Config


def test_step1():
    """Prueba el paso 1: Validación de archivo Access"""
    print("=== PRUEBA PASO 1: VALIDACIÓN ARCHIVO ACCESS ===")
    config = Config()
    
    if config.has_default_access_file():
        file_path = config.ACCESS_FILE_PATH
        print(f"Usando archivo configurado: {file_path}")
    else:
        file_path = input("Ingrese ruta al archivo .accdb: ").strip()
    
    success = test_access_file(file_path)
    return success, file_path


def test_step2():
    """Prueba el paso 2: Extracción de datos"""
    print("=== PRUEBA PASO 2: EXTRACCIÓN DE DATOS ===")
    success, file_path = test_step1()
    
    if not success:
        print("❌ No se puede continuar sin un archivo válido")
        return None
    
    df = extract_and_show_data(file_path, limit=10)
    return df


def test_step3():
    """Prueba el paso 3: Crear tabla temporal e insertar datos"""
    print("=== PRUEBA PASO 3: CREAR TABLA TEMPORAL E INSERTAR ===")
    df = test_step2()
    
    if df is None:
        print("❌ No se puede continuar sin datos")
        return False
    
    steps = MigrationSteps()
    success, mysql_handler, message = steps.step3_create_temp_table_and_insert(df)
    print(f"Crear tabla temporal: {'✅' if success else '❌'} {message}")
    
    if mysql_handler:
        mysql_handler.disconnect()
    
    return success


def test_step4():
    """Prueba el paso 4: Validaciones SQL críticas"""
    print("=== PRUEBA PASO 4: VALIDACIONES SQL CRÍTICAS ===")
    
    # Necesitamos datos y tabla temporal creada
    df = test_step2()
    if df is None:
        print("❌ No se puede continuar sin datos")
        return False
    
    # Primero ejecutar paso 3 para crear la tabla temporal
    if not test_step3():
        print("❌ No se puede continuar sin tabla temporal")
        return False
    
    success = test_sql_validations(df)
    return success


def test_step5():
    """Prueba el paso 5: Renombrar tablas para producción"""
    print("=== PRUEBA PASO 5: RENOMBRAR TABLAS ===")
    
    # Necesitamos tabla temporal creada
    df = test_step2()
    if df is None:
        print("❌ No se puede continuar sin datos")
        return False
    
    # Crear tabla temporal primero
    steps = MigrationSteps()
    success, mysql_handler, message = steps.step3_create_temp_table_and_insert(df)
    
    if not success or mysql_handler is None:
        print(f"❌ Error creando tabla temporal: {message}")
        return False
    
    # Ejecutar paso 5: renombrar tablas
    success, rename_results, message = steps.step5_rename_tables(mysql_handler)
    print(f"Renombrar tablas: {'✅' if success else '❌'} {message}")
    
    if rename_results:
        print(f"  Tabla temporal: {rename_results['temp_table']}")
        print(f"  Tabla principal: {rename_results['main_table']}")
        print(f"  Backup table: {rename_results['backup_table']}")
        print(f"  Tabla backup anterior eliminada: {rename_results['old_table_dropped']}")
        print(f"  Tabla principal respaldada: {rename_results['main_table_backed_up']}")
        print(f"  Tabla temporal promovida: {rename_results['temp_table_promoted']}")
        print(f"  Registros finales: {rename_results['final_record_count']}")
    
    mysql_handler.disconnect()
    return success


def test_step6():
    """Prueba el paso 6: Actualizar tabla config con fecha"""
    print("=== PRUEBA PASO 6: ACTUALIZAR TABLA CONFIG ===")
    
    from mysql_handler import MySQLHandler
    
    # Establecer conexión MySQL
    mysql_handler = MySQLHandler()
    
    if not mysql_handler.connect():
        print("❌ Error: No se pudo conectar a MySQL")
        return False
    
    print("✅ Conexión MySQL establecida")
    
    # Verificar que existe la tabla config usando el método table_exists
    if not mysql_handler.table_exists("config"):
        print("❌ Error: La tabla 'config' no existe")
        mysql_handler.disconnect()
        return False
    
    print("✅ Tabla 'config' encontrada")
    
    # Mostrar estado actual
    current_config = mysql_handler.execute_query("SELECT id, fecha FROM config WHERE id=1")
    if current_config:
        print(f"📋 Estado actual tabla config:")
        for row in current_config:
            print(f"   ID: {row[0]}, Fecha: {row[1]}")
    else:
        print("⚠️ No se encontró registro con id=1 en tabla config")
    
    # Ejecutar paso 6
    steps = MigrationSteps()
    success, config_results, message = steps.step6_update_config_date(mysql_handler)
    print(f"Actualizar config: {'✅' if success else '❌'} {message}")
    
    if config_results:
        print(f"  Fecha original: {config_results['update_date_original']}")
        print(f"  Fecha MySQL: {config_results['update_date_mysql']}")
        print(f"  Config actualizado: {config_results['config_updated']}")
        print(f"  Registros afectados: {config_results['rows_affected']}")
    
    # Mostrar estado final
    final_config = mysql_handler.execute_query("SELECT id, fecha FROM config WHERE id=1")
    if final_config:
        print(f"📋 Estado final tabla config:")
        for row in final_config:
            print(f"   ID: {row[0]}, Fecha: {row[1]}")
    
    mysql_handler.disconnect()
    return success


def test_full_workflow():
    """Prueba el flujo completo paso a paso con confirmaciones"""
    print("=== PRUEBA FLUJO COMPLETO PASO A PASO ===")
    
    config = Config()
    
    # Obtener archivo Access
    if config.has_default_access_file():
        print(f"Archivo configurado: {config.ACCESS_FILE_PATH}")
        use_default = input("¿Usar archivo configurado? (S/n): ").strip().lower()
        file_path = config.ACCESS_FILE_PATH if use_default in ['', 's', 'si', 'sí'] else input("Archivo .accdb: ").strip()
    else:
        file_path = input("Archivo .accdb: ").strip()
    
    # Obtener archivo de validaciones
    validation_file = input("Archivo validaciones (Enter=predeterminado): ").strip()
    validation_file = validation_file if validation_file else None
    
    # Preguntar si continuar con errores de validación
    skip_errors = input("¿Continuar si hay errores de validación? (s/N): ").strip().lower()
    skip_errors = skip_errors in ['s', 'si', 'sí', 'y', 'yes']
    
    print("\n" + "="*50)
    print("INICIANDO MIGRACIÓN PASO A PASO")
    print("="*50)
    
    # Ejecutar migración
    steps = MigrationSteps()
    success, results = steps.run_full_migration(file_path, validation_file, skip_errors)
    
    # Mostrar resultados detallados
    print("\n" + "="*50)
    print("RESUMEN DE PASOS")
    print("="*50)
    
    for step_name, step_result in results.get('steps', {}).items():
        status = "✅" if step_result['success'] else "❌"
        print(f"{status} {step_name}: {step_result['message']}")
    
    if results.get('backup_created'):
        print(f"\n📁 Backup creado: {results['backup_created']}")
    
    print(f"\n📊 Registros migrados: {results.get('records_migrated', 0)}")
    print(f"🎯 Éxito total: {'✅' if success else '❌'}")
    
    return success


def interactive_menu():
    """Menú interactivo para seleccionar qué probar"""
    while True:
        print("\n" + "="*50)
        print("PRUEBAS DE PASOS DE MIGRACIÓN")
        print("="*50)
        print("1. Probar Paso 1: Validar archivo Access")
        print("2. Probar Paso 2: Extraer datos de Access")
        print("3. Probar Paso 3: Crear tabla temporal e insertar")
        print("4. Probar Paso 4: Validaciones SQL críticas")
        print("5. Probar Paso 5: Renombrar tablas")
        print("6. Probar Paso 6: Actualizar tabla config")
        print("7. Probar flujo completo paso a paso")
        print("8. Mostrar configuración actual")
        print("0. Salir")
        
        choice = input("\nSeleccione opción (0-8): ").strip()
        
        if choice == '0':
            break
        elif choice == '1':
            test_step1()
        elif choice == '2':
            test_step2()
        elif choice == '3':
            test_step3()
        elif choice == '4':
            test_step4()
        elif choice == '5':
            test_step5()
        elif choice == '6':
            test_step6()
        elif choice == '7':
            test_full_workflow()
        elif choice == '8':
            show_current_config()
        else:
            print("❌ Opción inválida")
        
        input("\nPresione Enter para continuar...")


def show_current_config():
    """Muestra la configuración actual"""
    print("=== CONFIGURACIÓN ACTUAL ===")
    config = Config()
    
    print(f"MySQL Host: {config.MYSQL_HOST}")
    print(f"MySQL Database: {config.MYSQL_DATABASE}")
    print(f"MySQL User: {config.MYSQL_USER}")
    
    table_names = config.get_table_names()
    print(f"\nTablas:")
    for key, value in table_names.items():
        print(f"  {key}: {value}")
    
    print(f"\nArchivo Access: {config.ACCESS_FILE_PATH if config.ACCESS_FILE_PATH else 'No configurado'}")
    print(f"Tabla origen: {config.TABLE_NAME}")
    print(f"Fecha actualización: {config.UPDATE_DATE if config.UPDATE_DATE else 'No configurado'}")
    print(f"Archivo validaciones: {config.VALIDATION_CONFIG_FILE}")


def main():
    """Función principal"""
    parser = argparse.ArgumentParser(description='Probar pasos de migración individualmente')
    parser.add_argument('--step', '-s', type=int, choices=[1,2,3,4,5,6], help='Ejecutar paso específico (1-6)')
    parser.add_argument('--interactive', '-i', action='store_true', help='Modo interactivo')
    parser.add_argument('--config', '-c', action='store_true', help='Mostrar configuración')
    
    args = parser.parse_args()
    
    # Configurar logging básico
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    if args.config:
        show_current_config()
    elif args.step:
        if args.step == 1:
            test_step1()
        elif args.step == 2:
            test_step2()
        elif args.step == 3:
            test_step3()
        elif args.step == 4:
            test_step4()
        elif args.step == 5:
            test_step5()
        elif args.step == 6:
            test_step6()
    elif args.interactive or len(sys.argv) == 1:
        interactive_menu()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()