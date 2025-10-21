# Access to MySQL Migrator

🚀 **Robust tool for migrating data from Microsoft Access (.accdb) to MySQL with comprehensive data validation and integrity checks.**

## ✨ Features

- ✅ **6-step migration process** with rollback capability
- ✅ **Data validation and cleaning** (phone numbers, addresses, geographic data)
- ✅ **Automatic backup creation** before production deployment
- ✅ **Comprehensive logging** with detailed error reporting
- ✅ **Large dataset support** with progress tracking
- ✅ **Configuration-based setup** using .env files
- ✅ **Individual step testing** for debugging and development

## 🏗️ Architecture

The migration follows a **robust 6-step sequential process**:

1. **📋 File Validation** - Verifies Access file exists and is accessible
2. **📥 Data Extraction** - Reads complete source table from Access
3. **🏗️ Temporary Table Creation** - Creates MySQL table with specific structure and inserts data
4. **🧹 SQL Validations** - Executes data cleaning and validation rules
5. **🔄 Table Renaming** - Atomic table swap for production deployment
6. **📅 Configuration Update** - Updates config table with migration date
- **Sistema de respaldo automático** para datos existentes
- **Registro detallado** de todas las operaciones
- **Configuración basada en entorno** para fácil implementación

## 🔄 Proceso de Migración (6 Pasos)

### 1. 📋 Validación de Archivo Access
- Verifica existencia y accesibilidad del archivo
- Valida extensión y permisos de lectura

### 2. 📥 Extracción de Datos
- Se conecta al archivo Access usando pyodbc
- Extrae la tabla fuente completa
- Convierte a DataFrame para procesamiento

### 3. 🏗️ Creación de Tabla Temporal
- Crea tabla temporal MySQL con estructura específica
- Mapea campos Access → campos MySQL
- Inserta todos los registros con manejo de errores

### 4. 🧹 Validaciones SQL Críticas (Configurables)
- **Campos de texto**: Limpieza y normalización
- **Formatos de datos**: Estandarización de formatos de campos
- **Integridad de datos**: Validación de consistencia de datos
- **Reglas personalizadas**: Reglas de validación definidas por el usuario

### 5. 🔄 Renombrado de Tablas
⚠️ **IMPORTANTE**: Solo se ejecuta si el Paso 4 fue completamente exitoso

Secuencia específica para implementación en producción:
```sql
DROP TABLE datos_produccion_old;
ALTER TABLE datos_produccion RENAME TO datos_produccion_old;
ALTER TABLE datos_temp RENAME TO datos_produccion;
```

### 6. 📅 Actualización de Configuración
⚠️ **IMPORTANTE**: Solo se ejecuta si el Paso 4 fue completamente exitoso

- Actualiza tabla config con fecha de migración
- Usa fecha del archivo .env (UPDATE_DATE)
- ✅ Respaldo automático de datos existentes
- ✅ Promoción segura a producción
- ✅ Registro detallado de todo el proceso

## 🔴 Lógica de Cascada Crítica

**El PASO 4 (validaciones SQL) es el punto de control crítico del sistema:**

### ✅ **PASO 4 EXITOSO (sin errores):**
- ✅ Continúa automáticamente con **Pasos 5 y 6**
- ✅ Migración completa exitosa
- ✅ Datos validados pasan a producción

### ❌ **PASO 4 CON ERRORES:**
- 🚨 **Informa detalladamente** todos los errores encontrados
- 🛑 **ABORTA inmediatamente** sin ejecutar Pasos 5 y 6
- 🔧 **Requiere corrección manual** antes de reintentar
- 🛡️ **Previene** que datos mal validados pasen a producción

### 📋 **Ejemplo de flujo:**
```
Paso 1: ✅ Validación archivo     → Continúa
Paso 2: ✅ Extracción datos      → Continúa  
Paso 3: ✅ Tabla temporal        → Continúa
Paso 4: ❌ Validaciones SQL      → ABORTA (NO ejecuta pasos 5-6)
```

**💡 Esta lógica garantiza la integridad de los datos en producción.**

## Requisitos del Sistema

### Software Necesario
- Python 3.8 o superior
- MySQL 5.7 o superior
- **Microsoft Access Database Engine** (para leer archivos .accdb)
  - **⚠️ OBLIGATORIO:** Descargar e instalar desde: https://www.microsoft.com/es-es/download/details.aspx?id=54920
  - Seleccionar `AccessDatabaseEngine_X64.exe` para sistemas de 64 bits
  - Ejecutar como administrador durante la instalación

