import pandas as pd
import numpy as np


TIME_OPTIONS = [
    "Time [s]", "Time", "time", "timestamp", "Timestamp"
]

HR_OPTIONS = [
    "HR", "Heart Rate", "heart_rate", "BPM", "bpm"
]


def find_column(columns, options):
    lookup = {str(c).strip().lower(): c for c in columns}

    for option in options:
        if option.lower() in lookup:
            return lookup[option.lower()]

    return None


def load_dataset(uploaded_file):
    try:
        df = pd.read_csv(uploaded_file)

        time_col = find_column(df.columns, TIME_OPTIONS)
        hr_col = find_column(df.columns, HR_OPTIONS)

        if time_col is None or hr_col is None:
            raise ValueError(
                "Kolom waktu atau HR tidak ditemukan. "
                "Gunakan kolom Time [s] dan HR."
            )

        df = df[[time_col, hr_col]].copy()
        df.columns = ["Waktu", "BPM"]

        df["Waktu"] = pd.to_numeric(
            df["Waktu"], errors="coerce"
        )
        df["BPM"] = pd.to_numeric(
            df["BPM"], errors="coerce"
        )

        original_count = len(df)

        df = df.replace([np.inf, -np.inf], np.nan)
        df = df.dropna()

        if len(df) < 3:
            raise ValueError(
                "Minimal dibutuhkan 3 data valid."
            )

        if (df["BPM"] <= 0).any():
            raise ValueError(
                "Nilai BPM harus lebih besar dari nol."
            )

        df = df.sort_values("Waktu")

        if df["Waktu"].duplicated().any():
            raise ValueError(
                "Terdapat waktu pengukuran duplikat."
            )

        if not (df["Waktu"].diff().dropna() > 0).all():
            raise ValueError(
                "Waktu harus meningkat secara berurutan."
            )

        df = df.reset_index(drop=True)

        return df, {
            "jumlah_awal": original_count,
            "jumlah_valid": len(df),
            "jumlah_dihapus": original_count - len(df),
            "kolom_waktu": time_col,
            "kolom_hr": hr_col
        }

    except pd.errors.EmptyDataError:
        raise ValueError("File CSV kosong.")

    except pd.errors.ParserError:
        raise ValueError("Format CSV tidak dapat dibaca.")