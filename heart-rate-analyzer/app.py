import streamlit as st
import pandas as pd
import requests
import base64
from io import BytesIO
from pathlib import Path

from modules.data_processor import load_dataset
from modules.calculus import (
    calculate_derivative, classify_change, get_statistics,
    create_calculation_example
)
from modules.visualization import (
    heart_rate_chart, derivative_chart, comparison_chart
)
from modules.report_generator import build_report
from modules.database import (
    test_connection, get_db_config, save_analysis,
    list_datasets, load_dataset_from_db, get_analysis_records, delete_dataset
)

st.set_page_config(
    page_title="Heart Rate Analyzer",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Muat CSS dari folder assets
css_path = Path("assets/style.css")
if css_path.exists():
    st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>",
                unsafe_allow_html=True)

DATASET_PAGE = "https://physionet.org/content/bidmc/1.0.0/"
SAMPLE_URL = "https://physionet.org/files/bidmc/1.0.0/bidmc_csv/bidmc_01_Numerics.csv"
HEART_IMAGE = Path("assets/heart_3d.png")
HEART_IMAGE_URI = (
    "data:image/png;base64," + base64.b64encode(HEART_IMAGE.read_bytes()).decode("ascii")
    if HEART_IMAGE.exists() else ""
)
PLOTLY_CONFIG = {"displaylogo": False}

# State aplikasi (inisialisasi sebelum sidebar agar status dapat ditampilkan)
if "data" not in st.session_state:
    st.session_state.data = None
if "source" not in st.session_state:
    st.session_state.source = None
if "method" not in st.session_state:
    st.session_state.method = "Central Difference"
if "threshold" not in st.session_state:
    st.session_state.threshold = 0.05
if "preprocessing" not in st.session_state:
    st.session_state.preprocessing = None
if "anim_idx" not in st.session_state:
    st.session_state.anim_idx = 2
if "anim_playing" not in st.session_state:
    st.session_state.anim_playing = True
if "anim_mode" not in st.session_state:
    st.session_state.anim_mode = "Gambar Bertahap"
if "anim_speed" not in st.session_state:
    st.session_state.anim_speed = "2x"
if "anim_loop" not in st.session_state:
    st.session_state.anim_loop = True
if "anim_sig" not in st.session_state:
    st.session_state.anim_sig = None
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

def set_page(target_page):
    st.session_state.page = target_page
    for prefix in ("dash", "viz"):
        for suffix in ("mode", "speed", "loop", "scrub"):
            st.session_state.pop(f"{prefix}_{suffix}", None)

# Navigasi
st.sidebar.html(
    '<div class="sidebar-brand"><span class="brand-mark">'
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>'
    '</span><div><b>Heart Rate</b><span>CALCULUS ANALYZER</span></div></div>'
)

NAV_GROUPS = [
    ("UTAMA", [
        ("Dashboard", ":material/space_dashboard:"),
        ("Upload Dataset", ":material/upload_file:"),
    ]),
    ("ANALISIS", [
        ("Data Detak Jantung", ":material/table_rows:"),
        ("Analisis Kalkulus", ":material/functions:"),
        ("Visualisasi Grafik", ":material/monitoring:"),
        ("Hasil Analisis", ":material/analytics:"),
    ]),
    ("SISTEM", [
        ("Database MySQL", ":material/database:"),
        ("Tentang Aplikasi", ":material/info:"),
    ]),
]

for group_title, items in NAV_GROUPS:
    st.sidebar.html(f'<div class="nav-section">{group_title}</div>')
    for item_label, item_icon in items:
        is_active = st.session_state.page == item_label
        st.sidebar.button(
            item_label,
            key=f"nav_{item_label}",
            icon=item_icon,
            type="secondary" if is_active else "tertiary",
            use_container_width=True,
            on_click=set_page,
            args=(item_label,),
        )