### Dependencias de Python
Todas las dependencias están listadas en `requirements.txt`:
- pyodbc (conexión a Access)
- mysql-connector-python (conexión a MySQL)
- pandas (manipulación de datos)
- python-dotenv (variables de entorno)

## Instalación

### 1. Clonar o descargar el proyecto
```bash
git clone https://github.com/tuusuario/access-to-mysql-migrator.git
cd access-to-mysql-migrator
```

### 2. Crear entorno virtual (recomendado)
```bash
python -m venv .venv
.venv\\Scripts\\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar archivo de entorno
Copiar `.env.example` a `.env` y editar las credenciales MySQL según tus necesidades:

```bash
cp .env.example .env
```

Editar `.env`:
```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=tu_usuario_mysql
MYSQL_PASSWORD=tu_contraseña_mysql
MYSQL_DATABASE=nombre_de_tu_bd
ACCESS_FILE_PATH=ruta/a/tu/base_datos.accdb
UPDATE_DATE=21/10/2025
```

### 5. Instalar Microsoft Access Database Engine (OBLIGATORIO)

**⚠️ IMPORTANTE:** Este driver es necesario para que Python pueda leer archivos .accdb

#### Pasos de instalación:
1. **Descargar el driver:**
   - Ir a: https://www.microsoft.com/es-es/download/details.aspx?id=54920
   - Seleccionar `AccessDatabaseEngine_X64.exe` (para sistemas de 64 bits)
   - O `AccessDatabaseEngine.exe` (para sistemas de 32 bits)

2. **Instalar:**
   - Ejecutar el archivo descargado **como administrador**
   - Seguir el asistente de instalación
   - Aceptar términos y condiciones

3. **Verificar instalación:**
   ```bash
   python test_steps.py --step 1
   ```

**💡 Nota:** Sin este driver, verás errores como "No se encuentra el nombre del origen de datos"

## Configuración de Validaciones

El archivo `validations.json` contiene las reglas de validación para los datos:

```json
{
    "required_columns": ["id", "category", "status", "first_name", "last_name", "email", "address", "phone"],
    "data_types": {
        "id": "integer",
        "category": "string",
        "status": "boolean",
        "first_name": "string",
        "last_name": "string",
        "email": "string",
        "address": "string",
        "phone": "string"
    },
    "null_restrictions": {
        "id": false,
        "category": false,
        "first_name": false,
        "last_name": false
    },
    "unique_columns": ["id"]
}
```

### Tipos de Validación Disponibles

1. **required_columns**: Columnas que deben estar presentes
2. **data_types**: Tipos de datos esperados para cada columna
3. **null_restrictions**: Columnas que no pueden tener valores nulos
4. **value_ranges**: Rangos numéricos permitidos
5. **unique_columns**: Columnas que deben tener valores únicos

## Uso

### Modo Interactivo (Recomendado)
```bash
python main.py
```
La aplicación pedirá:
1. Ruta al archivo .accdb
2. Ruta al archivo de validaciones (opcional)

### Modo Línea de Comandos
```bash
python main.py "ruta\\al\\archivo.accdb"
python main.py "ruta\\al\\archivo.accdb" --validations "validaciones_personalizadas.json"
```

### Opciones Disponibles
- `--validations, -v`: Especificar archivo de validaciones personalizado
- `--interactive, -i`: Forzar modo interactivo
- `--help, -h`: Mostrar ayuda

## Proceso de Migración

La aplicación ejecuta los siguientes pasos:

1. **Validación del archivo Access**
   - Verifica que el archivo existe y es válido
   - Confirma extensión .accdb
   - Verifica conectividad con el archivo

2. **Extracción de datos**
   - Se conecta a la base de datos Access
   - Extrae la tabla fuente configurada
   - Estructura los datos según el esquema definido

3. **Crear tabla temporal e insertar datos**
   - Establece conexión con MySQL
   - Crea tabla temporal con estructura correcta
   - Inserta todos los datos extraídos

4. **Validaciones SQL críticas**
   - Ejecuta validaciones SQL configurables sobre los datos
   - Verifica duplicados, integridad y calidad de datos
   - **Nota:** Las validaciones específicas son configurables por el usuario

5. **Renombrar tablas para producción**
   - Respalda tabla actual si existe
   - Renombra tabla temporal a producción
   - Confirma migración exitosa con conteo final

## Estructura de Archivos

```
access-to-mysql-migrator/
├── main.py                 # Aplicación principal
├── config.py              # Configuración
├── access_reader.py       # Lector de archivos Access
├── mysql_handler.py       # Manejador de MySQL
├── migration_steps.py     # Definiciones de pasos de migración
├── requirements.txt       # Dependencias
├── validations.json       # Configuración de validaciones
├── .env.example          # Ejemplo de variables de entorno
├── .env                  # Variables de entorno (crear manualmente)
├── test_steps.py         # Pruebas de pasos individuales
├── test_full_migration.py # Pruebas de migración completa
└── README.md             # Este archivo
```

## Registro de Eventos

La aplicación genera logs detallados en:
- Archivo: `access_migration.log`
- Consola: Salida estándar

Niveles de log configurables:
- DEBUG: Información muy detallada
- INFO: Información general del proceso
- WARNING: Advertencias y problemas menores
- ERROR: Errores que impiden continuar

## Solución de Problemas

### Error: "No se encuentra el nombre del origen de datos" (COMÚN)
**Problema:** Microsoft Access Database Engine no está instalado
**Solución:**
1. Descargar desde: https://www.microsoft.com/es-es/download/details.aspx?id=54920
2. Instalar `AccessDatabaseEngine_X64.exe` como administrador
3. Reiniciar la aplicación

### Error: "Import pyodbc could not be resolved"
- Instalar Microsoft Access Database Engine (ver arriba)
- Verificar que pyodbc esté instalado: `pip install pyodbc`

### Error: "Access denied for user"
- Verificar credenciales en archivo `.env`
- Confirmar que el usuario tiene permisos en MySQL

### Error: "Table 'tabla_fuente' not found"
- Verificar que la tabla existe en el archivo Access
- Confirmar el nombre exacto de la tabla
- Usar: `python test_steps.py --step 2` para verificar

### Error: "Could not connect to MySQL"
- Verificar que MySQL esté ejecutándose
- Confirmar host y puerto en configuración
- Revisar firewall y conectividad de red
- Usar: `python test_steps.py --step 4` para probar conexión

## Consideraciones de Seguridad

1. **Credenciales**: Nunca hacer commit del archivo `.env` al control de versiones
2. **Respaldos**: La aplicación crea respaldos automáticos antes de reemplazar datos
3. **Validaciones**: Siempre revisar los resultados de validación antes de continuar
4. **Permisos**: Usar un usuario MySQL con permisos mínimos necesarios

## Desarrollo y Contribuciones

### Estructura del Código
- `Config`: Manejo centralizado de configuración
- `AccessReader`: Lectura y extracción de datos Access
- `MySQLHandler`: Operaciones de base de datos MySQL
- `MigrationSteps`: Lógica de migración paso a paso

### Añadir Nuevas Validaciones
1. Editar `migration_steps.py`
2. Añadir método en step4_execute_sql_validations()
3. Actualizar `validations.json` si es necesario

## 🧪 Archivos de Prueba

El proyecto incluye utilidades de prueba:

### test_steps.py
Permite probar **pasos individuales** de migración:

```bash
# Probar paso específico
python test_steps.py --step 1  # Validación archivo Access
python test_steps.py --step 2  # Extracción de datos
python test_steps.py --step 3  # Procesamiento de datos
python test_steps.py --step 4  # Conexión MySQL
python test_steps.py --step 5  # Validaciones SQL
python test_steps.py --step 6  # Actualización config

# Probar todos los pasos
python test_steps.py --all
```

### test_full_migration.py
Ejecuta el **flujo completo de migración** de 6 pasos:

```bash
python test_full_migration.py
```

**⚠️ Nota:** Este script ejecuta migración real, incluyendo actualización de tabla config. Usar con precaución en entornos de producción.

## Contribuciones

1. Hacer fork del repositorio
2. Crear una rama de característica
3. Realizar los cambios
4. Añadir pruebas si es aplicable
5. Enviar un pull request

## Licencia

Este proyecto es para uso educativo e interno. Siéntete libre de modificar según tus necesidades.

## Soporte

Para problemas o solicitudes de características:
1. Revisar logs de error
2. Verificar configuración
3. Consultar esta documentación
4. Usar herramientas de prueba para diagnóstico
5. Crear un issue en el repositorio