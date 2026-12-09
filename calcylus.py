import numpy as np
import pandas as pd


def calculate_derivative(df, method="Central Difference"):
    time = df["Waktu"].to_numpy(dtype=float)
    bpm = df["BPM"].to_numpy(dtype=float)

    if len(time) < 3:
        raise ValueError(
            "Minimal diperlukan 3 titik data."
        )

    if not np.all(np.diff(time) > 0):
        raise ValueError(
            "Interval waktu harus positif."
        )

    if method == "Forward Difference":

        derivative = np.full(len(time), np.nan)

        derivative[:-1] = (
            np.diff(bpm) / np.diff(time)
        )

    elif method == "Backward Difference":

        derivative = np.full(len(time), np.nan)

        derivative[1:] = (
            np.diff(bpm) / np.diff(time)
        )

    else:
        # Central difference untuk titik interior.
        # Forward/backward difference untuk kedua ujung.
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


def create_calculation_example(result):
    valid = result.dropna(subset=["Turunan"])

    if valid.empty:
        return None

    index = valid["Turunan"].abs().idxmax()

    previous = result.iloc[index - 1]
    current = result.iloc[index]

    dt = current["Waktu"] - previous["Waktu"]
    dbpm = current["BPM"] - previous["BPM"]

    return {
        "t1": previous["Waktu"],
        "t2": current["Waktu"],
        "bpm1": previous["BPM"],
        "bpm2": current["BPM"],
        "delta_t": dt,
        "delta_bpm": dbpm,
        "hasil": dbpm / dt
    }