page = st.session_state.page
active_label = st.session_state.source or "Belum ada dataset"
active_count = f"{len(st.session_state.data):,} titik" if st.session_state.data is not None else "Menunggu CSV / MySQL"
dot_cls = "st-status-dot online" if st.session_state.data is not None else "st-status-dot"
st.sidebar.html(
    f'<div class="sidebar-status"><div class="st-label"><span class="{dot_cls}"></span> DATASET AKTIF</div>'
    f'<div class="st-val">{active_label}</div>'
    f'<div class="st-meta">{active_count} • {st.session_state.method}</div></div>'
)

def load_bytes_as_dataset(raw_bytes, filename):
    df, info = load_dataset(BytesIO(raw_bytes))
    st.session_state.data = df
    st.session_state.source = filename
    st.session_state.preprocessing = info

def get_analysis():
    if st.session_state.data is None:
        return None
    result = calculate_derivative(
        st.session_state.data, st.session_state.method
    )
    result["Kondisi"] = result["Turunan"].apply(
        lambda x: classify_change(x, st.session_state.threshold)
    )
    return result

def require_data():
    if st.session_state.data is None:
        st.warning(
            "Belum ada dataset. Silakan unggah CSV atau ambil dataset "
            "BIDMC dari PhysioNet melalui menu Upload Dataset."
        )
        return False
    return True

def save_current_analysis_to_mysql():
    result = get_analysis()
    stats = get_statistics(result)
    return save_analysis(
        result,
        stats,
        st.session_state.source or "Dataset CSV",
        st.session_state.method,
        st.session_state.threshold,
    )

def page_header(kicker, title, description):
    st.markdown(
        f'<div class="page-heading"><div class="eyebrow">{kicker}</div>'
        f'<h1>{title}</h1><p>{description}</p></div>',
        unsafe_allow_html=True
    )

def metric_card(label, value, note, accent="blue"):
    st.markdown(
        f'<div class="metric-card {accent}"><div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div>'
        f'<div class="metric-note">{note}</div></div>',
        unsafe_allow_html=True
    )

def ekg_animation():
    st.markdown("""
    <div class="ekg-wrap" aria-label="Animasi garis elektrokardiogram">
      <div class="ekg-head">
        <div class="ekg-label"><span class="ekg-dot"></span> ECG WAVEFORM MONITOR</div>
        <div class="ekg-meta">f′(t) ≈ ΔHR / Δt • TELEMETRY</div>
      </div>
      <svg class="ekg-svg" viewBox="0 0 600 80" preserveAspectRatio="none">
        <path class="ekg-track" d="M0 42 H90 L108 42 L122 28 L137 58 L155 12 L174 42 H235 L253 42 L266 32 L280 51 L296 19 L312 42 H390 L408 42 L422 28 L437 58 L455 12 L474 42 H600"/>
        <path class="ekg-trace" d="M0 42 H90 L108 42 L122 28 L137 58 L155 12 L174 42 H235 L253 42 L266 32 L280 51 L296 19 L312 42 H390 L408 42 L422 28 L437 58 L455 12 L474 42 H600"/>
      </svg>
    </div>
    """, unsafe_allow_html=True)

def sync_animation_state(result):
    sig = (
        st.session_state.source,
        len(result),
        float(result["Waktu"].iloc[0]),
        float(result["Waktu"].iloc[-1]),
    )
    if st.session_state.anim_sig != sig:
        st.session_state.anim_sig = sig
        st.session_state.anim_idx = min(2, len(result))
    min_idx = min(2, len(result))
    st.session_state.anim_idx = max(min_idx, min(int(st.session_state.anim_idx), len(result)))

def slice_for_animation(result, idx, mode, window_points=60):
    if mode == "Monitor Berjalan":
        start = max(0, idx - window_points)
        df_slice = result.iloc[start:idx]
        t_min_all = float(result["Waktu"].iloc[0])
        t_max_all = float(result["Waktu"].iloc[-1])
        if len(result) <= window_points:
            x_range = [t_min_all, t_max_all]
        elif idx <= window_points:
            end_t = float(result["Waktu"].iloc[min(window_points - 1, len(result) - 1)])
            x_range = [t_min_all, end_t]
        else:
            x_range = [float(df_slice["Waktu"].iloc[0]), float(df_slice["Waktu"].iloc[-1])]
        return df_slice, x_range
    return result.iloc[:idx], None

