# Heart Rate Analyzer – Analisis Detak Jantung Berbasis Kalkulus

Aplikasi edukasi berbasis Streamlit untuk menghitung laju perubahan heart rate (HR) terhadap waktu menggunakan metode finite difference.

## Dataset
Dataset utama: BIDMC PPG and Respiration Dataset v1.0.0 dari PhysioNet.
https://physionet.org/content/bidmc/1.0.0/

Gunakan file `bidmc_01_Numerics.csv` atau tekan tombol **Muat BIDMC Record 01** pada menu Upload Dataset. Kolom sumber yang digunakan adalah `Time [s]` dan `HR`. HR berasal dari parameter fisiologis hasil pengukuran/monitoring pada rekaman penelitian.

Sitasi penelitian:
Pimentel, M.A.F. et al. (2016). Towards a Robust Estimation of Respiratory Rate from Pulse Oximeters. IEEE Transactions on Biomedical Engineering, 64(8), 1914–1923. DOI: 10.1109/TBME.2016.2613124.

## Instalasi Windows / VS Code

1. Pastikan Python 3.10 atau lebih baru sudah terpasang.
2. Ekstrak ZIP project.
3. Buka folder `heart-rate-analyzer` melalui VS Code.
4. Buka Terminal di VS Code.
5. Buat virtual environment:

   ```powershell
   py -m venv .venv
   ```

6. Aktifkan virtual environment:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   Jika menggunakan Command Prompt:

   ```cmd
   .venv\Scripts\activate.bat
   ```

7. Install library:

   ```powershell
   python -m pip install -r requirements.txt
   ```

8. Jalankan aplikasi:

   ```powershell
   python -m streamlit run app.py
   ```

9. Browser akan membuka alamat lokal Streamlit (umumnya http://localhost:8501).

## Format CSV untuk upload
CSV minimal memiliki dua kolom:
- Waktu: `Time [s]`, `Time`, `time`, `timestamp`, atau `Timestamp`
- HR: `HR`, `Heart Rate`, `heart_rate`, `BPM`, atau `bpm`

Waktu harus numerik dalam detik dan meningkat tanpa duplikasi. Nilai HR harus numerik dan lebih besar dari nol. Data kosong/non-numerik akan dibuang dan jumlahnya dilaporkan. Baris waktu duplikat atau BPM tidak valid akan menyebabkan validasi gagal agar urutan pengukuran tidak diubah secara diam-diam.

## Metode
- Forward Difference: turunan di titik i menggunakan titik i dan i+1.
- Backward Difference: turunan di titik i menggunakan titik i-1 dan i.
- Central Difference: pendekatan pusat pada titik interior, dengan pendekatan satu sisi di kedua ujung melalui `numpy.gradient`.

Satuan turunan adalah BPM/detik apabila waktu dalam detik.

## Batasan
Hasil merupakan analisis matematis atas parameter HR pada dataset. Bukan alat diagnosis medis dan tidak boleh digunakan untuk keputusan klinis.
