import pandas as pd
import math
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
import matplotlib.style as mpl_style

mpl_style.use('dark_background')

from PyQt6.QtWidgets import (QMainWindow, QTableView, QVBoxLayout, QHBoxLayout,
                             QWidget, QFileDialog, QPushButton, QLabel,
                             QHeaderView, QMessageBox, QSplitter, QGroupBox, QFormLayout,
                             QScrollArea, QTabWidget, QComboBox, QFrame, QLineEdit)
from PyQt6.QtCore import Qt
from core.data_model import PandasModel
from analytics.profiler import DataProfiler
from analytics.cleaner import DataCleaner

class MplCanvas(FigureCanvasQTAgg):
    def __init__(self, parent=None, width=6, height=5, dpi=100):
        self.figure = Figure(figsize=(width, height), dpi=dpi, facecolor='none')
        super().__init__(self.figure)
        self.setStyleSheet("background-color: transparent;")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Visor CSV - DataLensEDA")
        self.resize(1300, 850)
        
        self.original_df = None 
        self.working_df = None  
        self.current_df = None  
        self.chunk_size = 10000
        self.current_page = 0
        self.total_pages = 0
        self.selected_column = None
        
        self._setup_ui()

    def _setup_ui(self):
        main_layout = QVBoxLayout()
        
        top_layout = QHBoxLayout()
        self.btn_open = QPushButton("Cargar CSV")
        self.btn_open.setMinimumHeight(35)
        self.btn_open.clicked.connect(self.handle_open_file)
        
        self.btn_export = QPushButton("Exportar Datos Actuales")
        self.btn_export.setMinimumHeight(35)
        self.btn_export.clicked.connect(self.export_current_view)
        self.btn_export.setEnabled(False)
        
        self.lbl_file_info = QLabel("Ningún archivo cargado.")
        self.lbl_file_info.setStyleSheet("font-weight: bold; color: #888888;")
        
        top_layout.addWidget(self.btn_open)
        top_layout.addWidget(self.btn_export)
        top_layout.addWidget(self.lbl_file_info)
        top_layout.addStretch()
        main_layout.addLayout(top_layout)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabWidget::pane { border: 1px solid #444; border-radius: 4px; }")
        
        self.tab_data = QWidget()
        self._setup_data_tab()
        self.tabs.addTab(self.tab_data, "Exploración y Limpieza")
        
        self.tab_dashboard = QWidget()
        self._setup_dashboard_tab()
        self.tabs.addTab(self.tab_dashboard, "Dashboard Visual")
        
        main_layout.addWidget(self.tabs)

        bottom_layout = QHBoxLayout()
        self.btn_prev = QPushButton("< Anterior")
        self.btn_prev.clicked.connect(self.prev_page)
        self.btn_prev.setEnabled(False)
        self.lbl_page = QLabel("Página: 0 / 0")
        self.btn_next = QPushButton("Siguiente >")
        self.btn_next.clicked.connect(self.next_page)
        self.btn_next.setEnabled(False)

        bottom_layout.addStretch()
        bottom_layout.addWidget(self.btn_prev)
        bottom_layout.addWidget(self.lbl_page)
        bottom_layout.addWidget(self.btn_next)
        bottom_layout.addStretch()
        
        lbl_watermark = QLabel("Leonardo Valderrama & Gemini | v1.0.0")
        lbl_watermark.setStyleSheet("color: #666666; font-size: 11px; font-weight: bold;")
        lbl_watermark.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        bottom_layout.addWidget(lbl_watermark)
        
        main_layout.addLayout(bottom_layout)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)

    def _setup_data_tab(self):
        layout = QVBoxLayout(self.tab_data)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        self.table_view = QTableView()
        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table_view.horizontalHeader().sectionClicked.connect(self.handle_column_click)
        self.table_view.setSortingEnabled(False)
        splitter.addWidget(self.table_view)

        right_panel_widget = QWidget()
        right_panel_layout = QVBoxLayout(right_panel_widget)
        right_panel_layout.setContentsMargins(0, 0, 0, 0)

        self.global_group = QGroupBox("Resumen del Dataset Global")
        self.global_layout = QFormLayout()
        self.global_group.setLayout(self.global_layout)
        right_panel_layout.addWidget(self.global_group)

        self.stats_group = QGroupBox("Análisis Estadístico de Columna")
        self.stats_layout = QFormLayout()
        self.stats_group.setLayout(self.stats_layout)
        right_panel_layout.addWidget(self.stats_group)

        self.explore_group = QGroupBox("Exploración: Selecciona una columna")
        self.explore_layout = QVBoxLayout()
        self.explore_group.setLayout(self.explore_layout)
        
        self.btn_sort_asc = QPushButton("Ordenar Ascendente (A-Z)")
        self.btn_sort_asc.clicked.connect(lambda: self.apply_sorting(ascending=True))
        self.btn_sort_asc.setEnabled(False)
        self.explore_layout.addWidget(self.btn_sort_asc)

        self.btn_sort_desc = QPushButton("Ordenar Descendente (Z-A)")
        self.btn_sort_desc.clicked.connect(lambda: self.apply_sorting(ascending=False))
        self.btn_sort_desc.setEnabled(False)
        self.explore_layout.addWidget(self.btn_sort_desc)
        
        filter_layout = QHBoxLayout()
        self.txt_filter = QLineEdit()
        self.txt_filter.setPlaceholderText("Escribe un valor...")
        self.txt_filter.setEnabled(False)
        filter_layout.addWidget(self.txt_filter)
        
        self.btn_filter = QPushButton("Filtrar")
        self.btn_filter.clicked.connect(self.apply_column_filter)
        self.btn_filter.setEnabled(False)
        filter_layout.addWidget(self.btn_filter)
        
        self.btn_clear_filter = QPushButton("Limpiar Filtro")
        self.btn_clear_filter.clicked.connect(self.clear_column_filter)
        self.btn_clear_filter.setEnabled(False)
        filter_layout.addWidget(self.btn_clear_filter)
        self.explore_layout.addLayout(filter_layout)
        
        self.btn_drop_column = QPushButton("Eliminar Columna Seleccionada")
        self.btn_drop_column.setStyleSheet("background-color: #8B0000; color: white; font-weight: bold;")
        self.btn_drop_column.clicked.connect(self.drop_selected_column)
        self.btn_drop_column.setEnabled(False)
        self.explore_layout.addWidget(self.btn_drop_column)
        
        right_panel_layout.addWidget(self.explore_group)

        self.diagnostic_group = QGroupBox("Diagnóstico, Transformación y Limpieza")
        self.diagnostic_layout = QVBoxLayout()
        self.diagnostic_group.setLayout(self.diagnostic_layout)
        right_panel_layout.addWidget(self.diagnostic_group)
        
        right_panel_layout.addStretch()
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(right_panel_widget)
        splitter.addWidget(scroll_area)
        
        splitter.setSizes([850, 450])
        layout.addWidget(splitter)

    def _setup_dashboard_tab(self):
        layout = QHBoxLayout(self.tab_dashboard)
        
        left_panel = QFrame()
        left_panel.setMaximumWidth(280)
        left_panel.setStyleSheet("QFrame { background-color: #2b2b2b; border-radius: 6px; }")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(15, 15, 15, 15)
        
        lbl_chart = QLabel("Tipo de Gráfico:")
        lbl_chart.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(lbl_chart)
        self.combo_chart_type = QComboBox()
        self.combo_chart_type.setMinimumHeight(30)
        self.combo_chart_type.addItems([
            "Vista General (Subplots)", 
            "Mapa de Calor (Correlaciones)",
            "Histograma", 
            "Gráfico de Barras", 
            "Gráfico de Torta",
            "Diagrama de Caja (Boxplot)",
            "Dispersión (Scatter)",
            "Gráfico de Línea"
        ])
        self.combo_chart_type.currentTextChanged.connect(self.on_chart_type_changed)
        left_layout.addWidget(self.combo_chart_type)
        
        left_layout.addSpacing(15)
        lbl_x = QLabel("Variable X:")
        lbl_x.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(lbl_x)
        self.combo_var_x = QComboBox()
        self.combo_var_x.setMinimumHeight(30)
        self.combo_var_x.setEnabled(False)
        left_layout.addWidget(self.combo_var_x)
        
        left_layout.addSpacing(15)
        lbl_y = QLabel("Variable Y:")
        lbl_y.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(lbl_y)
        self.combo_var_y = QComboBox()
        self.combo_var_y.setMinimumHeight(30)
        self.combo_var_y.setEnabled(False)
        left_layout.addWidget(self.combo_var_y)
        
        left_layout.addSpacing(15)
        lbl_target = QLabel("Variable Objetivo:")
        lbl_target.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(lbl_target)
        self.combo_var_target = QComboBox()
        self.combo_var_target.setMinimumHeight(30)
        self.combo_var_target.setEnabled(False)
        left_layout.addWidget(self.combo_var_target)
        
        left_layout.addSpacing(25)
        self.btn_plot = QPushButton("Renderizar Gráfico")
        self.btn_plot.setMinimumHeight(40)
        self.btn_plot.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        self.btn_plot.clicked.connect(self.generate_custom_plot)
        self.btn_plot.setEnabled(False)
        left_layout.addWidget(self.btn_plot)
        
        left_layout.addSpacing(10)
        self.btn_export_chart = QPushButton("Exportar Gráfico (.png)")
        self.btn_export_chart.setMinimumHeight(40)
        self.btn_export_chart.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
        self.btn_export_chart.clicked.connect(self.export_chart_image)
        self.btn_export_chart.setEnabled(False)
        left_layout.addWidget(self.btn_export_chart)
        
        left_layout.addStretch()
        layout.addWidget(left_panel)
        
        self.canvas = MplCanvas(self, width=8, height=6, dpi=100)
        self.canvas.mpl_connect('button_press_event', self.on_plot_click)
        layout.addWidget(self.canvas)

    def _extract_col_name(self, text):
        if not text or text == "-- Ninguna --":
            return None
        return text.split("  |  ")[0]

    def on_chart_type_changed(self, text):
        if text in ["Vista General (Subplots)", "Mapa de Calor (Correlaciones)"]:
            self.combo_var_x.setEnabled(False)
            self.combo_var_y.setEnabled(False)
            self.combo_var_target.setEnabled(False)
            self.btn_plot.setEnabled(False)
            self.generate_custom_plot()
        else:
            self.combo_var_x.setEnabled(True)
            self.combo_var_target.setEnabled(True)
            self.btn_plot.setEnabled(True)
            if text in ["Dispersión (Scatter)", "Gráfico de Línea"]:
                self.combo_var_y.setEnabled(True)
            else:
                self.combo_var_y.setEnabled(False)

    def handle_open_file(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Seleccionar CSV", "", "Archivos CSV (*.csv)")
        if file_name:
            try:
                self.working_df = pd.read_csv(file_name, low_memory=False)
                self.original_df = self.working_df.copy() 
                self.current_page = 0
                self.lbl_file_info.setText(f"Archivo: {file_name.split('/')[-1]} | Total: {len(self.working_df)} filas")
                
                self.load_current_page()
                self.update_dashboard_combos()
                
                self.combo_chart_type.setCurrentText("Vista General (Subplots)")
                self.generate_custom_plot()
                self.btn_export.setEnabled(True)
                self.clear_side_panel()
                
            except Exception as e:
                QMessageBox.critical(self, "Error al cargar", str(e))

    def update_dashboard_combos(self):
        if self.working_df is None: return
        self.combo_var_x.blockSignals(True)
        self.combo_var_y.blockSignals(True)
        self.combo_var_target.blockSignals(True)
        
        self.combo_var_x.clear()
        self.combo_var_y.clear()
        self.combo_var_target.clear()
        
        self.combo_var_target.addItem("-- Ninguna --")
        
        for col in self.working_df.columns:
            dtype_str = str(self.working_df[col].dtype)
            item_text = f"{col}  |  {dtype_str}"
            self.combo_var_x.addItem(item_text)
            self.combo_var_y.addItem(item_text)
            self.combo_var_target.addItem(item_text)
        
        self.combo_var_x.blockSignals(False)
        self.combo_var_y.blockSignals(False)
        self.combo_var_target.blockSignals(False)

    def load_current_page(self):
        if self.working_df is None: return
        try:
            total_rows = len(self.working_df)
            self.total_pages = math.ceil(total_rows / self.chunk_size) if total_rows > 0 else 1
            
            start_idx = self.current_page * self.chunk_size
            end_idx = start_idx + self.chunk_size
            self.current_df = self.working_df.iloc[start_idx:end_idx]
            
            self.refresh_table()
            self.update_global_stats()
            
            self.lbl_page.setText(f"Página: {self.current_page + 1} / {self.total_pages}")
            self.btn_prev.setEnabled(self.current_page > 0)
            self.btn_next.setEnabled(self.current_page < self.total_pages - 1)
            
        except Exception as e:
            QMessageBox.critical(self, "Error de paginación", str(e))

    def refresh_table(self):
        self.model = PandasModel(self.current_df)
        self.table_view.setModel(self.model)

    def update_global_stats(self):
        while self.global_layout.rowCount() > 0:
            self.global_layout.removeRow(0)
            
        if self.working_df.empty:
            self.global_layout.addRow(QLabel("<b>Advertencia:</b>"), QLabel("No hay datos para mostrar."))
            return
            
        stats = DataProfiler.profile_dataset(self.working_df)
        for key, value in stats.items():
            self.global_layout.addRow(QLabel(f"<b>{key}:</b>"), QLabel(str(value)))
        if stats.get("Filas Duplicadas", 0) > 0:
            btn_dup = QPushButton("Eliminar Duplicados Globales")
            btn_dup.clicked.connect(lambda: self.apply_cleaning('drop_global_duplicates'))
            self.global_layout.addRow(btn_dup)

    def clear_side_panel(self):
        self.stats_group.setTitle("Análisis Estadístico por Columna")
        while self.stats_layout.rowCount() > 0:
            self.stats_layout.removeRow(0)
            
        self.btn_sort_asc.setEnabled(False)
        self.btn_sort_desc.setEnabled(False)
        self.txt_filter.setEnabled(False)
        self.btn_filter.setEnabled(False)
        self.btn_clear_filter.setEnabled(False)
        self.btn_drop_column.setEnabled(False)
        self.txt_filter.clear()
        self.explore_group.setTitle("Exploración: Selecciona una columna")

        while self.diagnostic_layout.count():
            child = self.diagnostic_layout.takeAt(0)
            if child.widget(): child.widget().deleteLater()
        self.selected_column = None

    def handle_column_click(self, logical_index):
        if self.working_df is None or self.working_df.empty: return
        self.clear_side_panel()
        self.selected_column = self.working_df.columns[logical_index]
        
        series = self.working_df[self.selected_column]
        stats = DataProfiler.profile_column(series)
        
        self.stats_group.setTitle(f"Análisis Global: {self.selected_column}")
        for key, value in stats.items():
            self.stats_layout.addRow(QLabel(f"<b>{key}:</b>"), QLabel(str(value)))

        self.explore_group.setTitle(f"Explorar Columna: {self.selected_column}")
        self.btn_sort_asc.setEnabled(True)
        self.btn_sort_desc.setEnabled(True)
        self.txt_filter.setEnabled(True)
        self.btn_filter.setEnabled(True)
        self.btn_clear_filter.setEnabled(True)
        self.btn_drop_column.setEnabled(True)

        # Controles de Casting (Conversión de tipo)
        self.diagnostic_layout.addWidget(QLabel("<b>Transformación de Tipos (Casting):</b>"))
        cast_layout = QHBoxLayout()
        btn_cast_num = QPushButton("Convertir a Numérico")
        btn_cast_num.clicked.connect(lambda: self.apply_cleaning('force_numeric'))
        btn_cast_date = QPushButton("Convertir a Fecha")
        btn_cast_date.clicked.connect(lambda: self.apply_cleaning('force_datetime'))
        cast_layout.addWidget(btn_cast_num)
        cast_layout.addWidget(btn_cast_date)
        self.diagnostic_layout.addLayout(cast_layout)
        self.diagnostic_layout.addWidget(QLabel("<hr>"))

        issues_found = False
        null_count = stats.get("Valores nulos (NaN)", 0)
        outlier_count = stats.get("Valores atípicos (IQR)", 0)
        is_text = pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series)
        
        if null_count > 0:
            issues_found = True
            self.diagnostic_layout.addWidget(QLabel(f"⚠️ <b>Nulos:</b> {null_count} globales."))
            btn_drop = QPushButton("Eliminar filas")
            btn_drop.clicked.connect(lambda: self.apply_cleaning('drop_nulls'))
            self.diagnostic_layout.addWidget(btn_drop)
            
            if is_text:
                btn_fill_mode = QPushButton("Imputar con Moda")
                btn_fill_mode.clicked.connect(lambda: self.apply_cleaning('fill_mode'))
                self.diagnostic_layout.addWidget(btn_fill_mode)
            else:
                btn_fill_mean = QPushButton("Imputar con Media")
                btn_fill_mean.clicked.connect(lambda: self.apply_cleaning('fill_mean'))
                self.diagnostic_layout.addWidget(btn_fill_mean)
                
                btn_fill_median = QPushButton("Imputar con Mediana")
                btn_fill_median.clicked.connect(lambda: self.apply_cleaning('fill_median'))
                self.diagnostic_layout.addWidget(btn_fill_median)

                btn_fill_zero = QPushButton("Imputar con 0")
                btn_fill_zero.clicked.connect(lambda: self.apply_cleaning('fill_zero'))
                self.diagnostic_layout.addWidget(btn_fill_zero)

        if outlier_count > 0:
            issues_found = True
            self.diagnostic_layout.addWidget(QLabel(f"⚠️ <b>Atípicos:</b> {outlier_count} globales."))
            btn_drop_outliers = QPushButton("Eliminar atípicos")
            btn_drop_outliers.clicked.connect(lambda: self.apply_cleaning('drop_outliers'))
            self.diagnostic_layout.addWidget(btn_drop_outliers)
            
            btn_cap_outliers = QPushButton("Winsorizar (Limitar bordes)")
            btn_cap_outliers.clicked.connect(lambda: self.apply_cleaning('cap_outliers'))
            self.diagnostic_layout.addWidget(btn_cap_outliers)

        if is_text:
            btn_trim = QPushButton("Limpiar espacios")
            btn_trim.clicked.connect(lambda: self.apply_cleaning('trim_spaces'))
            self.diagnostic_layout.addWidget(btn_trim)

        if not issues_found and not is_text:
            self.diagnostic_layout.addWidget(QLabel("Columna globalmente íntegra."))
        self.diagnostic_layout.addStretch()

    def apply_sorting(self, ascending):
        if self.working_df is None or self.selected_column is None: return
        self.working_df.sort_values(by=self.selected_column, ascending=ascending, inplace=True, na_position='last')
        self.current_page = 0
        self.load_current_page()

    def apply_column_filter(self):
        if self.original_df is None or self.selected_column is None: return
        search_text = self.txt_filter.text()
        if not search_text: 
            self.clear_column_filter()
            return
        
        try:
            if pd.api.types.is_string_dtype(self.original_df[self.selected_column]) or pd.api.types.is_object_dtype(self.original_df[self.selected_column]):
                mask = self.original_df[self.selected_column].astype(str).str.contains(search_text, case=False, na=False)
            else:
                mask = self.original_df[self.selected_column] == float(search_text)
                
            self.working_df = self.original_df[mask].reset_index(drop=True)
            self.current_page = 0
            self.load_current_page()
            self.lbl_file_info.setText(f"Filtro activo en [{self.selected_column}] | Total: {len(self.working_df)} filas")
        except Exception as e:
            QMessageBox.critical(self, "Error de filtrado", f"Entrada inválida para el tipo de dato:\n{str(e)}")

    def clear_column_filter(self):
        if self.original_df is None: return
        self.working_df = self.original_df.copy()
        self.txt_filter.clear()
        self.current_page = 0
        self.load_current_page()
        self.lbl_file_info.setText(f"Archivo Original | Total: {len(self.working_df)} filas")
        self.clear_side_panel()

    def drop_selected_column(self):
        if self.working_df is None or self.selected_column is None: return
        
        reply = QMessageBox.question(self, 'Confirmar eliminación', 
                                     f"¿Estás seguro de que deseas eliminar permanentemente la columna '{self.selected_column}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                     QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.working_df.drop(columns=[self.selected_column], inplace=True)
                self.original_df = self.working_df.copy()
                
                self.current_page = 0
                self.load_current_page()
                self.update_dashboard_combos()
                self.clear_side_panel()
                
                self.lbl_file_info.setText(f"Columna eliminada | Total: {len(self.working_df)} filas")
            except Exception as e:
                QMessageBox.critical(self, "Error al eliminar columna", str(e))

    def apply_cleaning(self, action):
        if self.working_df is None: return
        try:
            if action == 'drop_global_duplicates':
                self.working_df = DataCleaner.drop_global_duplicates(self.working_df)
            elif self.selected_column:
                if action == 'drop_nulls':
                    self.working_df = DataCleaner.drop_nulls(self.working_df, self.selected_column)
                elif action == 'fill_zero':
                    self.working_df = DataCleaner.fill_nulls_zero(self.working_df, self.selected_column)
                elif action == 'fill_mean':
                    self.working_df = DataCleaner.fill_nulls_mean(self.working_df, self.selected_column)
                elif action == 'fill_median':
                    self.working_df = DataCleaner.fill_nulls_median(self.working_df, self.selected_column)
                elif action == 'fill_mode':
                    self.working_df = DataCleaner.fill_nulls_mode(self.working_df, self.selected_column)
                elif action == 'drop_outliers':
                    self.working_df = DataCleaner.drop_outliers_iqr(self.working_df, self.selected_column)
                elif action == 'cap_outliers':
                    self.working_df = DataCleaner.cap_outliers_iqr(self.working_df, self.selected_column)
                elif action == 'trim_spaces':
                    self.working_df = DataCleaner.trim_whitespace(self.working_df, self.selected_column)
                elif action == 'force_numeric':
                    self.working_df = DataCleaner.force_numeric(self.working_df, self.selected_column)
                elif action == 'force_datetime':
                    self.working_df = DataCleaner.force_datetime(self.working_df, self.selected_column)
            
            self.original_df = self.working_df.copy()
            
            self.current_page = 0
            self.load_current_page()
            self.update_dashboard_combos()
            
            if self.selected_column:
                col_index = self.working_df.columns.get_loc(self.selected_column)
                self.handle_column_click(col_index)
            self.generate_custom_plot()
            self.lbl_file_info.setText(f"Dataset Modificado | Total: {len(self.working_df)} filas")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def on_plot_click(self, event):
        if event.inaxes and self.combo_chart_type.currentText() == "Vista General (Subplots)":
            title = event.inaxes.get_title()
            if title in self.working_df.columns:
                series = self.working_df[title]
                if pd.api.types.is_numeric_dtype(series):
                    self.combo_chart_type.setCurrentText("Histograma")
                else:
                    self.combo_chart_type.setCurrentText("Gráfico de Barras")
                
                # Encontrar el string formateado correcto en el combo_var_x
                index = self.combo_var_x.findText(title, Qt.MatchFlag.MatchStartsWith)
                if index >= 0:
                    self.combo_var_x.setCurrentIndex(index)
                
                self.combo_var_target.setCurrentText("-- Ninguna --")
                self.generate_custom_plot()

    def generate_custom_plot(self):
        if self.working_df is None or self.working_df.empty: return
        chart_type = self.combo_chart_type.currentText()
        
        var_x = self._extract_col_name(self.combo_var_x.currentText())
        var_y = self._extract_col_name(self.combo_var_y.currentText())
        target = self._extract_col_name(self.combo_var_target.currentText())
        
        has_target = target is not None and target in self.working_df.columns

        self.canvas.figure.clear()
        colors = ['#4CAF50', '#2196F3', '#FFC107', '#E91E63', '#9C27B0', '#00BCD4']

        # Deshabilitar/Habilitar botón de exportar según el contexto
        self.btn_export_chart.setEnabled(True)

        if chart_type == "Vista General (Subplots)":
            cols_to_plot = self.working_df.columns[:6]
            n_cols = len(cols_to_plot)
            if n_cols == 0: return
            rows = math.ceil(n_cols / 3)
            cols_per_row = min(n_cols, 3)
            axs = self.canvas.figure.subplots(rows, cols_per_row)
            if n_cols == 1: axs = [axs]
            else: axs = axs.flatten()
            
            for i, ax in enumerate(axs):
                if i < n_cols:
                    col_name = cols_to_plot[i]
                    series = self.working_df[col_name].dropna()
                    if series.empty:
                        ax.text(0.5, 0.5, 'Vacío', ha='center', va='center', color='white')
                    elif pd.api.types.is_numeric_dtype(series):
                        ax.hist(series, bins=20, color='#2196F3', edgecolor='#121212', alpha=0.8)
                    else:
                        series.value_counts().head(5).plot(kind='bar', ax=ax, color='#4CAF50', edgecolor='#121212')
                        ax.tick_params(axis='x', rotation=30, labelsize=8)
                    ax.set_title(col_name, fontsize=10, fontweight='bold', color='#E0E0E0')
                else:
                    ax.axis('off')
            self.canvas.figure.tight_layout()

        elif chart_type == "Mapa de Calor (Correlaciones)":
            ax = self.canvas.figure.add_subplot(111)
            numeric_df = self.working_df.select_dtypes(include=['number'])
            
            try:
                if numeric_df.empty or len(numeric_df.columns) < 2:
                    raise ValueError("Se requieren al menos dos variables numéricas.")
                
                corr = numeric_df.corr()
                cax = ax.matshow(corr, cmap='coolwarm', vmin=-1, vmax=1)
                self.canvas.figure.colorbar(cax, ax=ax)
                
                ax.set_xticks(range(len(corr.columns)))
                ax.set_yticks(range(len(corr.columns)))
                ax.set_xticklabels(corr.columns, rotation=45, ha='left', fontsize=10)
                ax.set_yticklabels(corr.columns, fontsize=10)
                
                for i in range(len(corr.columns)):
                    for j in range(len(corr.columns)):
                        text_color = 'white' if abs(corr.iloc[i, j]) > 0.5 else 'black'
                        ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha='center', va='center', color=text_color, fontweight='bold', fontsize=9)
                
                ax.set_title("Matriz de Correlación de Pearson", fontsize=14, fontweight='bold', pad=20)
            except Exception as e:
                ax.clear()
                ax.text(0.5, 0.5, str(e), ha='center', va='center', color='#E91E63', fontsize=12)
                ax.axis('off')

        else:
            ax = self.canvas.figure.add_subplot(111)
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            
            try:
                if chart_type == "Histograma":
                    if has_target:
                        unique_targets = self.working_df[target].dropna().unique()
                        data_to_plot = [self.working_df[self.working_df[target] == val][var_x].dropna() for val in unique_targets]
                        ax.hist(data_to_plot, bins=20, stacked=False, label=[str(v) for v in unique_targets], color=colors[:len(unique_targets)], edgecolor='#121212')
                        ax.legend(title=target, frameon=False)
                    else:
                        series = self.working_df[var_x].dropna()
                        ax.hist(series, bins=30, color='#2196F3', edgecolor='#121212', alpha=0.85)
                    ax.set_xlabel(var_x, fontsize=11, fontweight='bold', labelpad=10)
                    ax.set_ylabel('Frecuencia', fontsize=11, fontweight='bold', labelpad=10)

                elif chart_type == "Gráfico de Barras":
                    if has_target:
                        groupby_data = self.working_df.groupby([var_x, target]).size().unstack().fillna(0)
                        groupby_data.head(10).plot(kind='bar', ax=ax, color=colors)
                        ax.legend(title=target, frameon=False)
                    else:
                        series = self.working_df[var_x].dropna()
                        series.value_counts().head(10).plot(kind='bar', ax=ax, color='#4CAF50', edgecolor='#121212')
                    ax.tick_params(axis='x', rotation=45)
                    ax.set_xlabel(f'Categorías de {var_x}', fontsize=11, fontweight='bold', labelpad=10)
                    ax.set_ylabel('Recuento', fontsize=11, fontweight='bold', labelpad=10)

                elif chart_type == "Gráfico de Torta":
                    series = self.working_df[var_x].dropna()
                    counts = series.value_counts().head(10)
                    ax.pie(counts, labels=counts.index, autopct='%1.1f%%', startangle=90, colors=colors, textprops={'color':"w"})
                    ax.axis('equal')

                elif chart_type == "Diagrama de Caja (Boxplot)":
                    series = self.working_df[var_x].dropna()
                    boxprops = dict(linestyle='-', linewidth=2, color='#2196F3')
                    medianprops = dict(linestyle='-', linewidth=2, color='#E91E63')
                    ax.boxplot(series, vert=False, patch_artist=True, boxprops=boxprops, medianprops=medianprops)
                    ax.set_yticklabels([var_x], fontweight='bold')
                    ax.set_xlabel('Distribución', fontsize=11, fontweight='bold', labelpad=10)

                elif chart_type == "Dispersión (Scatter)":
                    if has_target:
                        unique_targets = self.working_df[target].dropna().unique()
                        for idx, val in enumerate(unique_targets):
                            subset = self.working_df[self.working_df[target] == val]
                            ax.scatter(subset[var_x], subset[var_y], label=str(val), alpha=0.7, color=colors[idx % len(colors)], s=60, edgecolors='none')
                        ax.legend(title=target, frameon=False)
                    else:
                        ax.scatter(self.working_df[var_x], self.working_df[var_y], alpha=0.6, color='#9C27B0', s=60, edgecolors='none')
                    ax.set_xlabel(var_x, fontsize=11, fontweight='bold', labelpad=10)
                    ax.set_ylabel(var_y, fontsize=11, fontweight='bold', labelpad=10)

                elif chart_type == "Gráfico de Línea":
                    if has_target:
                        unique_targets = self.working_df[target].dropna().unique()
                        for idx, val in enumerate(unique_targets):
                            subset = self.working_df[self.working_df[target] == val].dropna(subset=[var_x, var_y])
                            if pd.api.types.is_numeric_dtype(subset[var_x]):
                                subset = subset.sort_values(by=var_x)
                            ax.plot(subset[var_x], subset[var_y], marker='o', linestyle='-', label=str(val), color=colors[idx % len(colors)], linewidth=2)
                        ax.legend(title=target, frameon=False)
                    else:
                        temp_df = self.working_df[[var_x, var_y]].dropna()
                        if pd.api.types.is_numeric_dtype(temp_df[var_x]):
                            temp_df = temp_df.sort_values(by=var_x)
                        ax.plot(temp_df[var_x], temp_df[var_y], marker='o', linestyle='-', color='#00BCD4', linewidth=2)
                    ax.set_xlabel(var_x, fontsize=11, fontweight='bold', labelpad=10)
                    ax.set_ylabel(var_y, fontsize=11, fontweight='bold', labelpad=10)

                # Aplicar cuadrícula condicional (omitida en Torta y Heatmap)
                if chart_type in ["Histograma", "Gráfico de Barras", "Dispersión (Scatter)", "Gráfico de Línea", "Diagrama de Caja (Boxplot)"]:
                    ax.grid(True, linestyle='--', alpha=0.3, color='#888888')
                    ax.set_axisbelow(True)

                title_str = f'{chart_type}: {var_x}'
                if chart_type in ["Dispersión (Scatter)", "Gráfico de Línea"]:
                    title_str += f' vs {var_y}'
                ax.set_title(title_str, fontsize=14, fontweight='bold', pad=15)
                self.canvas.figure.tight_layout()

            except Exception as e:
                self.canvas.figure.clear()
                ax = self.canvas.figure.add_subplot(111)
                ax.text(0.5, 0.5, f"Incompatibilidad de datos:\n{str(e)}", ha='center', va='center', color='#E91E63', fontsize=12)
                ax.axis('off')

        self.canvas.draw()

    def export_chart_image(self):
        save_path, _ = QFileDialog.getSaveFileName(self, "Guardar Gráfico", "", "Imagen PNG (*.png);;Imagen JPEG (*.jpg)")
        if save_path:
            try:
                self.canvas.figure.savefig(save_path, dpi=300, bbox_inches='tight', facecolor=self.canvas.figure.get_facecolor())
                QMessageBox.information(self, "Éxito", "Gráfico exportado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error al exportar", str(e))

    def export_current_view(self):
        if self.working_df is None: return
        save_path, _ = QFileDialog.getSaveFileName(self, "Guardar CSV Global", "", "Archivos CSV (*.csv)")
        if save_path:
            self.working_df.to_csv(save_path, index=False)

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.load_current_page()

    def next_page(self):
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            self.load_current_page()