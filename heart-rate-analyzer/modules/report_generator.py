from datetime import datetime

def build_report(stats, source_name, method, threshold, row_count, example):
    if stats["perubahan_terbesar"] > 0:
        direction = "kenaikan"
    else:
        direction = "penurunan"
    lines = [
        "HEART RATE ANALYZER - LAPORAN ANALISIS",
        f"Waktu pembuatan laporan: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        f"Sumber dataset: {source_name}",
        f"Jumlah titik data: {row_count}",
        f"Metode numerik: {method}",
        f"Ambang stabilitas: ±{threshold} BPM/detik",
        "",
        "RINGKASAN DATA",
        f"Rata-rata HR: {stats['rata_rata']:.4f} BPM",
        f"HR tertinggi: {stats['maksimum']:.4f} BPM",
        f"HR terendah: {stats['minimum']:.4f} BPM",
        "",
        "HASIL TURUNAN PERTAMA",
        f"Turunan maksimum: {stats['turunan_maksimum']:.4f} BPM/detik",
        f"Turunan minimum: {stats['turunan_minimum']:.4f} BPM/detik",
        f"Perubahan absolut terbesar: {stats['perubahan_terbesar']:.4f} BPM/detik",
        f"Waktu perubahan absolut terbesar: {stats['waktu_perubahan_terbesar']:.2f} detik",
        f"Perubahan terbesar menunjukkan {direction}.",
        "",
        "CONTOH PERHITUNGAN",
        f"t1={example['t1']}, HR1={example['bpm1']}",
        f"t2={example['t2']}, HR2={example['bpm2']}",
        f"Delta HR={example['delta_bpm']}, Delta t={example['delta_t']}",
        f"Turunan pendekatan={example['hasil']:.4f} BPM/detik",
        "",
        "CATATAN: Hasil merupakan analisis matematis data, bukan diagnosis medis."
    ]
    return "\n".join(lines)
