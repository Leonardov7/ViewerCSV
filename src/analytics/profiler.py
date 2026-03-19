import pandas as pd

class DataProfiler:
    @staticmethod
    def profile_dataset(df: pd.DataFrame) -> dict:
        """Calcula estadísticas a nivel de todo el conjunto de datos."""
        return {
            "Total Filas": len(df),
            "Total Columnas": len(df.columns),
            "Filas Duplicadas": int(df.duplicated().sum()),
            "Celdas Nulas Totales": int(df.isna().sum().sum())
        }

    @staticmethod
    def profile_column(series: pd.Series) -> dict:
        """Calcula estadísticas descriptivas para una columna específica."""
        stats = {
            "Tipo de dato": str(series.dtype),
            "Valores nulos (NaN)": int(series.isna().sum()),
            "Valores únicos": int(series.nunique())
        }
        
        valid_data = series.dropna()
        if not valid_data.empty and not valid_data.mode().empty:
            moda_val = str(valid_data.mode().iloc[0])
            stats["Moda"] = moda_val[:37] + "..." if len(moda_val) > 40 else moda_val
            
            # Se agrega la frecuencia como una fila independiente
            stats["Frecuencia de la Moda"] = int(valid_data.value_counts().iloc[0])
        else:
            stats["Moda"] = "N/A"
            # No se agrega la clave de frecuencia si no hay moda
        
        if pd.api.types.is_numeric_dtype(series):
            stats["Mínimo"] = float(series.min()) if not pd.isna(series.min()) else "N/A"
            stats["Máximo"] = float(series.max()) if not pd.isna(series.max()) else "N/A"
            stats["Media"] = round(float(series.mean()), 4) if not pd.isna(series.mean()) else "N/A"
            stats["Mediana"] = round(float(series.median()), 4) if not pd.isna(series.median()) else "N/A"
            stats["Desviación Estándar"] = round(float(series.std()), 4) if not pd.isna(series.std()) else "N/A"
            
            if not valid_data.empty:
                stats["Asimetría"] = round(float(valid_data.skew()), 4)
                stats["Curtosis"] = round(float(valid_data.kurtosis()), 4)
                
                q1 = valid_data.quantile(0.25)
                q3 = valid_data.quantile(0.75)
                iqr = q3 - q1
                lower_bound = q1 - 1.5 * iqr
                upper_bound = q3 + 1.5 * iqr
                outliers = ((valid_data < lower_bound) | (valid_data > upper_bound)).sum()
                stats["Valores atípicos (IQR)"] = int(outliers)
            else:
                stats["Valores atípicos (IQR)"] = 0
            
        return stats