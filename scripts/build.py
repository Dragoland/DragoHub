#!/usr/bin/env python3
"""
Script de construcción para Drago-Hub
Genera ejecutables para Windows, macOS y Linux
"""

import subprocess
import sys
import os
import shutil
from pathlib import Path
import platform
import argparse

class Builder:
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.build_dir = self.project_root / "build"
        self.dist_dir = self.project_root / "dist"
        
        # Configuración por plataforma
        self.platform = platform.system().lower()
        
        # Iconos (debes crear estos archivos)
        self.icons = {
            "windows": self.project_root / "assets" / "icon.ico",
            "mac": self.project_root / "assets" / "icon.icns",
            "linux": self.project_root / "assets" / "icon.png"
        }
    
    def clean(self):
        """Limpia directorios de build anteriores"""
        print("Limpiando directorios anteriores...")
        
        for dir_path in [self.build_dir, self.dist_dir]:
            if dir_path.exists():
                shutil.rmtree(dir_path)
                print(f"  Eliminado: {dir_path}")
        
        # También eliminar archivos .spec
        for spec_file in self.project_root.glob("*.spec"):
            spec_file.unlink()
            print(f"  Eliminado: {spec_file}")
    
    def install_dependencies(self):
        """Instala dependencias necesarias"""
        print("Instalando dependencias...")
        
        requirements_file = self.project_root / "requirements.txt"
        
        subprocess.run([
            sys.executable, "-m", "pip", "install",
            "-r", str(requirements_file),
            "--upgrade"
        ], check=True)
        
        # Instalar PyInstaller si no está
        subprocess.run([
            sys.executable, "-m", "pip", "install",
            "pyinstaller", "pyinstaller-hooks-contrib",
            "--upgrade"
        ], check=True)
    
    def build_windows(self):
        """Construye para Windows"""
        print("Construyendo para Windows...")
        
        icon_path = self.icons["windows"]
        if not icon_path.exists():
            print(f"  Advertencia: Icono no encontrado: {icon_path}")
            icon_option = []
        else:
            icon_option = ["--icon", str(icon_path)]
        
        pyinstaller_cmd = [
            "pyinstaller",
            "--name=Drago-Hub",
            "--windowed",  # Sin consola
            "--onefile",
            "--clean",
            "--noconfirm",
            "--add-data", "ui/styles;ui/styles",
            "--add-data", "config.yaml;.",
            "--hidden-import=PySide6.QtWebEngineWidgets",
            "--hidden-import=PySide6.QtWebEngineCore",
            "--hidden-import=ollama",
            "--hidden-import=qasync",
            "--hidden-import=markdown",
            "--hidden-import=pygments",
            "--collect-all", "transformers",
            "--collect-all", "torch",
            *icon_option,
            str(self.project_root / "main.py")
        ]
        
        subprocess.run(pyinstaller_cmd, check=True)
        
        # Crear instalador (opcional, requiere Inno Setup)
        self._create_windows_installer()
    
    def build_mac(self):
        """Construye para macOS"""
        print("Construyendo para macOS...")
        
        icon_path = self.icons["mac"]
        if not icon_path.exists():
            print(f"  Advertencia: Icono no encontrado: {icon_path}")
            icon_option = []
        else:
            icon_option = ["--icon", str(icon_path)]
        
        pyinstaller_cmd = [
            "pyinstaller",
            "--name=Drago-Hub",
            "--windowed",
            "--onefile",
            "--clean",
            "--noconfirm",
            "--add-data", "ui/styles:ui/styles",
            "--add-data", "config.yaml:.",
            *icon_option,
            str(self.project_root / "main.py")
        ]
        
        subprocess.run(pyinstaller_cmd, check=True)
        
        # Crear .app bundle
        self._create_mac_app()
    
    def build_linux(self):
        """Construye para Linux"""
        print("Construyendo para Linux...")
        
        pyinstaller_cmd = [
            "pyinstaller",
            "--name=Drago-Hub",
            "--onefile",
            "--clean",
            "--noconfirm",
            "--add-data", "ui/styles:ui/styles",
            "--add-data", "config.yaml:.",
            str(self.project_root / "main.py")
        ]
        
        subprocess.run(pyinstaller_cmd, check=True)
        
        # Crear AppImage (requiere appimagetool)
        self._create_appimage()
    
    def _create_windows_installer(self):
        """Crea instalador de Windows usando Inno Setup"""
        iss_template = """
#define MyAppName "Drago-Hub"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Dragoland"
#define MyAppURL "https://github.com/Dragoland/drago-hub"
#define MyAppExeName "Drago-Hub.exe"

[Setup]
AppId={{{{{MyAppName}-{MyAppVersion}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=LICENSE
OutputDir=installer
OutputBaseFilename=Drago-Hub-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\Drago-Hub.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
"""
        
        installer_dir = self.project_root / "installer"
        installer_dir.mkdir(exist_ok=True)
        
        iss_file = installer_dir / "setup.iss"
        with open(iss_file, "w", encoding="utf-8") as f:
            f.write(iss_template)
        
        print("  Creado script de Inno Setup: setup.iss")
        print("  Para compilar el instalador, ejecuta Inno Setup y abre este archivo")
    
    def _create_mac_app(self):
        """Mejora el bundle .app de macOS"""
        app_path = self.dist_dir / "Drago-Hub.app"
        
        if app_path.exists():
            # Añadir icono al .app
            icon_src = self.icons["mac"]
            if icon_src.exists():
                resources_dir = app_path / "Contents" / "Resources"
                shutil.copy(icon_src, resources_dir / "icon.icns")
            
            print(f"  App bundle creado: {app_path}")
    
    def _create_appimage(self):
        """Crea AppImage para Linux"""
        print("  Para crear AppImage, instala appimagetool:")
        print("    wget https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage")
        print("    chmod +x appimagetool-x86_64.AppImage")
        print("    ./appimagetool-x86_64.AppImage dist/Drago-Hub.AppDir")
    
    def run(self, target_platform=None):
        """Ejecuta el proceso de construcción completo"""
        target = target_platform or self.platform
        
        print(f"Plataforma objetivo: {target}")
        print(f"Directorio del proyecto: {self.project_root}")
        
        # Paso 1: Limpiar
        self.clean()
        
        # Paso 2: Instalar dependencias
        self.install_dependencies()
        
        # Paso 3: Construir para la plataforma objetivo
        if target == "windows":
            self.build_windows()
        elif target == "darwin":  # macOS
            self.build_mac()
        elif target == "linux":
            self.build_linux()
        else:
            print(f"Plataforma no soportada: {target}")
            return
        
        # Paso 4: Copiar archivos adicionales
        self._copy_additional_files()
        
        print("\n" + "="*50)
        print("CONSTRUCCIÓN COMPLETADA")
        print("="*50)
        
        if self.dist_dir.exists():
            print(f"Archivos generados en: {self.dist_dir}")
            for item in self.dist_dir.iterdir():
                print(f"  - {item.name}")
        
        print("\nSiguientes pasos:")
        print("1. Prueba el ejecutable generado")
        print("2. Asegúrate de que Ollama esté instalado y ejecutándose")
        print("3. Distribuye el archivo a los usuarios")
    
    def _copy_additional_files(self):
        """Copia archivos adicionales al directorio de distribución"""
        print("Copiando archivos adicionales...")
        
        # Archivos para incluir con la aplicación
        additional_files = [
            "README.md",
            "LICENSE",
            "config.yaml",
            "requirements.txt"
        ]
        
        for file_name in additional_files:
            src = self.project_root / file_name
            if src.exists():
                dst = self.dist_dir / file_name
                shutil.copy(src, dst)
                print(f"  Copiado: {file_name}")

def main():
    parser = argparse.ArgumentParser(description="Constructor de Drago-Hub")
    parser.add_argument(
        "--platform", "-p",
        choices=["windows", "linux", "mac", "auto"],
        default="auto",
        help="Plataforma objetivo (auto=detectar automáticamente)"
    )
    parser.add_argument(
        "--clean", "-c",
        action="store_true",
        help="Solo limpiar, no construir"
    )
    
    args = parser.parse_args()
    
    builder = Builder()
    
    if args.clean:
        builder.clean()
        return
    
    # Determinar plataforma
    if args.platform == "auto":
        target = None  # Usará la plataforma actual
    elif args.platform == "mac":
        target = "darwin"
    else:
        target = args.platform
    
    try:
        builder.run(target)
    except subprocess.CalledProcessError as e:
        print(f"Error durante la construcción: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error inesperado: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()