#!/usr/bin/env python3
"""
Script para probar la migración completa de 6 pasos
"""

import sys
import logging
from migration_steps import MigrationSteps
from config import Config

def main():
    """Ejecuta la migración completa de 6 pasos"""
    
    # Configurar logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("🚀 MIGRACIÓN COMPLETA DE 6 PASOS")
    print("=" * 50)
    
    config = Config()
    access_file = config.ACCESS_FILE_PATH
    
    print(f"📁 Archivo Access: {access_file}")
    print(f"📅 Fecha actualización: {config.UPDATE_DATE}")
    print(f"🗄️ Base de datos: {config.MYSQL_DATABASE}")
    print("=" * 50)
    
    # Ejecutar migración completa
    steps = MigrationSteps()
    
    try:
        success, results = steps.run_full_migration(
            access_file_path=access_file,
            validation_config_path=None,
            skip_validation_errors=False
        )
        
        print("\n" + "=" * 50)
        print("📊 RESUMEN DE RESULTADOS")
        print("=" * 50)
        
        # Mostrar resultados de cada paso
        for step_name, step_result in results.get('steps', {}).items():
            status = "✅" if step_result['success'] else "❌"
            print(f"{status} {step_name}: {step_result['message']}")
        
        print(f"\n📈 Registros migrados: {results.get('records_migrated', 0)}")
        print(f"🎯 Migración exitosa: {'✅' if success else '❌'}")
        
        if success:
            print("\n🎉 ¡MIGRACIÓN COMPLETADA EXITOSAMENTE!")
            print("📋 Se ejecutaron los 6 pasos:")
            print("   1. ✅ Validación archivo Access")
            print("   2. ✅ Extracción de datos")
            print("   3. ✅ Creación tabla temporal e inserción")
            print("   4. ✅ Validaciones SQL")
            print("   5. ✅ Renombrado de tablas")
            print("   6. ✅ Actualización tabla config")
        else:
            print("\n❌ La migración falló en algún paso")
            
        return success
        
    except Exception as e:
        print(f"❌ Error durante la migración: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)