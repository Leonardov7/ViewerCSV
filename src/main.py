import sys
import os
import qdarktheme
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from ui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    
    # Asignar el ícono global de la aplicación
    icon_path = os.path.join("assets", "icons", "app_icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    qdarktheme.setup_theme(
        theme="dark", 
        custom_colors={"primary": "#4CAF50"}
    )
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()