def render_live_strip(row, playing, idx, total):
    dot_cls = "live-dot" if playing else "live-dot paused"
    status_txt = "LIVE DATA" if playing else "DIJEDA"
    deriv = row["Turunan"]
    deriv_txt = f"{deriv:+.4f} BPM/detik" if pd.notna(deriv) else "—"
    cond = row["Kondisi"]
    cond_cls = "cond-up" if cond == "Meningkat" else ("cond-down" if cond == "Menurun" else "cond-flat")
    st.markdown(f"""
    <div class="live-strip">
      <div class="live-badge"><span class="{dot_cls}"></span> {status_txt} ({idx}/{total})</div>
      <div class="live-values">
        <span>Waktu: <b>{row['Waktu']:.2f} detik</b></span>
        <span>HR: <b>{row['BPM']:.2f} BPM</b></span>
        <span>Turunan: <b>{deriv_txt}</b></span>
        <span class="cond-pill {cond_cls}">{cond}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

def render_chart_stack(result, chart_keys, include_comparison=True):
    mode = st.session_state.anim_mode
    if mode == "Statis (Semua Data)":
        st.plotly_chart(heart_rate_chart(result), use_container_width=True, key=chart_keys[0], config=PLOTLY_CONFIG)
        st.plotly_chart(derivative_chart(result), use_container_width=True, key=chart_keys[1], config=PLOTLY_CONFIG)
        if include_comparison:
            st.plotly_chart(comparison_chart(result), use_container_width=True, key=chart_keys[2], config=PLOTLY_CONFIG)
        return

    idx = st.session_state.anim_idx
    df_slice, x_range = slice_for_animation(result, idx, mode)
    st.progress(idx / len(result))
    render_live_strip(df_slice.iloc[-1], st.session_state.anim_playing, idx, len(result))
    st.plotly_chart(
        heart_rate_chart(df_slice, full_df=result, x_range=x_range, show_cursor=True),
        use_container_width=True,
        key=chart_keys[0],
        config=PLOTLY_CONFIG,
    )
    st.plotly_chart(
        derivative_chart(df_slice, full_df=result, x_range=x_range, show_cursor=True),
        use_container_width=True,
        key=chart_keys[1],
        config=PLOTLY_CONFIG,
    )
    if include_comparison:
        st.plotly_chart(
            comparison_chart(df_slice, full_df=result, x_range=x_range, show_cursor=True),
            use_container_width=True,
            key=chart_keys[2],
            config=PLOTLY_CONFIG,
        )

@st.fragment(run_every=0.2)
def live_charts_fragment(result, chart_keys, include_comparison=True):
    speed_map = {"1x": 1, "2x": 2, "5x": 5, "10x": 10}
    base = max(1, len(result) / 240)
    step = max(1, round(base * speed_map.get(st.session_state.anim_speed, 2)))
    idx = st.session_state.anim_idx + step
    if idx > len(result):
        if st.session_state.anim_loop:
            idx = min(2, len(result))
        else:
            idx = len(result)
            st.session_state.anim_playing = False
            st.session_state.anim_idx = idx
            st.rerun(scope="app")
    st.session_state.anim_idx = idx
    render_chart_stack(result, chart_keys, include_comparison=include_comparison)

def render_animated_charts_section(result, chart_keys, include_comparison=True, key_prefix="viz"):
    sync_animation_state(result)

    c_play, c_reset, c_mode, c_speed, c_loop = st.columns([0.95, 0.9, 2.3, 1.35, 1.0])
    with c_play:
        play_label = "Jeda" if st.session_state.anim_playing else "Putar"
        if st.button(
            play_label,
            key=f"{key_prefix}_play",
            use_container_width=True,
            type="primary",
            disabled=(st.session_state.anim_mode == "Statis (Semua Data)"),
        ):
            if not st.session_state.anim_playing and st.session_state.anim_idx >= len(result):
                st.session_state.anim_idx = min(2, len(result))
            st.session_state.anim_playing = not st.session_state.anim_playing
            st.rerun()
    with c_reset:
        if st.button(
            "Ulangi",
            key=f"{key_prefix}_reset",
            use_container_width=True,
            disabled=(st.session_state.anim_mode == "Statis (Semua Data)"),
        ):
            st.session_state.anim_idx = min(2, len(result))
            st.session_state.anim_playing = True
            st.rerun()
    with c_mode:
        mode_options = ["Gambar Bertahap", "Monitor Berjalan", "Statis (Semua Data)"]
        selected_mode = st.segmented_control(
            "Mode tampilan",
            mode_options,
            default=st.session_state.anim_mode,
            key=f"{key_prefix}_mode",
            label_visibility="collapsed",
        )
        if selected_mode:
            st.session_state.anim_mode = selected_mode
    with c_speed:
        speed_options = ["1x", "2x", "5x", "10x"]
        selected_speed = st.segmented_control(
            "Kecepatan",
            speed_options,
            default=st.session_state.anim_speed,
            key=f"{key_prefix}_speed",
            label_visibility="collapsed",
            disabled=(st.session_state.anim_mode == "Statis (Semua Data)"),
        )
        if selected_speed:
            st.session_state.anim_speed = selected_speed
    with c_loop:
        st.session_state.anim_loop = st.checkbox(
            "Loop",
            value=st.session_state.anim_loop,
            key=f"{key_prefix}_loop",
            disabled=(st.session_state.anim_mode == "Statis (Semua Data)"),
        )

    scrub_key = f"{key_prefix}_scrub"
    if st.session_state.anim_mode == "Statis (Semua Data)":
        st.session_state.pop(scrub_key, None)
        render_chart_stack(result, chart_keys, include_comparison=include_comparison)
    elif st.session_state.anim_playing:
        st.session_state.pop(scrub_key, None)
        live_charts_fragment(result, chart_keys, include_comparison=include_comparison)
    else:
        st.session_state.anim_idx = st.slider(
            "Geser posisi titik data",
            min_value=min(2, len(result)),
            max_value=len(result),
            value=int(st.session_state.anim_idx),
            key=scrub_key,
        )
        render_chart_stack(result, chart_keys, include_comparison=include_comparison)

# Header dashboard
if page == "Dashboard":
    st.markdown(f"""
    <div class="hero">
      <div class="hero-copy">
        <div class="hero-tag"><span></span> PHYSIONET BIDMC • KALKULUS DIFERENSIAL</div>
        <h1>Heart Rate <span class="accent">Analyzer</span></h1>
        <p>Analisis laju perubahan detak jantung terhadap waktu menggunakan metode finite difference dan visualisasi telemetri real-time.</p>
      </div>
      <div class="hero-heart">
        <div class="heart-pulse">
          <img src="{HEART_IMAGE_URI}" alt="Ilustrasi anatomi jantung 3D">
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)
    ekg_animation()
