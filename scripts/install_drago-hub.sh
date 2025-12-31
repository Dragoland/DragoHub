#!/bin/bash
# install_drago.sh - Instalador completo de Drago-Hub

echo "🐉 Instalando Drago-Hub..."
echo "=========================="

# 1. Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 no encontrado"
    exit 1
fi

# 2. Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# 3. Instalar dependencias
pip install --upgrade pip
pip install -r requirements.txt

# 4. Crear estructura de directorios
mkdir -p assets/icons config/profiles database plugins themes

# 5. Inicializar base de datos
python -c "
from database.db_manager import DatabaseManager
db = DatabaseManager()
db.init_db()
print('✅ Base de datos inicializada')
"

# 6. Crear archivo de configuración
cat > config/settings.json << EOF
{
  "theme": "dark",
  "language": "es",
  "font_size": 13,
  "ollama_url": "http://localhost:11434",
  "default_model": "llama3.2:3b",
  "enable_web_search": false,
  "auto_save": true,
  "voice_enabled": false,
  "vision_enabled": false
}
EOF

echo "✅ Configuración creada"

# 7. Crear acceso directo
cat > dragohub.desktop << EOF
[Desktop Entry]
Type=Application
Name=Drago-Hub
Comment=Asistente de IA Local
Exec=$(pwd)/run.py
Icon=$(pwd)/assets/icons/logo.png
Terminal=false
Categories=Utility;AI;
Keywords=AI;Assistant;Local;
EOF

echo "✅ Instalación completada!"
echo ""
echo "Para iniciar Drago-Hub:"
echo "  source venv/bin/activate"
echo "  python run.py"
echo ""
echo "Asegúrate de tener Ollama corriendo:"
echo "  ollama serve"