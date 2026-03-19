import pandas as pd

class DataCleaner:
    # --- Limpieza de Nulos ---
    @staticmethod
    def drop_nulls(df: pd.DataFrame, column: str) -> pd.DataFrame:
        return df.dropna(subset=[column]).reset_index(drop=True)

    @staticmethod
    def fill_nulls_zero(df: pd.DataFrame, column: str) -> pd.DataFrame:
        df_clean = df.copy()
        df_clean[column] = df_clean[column].fillna(0)
        return df_clean

    @staticmethod
    def fill_nulls_mean(df: pd.DataFrame, column: str) -> pd.DataFrame:
        if pd.api.types.is_numeric_dtype(df[column]):
            mean_val = df[column].mean()
            df_clean = df.copy()
            df_clean[column] = df_clean[column].fillna(mean_val)
            return df_clean
        return df

    @staticmethod
    def fill_nulls_median(df: pd.DataFrame, column: str) -> pd.DataFrame:
        if pd.api.types.is_numeric_dtype(df[column]):
            median_val = df[column].median()
            df_clean = df.copy()
            df_clean[column] = df_clean[column].fillna(median_val)
            return df_clean
        return df

    @staticmethod
    def fill_nulls_mode(df: pd.DataFrame, column: str) -> pd.DataFrame:
        df_clean = df.copy()
        valid_data = df_clean[column].dropna()
        if not valid_data.empty:
            mode_val = valid_data.mode().iloc[0]
            df_clean[column] = df_clean[column].fillna(mode_val)
        return df_clean

    # --- Limpieza de Atípicos (Outliers) ---
    @staticmethod
    def drop_outliers_iqr(df: pd.DataFrame, column: str) -> pd.DataFrame:
        if pd.api.types.is_numeric_dtype(df[column]):
            q1 = df[column].quantile(0.25)
            q3 = df[column].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            cond = (df[column] >= lower) & (df[column] <= upper) | df[column].isna()
            return df[cond].reset_index(drop=True)
        return df

    @staticmethod
    def cap_outliers_iqr(df: pd.DataFrame, column: str) -> pd.DataFrame:
        if pd.api.types.is_numeric_dtype(df[column]):
            df_clean = df.copy()
            q1 = df_clean[column].quantile(0.25)
            q3 = df_clean[column].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            df_clean[column] = df_clean[column].clip(lower=lower, upper=upper)
            return df_clean
        return df

    # --- Limpieza de Texto ---
    @staticmethod
    def trim_whitespace(df: pd.DataFrame, column: str) -> pd.DataFrame:
        if pd.api.types.is_string_dtype(df[column]) or pd.api.types.is_object_dtype(df[column]):
            df_clean = df.copy()
            mask = df_clean[column].notna()
            df_clean.loc[mask, column] = df_clean.loc[mask, column].astype(str).str.strip()
            return df_clean
        return df

    # --- Casting de Datos ---
    @staticmethod
    def force_numeric(df: pd.DataFrame, column: str) -> pd.DataFrame:
        df_clean = df.copy()
        df_clean[column] = pd.to_numeric(df_clean[column], errors='coerce')
        return df_clean

    @staticmethod
    def force_datetime(df: pd.DataFrame, column: str) -> pd.DataFrame:
        df_clean = df.copy()
        df_clean[column] = pd.to_datetime(df_clean[column], errors='coerce')
        return df_clean

    @staticmethod
    def drop_global_duplicates(df: pd.DataFrame) -> pd.DataFrame:
        return df.drop_duplicates().reset_index(drop=True)