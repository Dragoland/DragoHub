@echo off
echo ========================================
echo    INSTALACION DE DRAGOHUB - WINDOWS
echo ========================================
echo.

REM Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado.
    echo.
    echo Por favor, instala Python 3.9 o superior:
    echo 1. Ve a https://python.org
    echo 2. Descarga el instalador
    echo 3. MARCA la opcion "Add Python to PATH"
    echo 4. Reinstala este script
    pause
    exit /b 1
)

echo [OK] Python detectado

REM Crear entorno virtual
echo.
echo Creando entorno virtual...
python -m venv venv
if errorlevel 1 (
    echo [ERROR] No se pudo crear entorno virtual
    pause
    exit /b 1
)

REM Activar entorno virtual
echo Activando entorno virtual...
call venv\Scripts\activate.bat

REM Actualizar pip
echo.
echo Actualizando pip...
python -m pip install --upgrade pip

REM Instalar dependencias
echo.
echo Instalando dependencias de Drago-Hub...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ADVERTENCIA] Algunas dependencias pueden fallar
    echo Intentando continuar...
)

REM Verificar Ollama
echo.
echo Verificando Ollama...
ollama --version >nul 2>&1
if errorlevel 1 (
    echo [INFO] Ollama no encontrado
    echo.
    echo Recomendacion: Instala Ollama desde https://ollama.ai
    echo.
    echo Quieres que lo instale automaticamente? (S/N)
    set /p install_ollama=
    
    if /I "%install_ollama%"=="S" (
        echo Descargando Ollama...
        curl -L https://ollama.ai/download/OllamaSetup.exe -o OllamaSetup.exe
        
        echo.
        echo Por favor, ejecuta OllamaSetup.exe manualmente
        echo Despues de instalar, ejecuta: ollama pull llama3.2:3b
    ) else (
        echo Puedes instalar Ollama manualmente luego
    )
) else (
    echo [OK] Ollama detectado
)

REM Crear estructura de directorios
echo.
echo Creando estructura de directorios...
mkdir models 2>nul
mkdir models\custom 2>nul
mkdir data 2>nul
mkdir logs 2>nul

REM Crear archivo de configuracion por defecto
echo.
echo Creando configuracion inicial...
if not exist config.yaml (
    echo # Configuracion de Drago-Hub
    echo app:
    echo   name: "Drago-Hub"
    echo   version: "0.1.0"
    echo   theme: "dark"
    echo.
    echo ollama:
    echo   base_url: "http://localhost:11434"
    echo   default_model: "llama3.2:3b"
    echo ) > config.yaml
)

echo.
echo ========================================
echo    INSTALACION COMPLETADA!
echo ========================================
echo.
echo Para iniciar Drago-Hub:
echo 1. Asegurate de que Ollama este ejecutandose
echo 2. Ejecuta: python main.py
echo.
echo Para actualizar: pip install -r requirements.txt --upgrade
echo.
pause