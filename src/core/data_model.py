from PyQt6.QtCore import QAbstractTableModel, Qt

class PandasModel(QAbstractTableModel):
    def __init__(self, data):
        super().__init__()
        self._data = data

    def rowCount(self, parent=None):
        return self._data.shape[0]

    def columnCount(self, parent=None):
        return self._data.shape[1]

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and role == Qt.ItemDataRole.DisplayRole:
            return str(self._data.iloc[index.row(), index.column()])
        return None

    def headerData(self, col, orientation, role):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return str(self._data.columns[col])
        return None

    def sort(self, col, order):
        """Ejecuta el ordenamiento directamente sobre el DataFrame en memoria."""
        self.layoutAboutToBeChanged.emit()
        col_name = self._data.columns[col]
        ascending = order == Qt.SortOrder.AscendingOrder
        
        # Ordenar y resetear el índice para no romper la correspondencia con la tabla
        self._data.sort_values(by=col_name, ascending=ascending, inplace=True)
        self._data.reset_index(drop=True, inplace=True)
        
        self.layoutChanged.emit()