else:
    page_header("HEART RATE ANALYZER", page, "Analisis data detak jantung dengan metode numerik dan konsep kalkulus.")

# Dashboard
if page == "Dashboard":
    if not require_data():
        left, right = st.columns([1.55, 1])
        with left:
            st.markdown('<div class="section-title">Mulai analisis</div>', unsafe_allow_html=True)
            st.markdown("""
            <div class="welcome-card">
              <div class="source-label">LANGKAH AWAL</div>
              <h3>Belum ada dataset yang dimuat</h3>
              <p>Unggah file CSV pengukuran Anda, muat rekaman BIDMC Record 01 dari PhysioNet, atau buka menu Database MySQL untuk memuat riwayat tersimpan.</p>
            </div>
            """, unsafe_allow_html=True)
            st.link_button("Buka sumber dataset PhysioNet", DATASET_PAGE)
        with right:
            st.markdown('<div class="section-title">Tentang analisis</div>', unsafe_allow_html=True)
            st.markdown("""
            <div class="info-card">
              <b>Turunan pertama</b>
              <div class="formula">f′(t) ≈ Δf / Δt</div>
              <p>Menunjukkan seberapa cepat nilai BPM berubah terhadap waktu, dalam satuan BPM/detik.</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        result = get_analysis()
        stats = get_statistics(result)
        st.markdown('<div class="section-title">Ringkasan pengukuran</div>', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            metric_card("RATA-RATA DETAK JANTUNG", f"{stats['rata_rata']:.1f}", "BPM", "blue")
        with c2:
            metric_card("NILAI TERTINGGI", f"{stats['maksimum']:.1f}", "BPM", "red")
        with c3:
            metric_card("NILAI TERENDAH", f"{stats['minimum']:.1f}", "BPM", "blue")
        with c4:
            metric_card("JUMLAH PENGUKURAN", f"{len(result):,}", "baris data valid", "dark")

        chart_col, side_col = st.columns([1.85, 1])
        with chart_col:
            st.markdown('<div class="section-title">Tren & Laju Perubahan Detak Jantung</div>', unsafe_allow_html=True)
            st.markdown('<div class="panel-caption">Animasi telemetri Heart Rate (BPM) dan turunan pertama f′(t) sesuai dataset aktif</div>', unsafe_allow_html=True)
            render_animated_charts_section(result, ("dash_hr", "dash_deriv"), include_comparison=False, key_prefix="dash")
        with side_col:
            st.markdown('<div class="section-title">Rekaman aktif</div>', unsafe_allow_html=True)
            if HEART_IMAGE.exists():
                st.markdown(f'<div class="heart-panel"><div class="heart-pulse"><img src="{HEART_IMAGE_URI}" alt="Ilustrasi anatomi jantung"></div><div class="heart-caption">ILUSTRASI ANATOMI JANTUNG</div></div>', unsafe_allow_html=True)
            st.markdown(f"""
            <div class="source-card">
              <div class="source-label">DATASET AKTIF</div>
              <b>{st.session_state.source or "Dataset CSV"}</b>
              <p>Rentang waktu: {result['Waktu'].min():.2f} – {result['Waktu'].max():.2f} detik</p>
              <p>Jumlah titik pengukuran: {len(result):,}</p>
            </div>
            """, unsafe_allow_html=True)
            st.markdown(f"""
            <div class="info-card" style="margin-top: 10px;">
              <div class="source-label">PERUBAHAN TERBESAR</div>
              <b>{stats['perubahan_terbesar']:+.4f} BPM/detik</b>
              <p>Terdeteksi pada t = {stats['waktu_perubahan_terbesar']:.2f} detik ({st.session_state.method}).</p>
            </div>
            """, unsafe_allow_html=True)
        st.caption("Seluruh statistik dan grafik dihitung dari dataset yang sedang aktif. Visualisasi ini bersifat edukatif, bukan alat diagnosis.")

# Upload
elif page == "Upload Dataset":
    st.markdown('<div class="content-panel">', unsafe_allow_html=True)
    st.markdown("Unggah CSV yang memiliki kolom waktu dan detak jantung. Format BIDMC Numerics menggunakan `Time [s]` dan `HR`.")
    uploaded = st.file_uploader("Pilih file CSV", type=["csv"])
    if uploaded is not None:
        try:
            df, info = load_dataset(uploaded)
            st.session_state.data = df
            st.session_state.source = uploaded.name
            st.session_state.preprocessing = info
            st.success("Dataset berhasil dibaca dan divalidasi.")
            st.dataframe(df.head(10), use_container_width=True)
            st.write(f"Data valid: {info['jumlah_valid']} dari {info['jumlah_awal']} baris.")
            st.write(f"Baris yang dibuang karena kosong/tidak valid: {info['jumlah_dihapus']}.")
        except Exception as exc:
            st.error(f"Gagal memproses dataset: {exc}")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">Atau ambil dataset asli dari PhysioNet</div>', unsafe_allow_html=True)
    st.write("Aplikasi dapat mengambil rekaman BIDMC nomor 01 langsung dari repositori PhysioNet.")
    st.link_button("Buka halaman dataset PhysioNet", DATASET_PAGE)
    if st.button("Muat BIDMC Record 01", type="primary"):
        try:
            response = requests.get(SAMPLE_URL, timeout=30)
            response.raise_for_status()
            load_bytes_as_dataset(response.content, "bidmc_01_Numerics.csv (PhysioNet)")
            st.success("Dataset asli BIDMC Record 01 berhasil dimuat.")
            st.dataframe(st.session_state.data.head(10), use_container_width=True)
        except Exception as exc:
            st.error(f"Dataset tidak dapat diunduh. Periksa koneksi internet. Detail: {exc}")

    if st.session_state.data is not None:
        st.markdown('<div class="section-title">Simpan ke Database MySQL</div>', unsafe_allow_html=True)
        if st.button("Simpan Dataset Aktif ke MySQL", key="save_upload_mysql"):
            try:
                dataset_id = save_current_analysis_to_mysql()
                st.success(f"Dataset dan hasil analisis berhasil disimpan ke MySQL (ID: {dataset_id}).")
            except Exception as exc:
                st.error(f"Gagal menyimpan ke MySQL. Pastikan MySQL berjalan dan konfigurasi .env benar. Detail: {exc}")

# Data
elif page == "Data Detak Jantung":
    if require_data():
        st.markdown(f"**Sumber:** {st.session_state.source}")
        st.dataframe(st.session_state.data, use_container_width=True, height=460)
        st.download_button(
            "Unduh data yang sudah divalidasi",
            st.session_state.data.to_csv(index=False).encode("utf-8"),
            "data_detak_jantung_valid.csv", "text/csv"
        )

# Calculus
elif page == "Analisis Kalkulus":
    if require_data():
        st.markdown("""
        <div class="formula-panel">
          <div class="eyebrow">DASAR MATEMATIS</div>
          <h3>Turunan pertama sebagai laju perubahan</h3>
          <p>Fungsi detak jantung dinyatakan sebagai f(t). Untuk data diskrit, turunan didekati menggunakan metode selisih hingga.</p>
        </div>
        """, unsafe_allow_html=True)
        st.latex(r"f'(t) \\approx \\frac{\\Delta f}{\\Delta t} = \\frac{f(t_2)-f(t_1)}{t_2-t_1}")
        method = st.selectbox(
            "Pilih metode numerik",
            ["Central Difference", "Forward Difference", "Backward Difference"],
            index=["Central Difference", "Forward Difference", "Backward Difference"].index(st.session_state.method)
        )
        st.session_state.method = method
        threshold = st.number_input(
            "Ambang kondisi relatif stabil (BPM/detik)",
            min_value=0.0, max_value=10.0,
            value=float(st.session_state.threshold), step=0.01
        )
        st.session_state.threshold = threshold
        result = get_analysis()
        stats = get_statistics(result)
        a, b, c = st.columns(3)
        a.metric("Turunan maksimum", f"{stats['turunan_maksimum']:.4f} BPM/detik")
        b.metric("Turunan minimum", f"{stats['turunan_minimum']:.4f} BPM/detik")
        c.metric("Perubahan absolut terbesar", f"{stats['perubahan_terbesar']:.4f} BPM/detik")
        example = create_calculation_example(result, st.session_state.method)
        if example:
            st.markdown("### Contoh perhitungan dari data asli")
            st.latex(
                rf"f'(t) \\approx \\frac{{{example['bpm2']:.2f}-{example['bpm1']:.2f}}}{{{example['t2']:.2f}-{example['t1']:.2f}}}"
                rf" = {example['hasil']:.4f}\\ \\text{{BPM/detik}}"
            )
            st.write(
                f"HR {example['bpm1']:.2f} BPM pada t = {example['t1']:.2f} detik dan "
                f"HR {example['bpm2']:.2f} BPM pada t = {example['t2']:.2f} detik."
            )
        st.markdown("### Tabel hasil turunan")
        st.dataframe(result, use_container_width=True, height=380)
        st.caption("Untuk Forward/Backward Difference, titik ujung yang tidak memiliki pasangan arah perhitungan ditampilkan kosong.")

# Charts
elif page == "Visualisasi Grafik":
    if require_data():
        result = get_analysis()
        render_animated_charts_section(result, ("viz_hr", "viz_deriv", "viz_comp"), include_comparison=True, key_prefix="viz")

# Results
elif page == "Hasil Analisis":
    if require_data():
        result = get_analysis()
        stats = get_statistics(result)
        example = create_calculation_example(result, st.session_state.method)
        positive = int((result["Turunan"] > st.session_state.threshold).sum())
        negative = int((result["Turunan"] < -st.session_state.threshold).sum())
        stable = int((result["Turunan"].abs() <= st.session_state.threshold).sum())
        st.markdown("### Interpretasi berdasarkan turunan pertama")
        st.write(f"- Jumlah titik dengan laju perubahan positif: **{positive}**.")
        st.write(f"- Jumlah titik dengan laju perubahan negatif: **{negative}**.")
        st.write(f"- Jumlah titik yang relatif stabil menurut ambang yang dipilih: **{stable}**.")
        direction = "kenaikan" if stats["perubahan_terbesar"] > 0 else "penurunan"
        st.write(
            f"- Perubahan absolut terbesar terdeteksi pada waktu "
            f"**{stats['waktu_perubahan_terbesar']:.2f} detik**, dengan "
            f"laju {stats['perubahan_terbesar']:.4f} BPM/detik (menunjukkan {direction})."
        )
        st.write(
            f"- Rata-rata HR adalah **{stats['rata_rata']:.2f} BPM**, "
            f"dengan nilai terendah {stats['minimum']:.2f} BPM dan tertinggi {stats['maksimum']:.2f} BPM."
        )
        st.info("Interpretasi ini hanya menjelaskan perubahan matematis pada rekaman. Hasil bukan diagnosis dan tidak menentukan kondisi kesehatan seseorang.")
        st.download_button(
            "Unduh hasil perhitungan CSV",
            result.to_csv(index=False).encode("utf-8"),
            "hasil_analisis_heart_rate.csv", "text/csv"
        )
        report = build_report(
            stats, st.session_state.source, st.session_state.method,
            st.session_state.threshold, len(result), example
        )
        st.download_button(
            "Unduh laporan ringkasan TXT", report.encode("utf-8"),
            "laporan_heart_rate.txt", "text/plain"
        )
        if st.button("Simpan Hasil Analisis ke MySQL", type="primary", key="save_results_mysql"):
            try:
                dataset_id = save_current_analysis_to_mysql()
                st.success(f"Hasil analisis berhasil disimpan ke database MySQL (ID: {dataset_id}).")
            except Exception as exc:
                st.error(f"Gagal menyimpan ke MySQL. Periksa file .env dan pastikan server MySQL aktif. Detail: {exc}")

# Database MySQL
elif page == "Database MySQL":
    st.markdown('<div class="section-title">Konfigurasi Koneksi (.env)</div>', unsafe_allow_html=True)
    try:
        cfg = get_db_config()
        st.write(
            f"**Host:** `{cfg['host']}` • **Port:** `{cfg['port']}` • "
            f"**User:** `{cfg['user']}` • **Database:** `{cfg['database']}`"
        )
    except Exception as exc:
        st.error(f"Konfigurasi .env tidak valid: {exc}")

    c_test, c_save = st.columns(2)
    with c_test:
        if st.button("Uji & Inisialisasi Koneksi MySQL", use_container_width=True):
            ok, msg = test_connection()
            if ok:
                st.success(msg)
            else:
                st.error(msg)
                st.info("Pastikan layanan MySQL/MariaDB berjalan dan sesuaikan kredensial di file `heart-rate-analyzer/.env`.")
    with c_save:
        if st.button(
            "Simpan Dataset Aktif ke MySQL",
            type="primary",
            use_container_width=True,
            disabled=(st.session_state.data is None),
        ):
            try:
                dataset_id = save_current_analysis_to_mysql()
                st.success(f"Dataset aktif berhasil disimpan ke MySQL dengan ID: {dataset_id}.")
            except Exception as exc:
                st.error(f"Gagal menyimpan ke MySQL: {exc}")

    st.markdown('<div class="section-title">Riwayat Dataset Tersimpan</div>', unsafe_allow_html=True)
    try:
        saved_df = list_datasets()
        if saved_df.empty:
            st.info("Belum ada dataset yang tersimpan di database MySQL.")
        else:
            st.dataframe(saved_df, use_container_width=True, hide_index=True)
            options = {
                f"ID {row['id']} — {row['source_name']} ({row['row_count']} baris, {row['method']})": int(row["id"])
                for _, row in saved_df.iterrows()
            }
            selected_label = st.selectbox("Pilih dataset tersimpan", list(options.keys()))
            selected_id = options[selected_label]
            col_load, col_del = st.columns(2)
            with col_load:
                if st.button("Muat Dataset ke Aplikasi", type="primary", use_container_width=True):
                    df_loaded, meta = load_dataset_from_db(selected_id)
                    st.session_state.data = df_loaded
                    st.session_state.source = f"{meta['source_name']} (MySQL #{selected_id})"
                    if meta["method"] in ["Central Difference", "Forward Difference", "Backward Difference"]:
                        st.session_state.method = meta["method"]
                    st.session_state.threshold = float(meta["threshold_val"])
                    st.session_state.preprocessing = {
                        "jumlah_awal": len(df_loaded),
                        "jumlah_valid": len(df_loaded),
                        "jumlah_dihapus": 0,
                        "kolom_waktu": "Waktu",
                        "kolom_hr": "BPM",
                    }
                    st.success(f"Dataset ID {selected_id} berhasil dimuat. Buka menu Visualisasi Grafik atau Analisis Kalkulus untuk melihatnya.")
            with col_del:
                if st.button("Hapus Dataset dari MySQL", use_container_width=True):
                    delete_dataset(selected_id)
                    st.success(f"Dataset ID {selected_id} berhasil dihapus dari MySQL.")
                    st.rerun()

            with st.expander(f"Lihat data hasil analisis tersimpan (ID {selected_id})"):
                records_df = get_analysis_records(selected_id)
                st.dataframe(records_df, use_container_width=True, height=320)
    except Exception as exc:
        st.warning(f"Belum dapat membaca riwayat dari MySQL: {exc}")
        st.caption("Jika MySQL belum dijalankan atau memakai password, edit file `heart-rate-analyzer/.env` lalu klik Uji & Inisialisasi Koneksi MySQL.")

# About
elif page == "Tentang Aplikasi":
    st.markdown("""
    **Heart Rate Analyzer** merupakan aplikasi pembelajaran Matematika Dasar
    yang menerapkan konsep turunan pertama untuk menganalisis perubahan
    detak jantung terhadap waktu.

    **Sumber dataset utama:** BIDMC PPG and Respiration Dataset, PhysioNet,
    versi 1.0.0.

    **Informasi penelitian:** Pimentel, M.A.F. et al. (2016).
    *Towards a Robust Estimation of Respiratory Rate from Pulse Oximeters*.
    IEEE Transactions on Biomedical Engineering, 64(8), 1914–1923.
    DOI: 10.1109/TBME.2016.2613124.

    **Metode:** Finite Difference (forward, backward, dan central).

    **Teknologi:** Python, Streamlit, Pandas, NumPy, dan Plotly.

    **Lisensi dataset:** Open Data Commons Attribution License v1.0.
    """)
    st.markdown(f"[Buka dokumentasi dan unduh dataset PhysioNet]({DATASET_PAGE})")
    st.warning("Aplikasi ini dibuat untuk tujuan edukasi matematika dan analisis data, bukan untuk diagnosis atau pengambilan keputusan medis.")
