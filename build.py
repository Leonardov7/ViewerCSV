import PyInstaller.__main__
import os

def build_executable():
    src_main = os.path.join("src", "main.py")
    icon_path = os.path.join("assets", "icons", "app_icon.ico")
    
    build_args = [
        src_main,
        '--name=VisorCSV',
        '--windowed',
        '--onefile',
        '--noconfirm',
        '--clean',
        '--paths=src'
    ]
    
    # Solo agrega el ícono si el archivo existe
    if os.path.exists(icon_path):
        build_args.append(f'--icon={icon_path}')
        
    PyInstaller.__main__.run(build_args)

if __name__ == "__main__":
    build_executable()