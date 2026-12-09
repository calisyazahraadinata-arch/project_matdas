import numpy as np
import pandas as pd

def calculate_derivative(df, method="Central Difference"):
    time = df["Waktu"].to_numpy(dtype=float)
    bpm = df["BPM"].to_numpy(dtype=float)
    if len(time) < 3:
        raise ValueError("Minimal diperlukan 3 titik data.")
    if not np.all(np.diff(time) > 0):
        raise ValueError("Interval waktu harus positif.")
    if method == "Forward Difference":
        derivative = np.full(len(time), np.nan)
        derivative[:-1] = np.diff(bpm) / np.diff(time)
    elif method == "Backward Difference":
        derivative = np.full(len(time), np.nan)
        derivative[1:] = np.diff(bpm) / np.diff(time)
    else:
        derivative = np.gradient(bpm, time)
    result = df.copy()
    result["Turunan"] = derivative
    return result

def classify_change(value, threshold=0.05):
    if pd.isna(value):
        return "Tidak tersedia"
    if value > threshold:
        return "Meningkat"
    if value < -threshold:
        return "Menurun"
    return "Relatif Stabil"

def get_statistics(result):
    valid = result.dropna(subset=["Turunan"])
    if valid.empty:
        raise ValueError("Tidak ada hasil turunan yang valid.")
    max_index = valid["Turunan"].abs().idxmax()
    return {
        "rata_rata": result["BPM"].mean(),
        "maksimum": result["BPM"].max(),
        "minimum": result["BPM"].min(),
        "turunan_maksimum": result["Turunan"].max(),
        "turunan_minimum": result["Turunan"].min(),
        "perubahan_terbesar": result.loc[max_index, "Turunan"],
        "waktu_perubahan_terbesar": result.loc[max_index, "Waktu"]
    }

def create_calculation_example(result, method="Central Difference"):
    valid = result.dropna(subset=["Turunan"])
    if valid.empty:
        return None
    index = valid["Turunan"].abs().idxmax()
    if method == "Forward Difference":
        left, right = index, index + 1
    elif method == "Backward Difference":
        left, right = index - 1, index
    elif index == 0:
        left, right = 0, 1
    elif index == len(result) - 1:
        left, right = index - 1, index
    else:
        left, right = index - 1, index + 1
    first, second = result.iloc[left], result.iloc[right]
    dt = second["Waktu"] - first["Waktu"]
    dbpm = second["BPM"] - first["BPM"]
    return {
        "t1": first["Waktu"], "t2": second["Waktu"],
        "bpm1": first["BPM"], "bpm2": second["BPM"],
        "delta_t": dt, "delta_bpm": dbpm, "hasil": dbpm / dt
    }
