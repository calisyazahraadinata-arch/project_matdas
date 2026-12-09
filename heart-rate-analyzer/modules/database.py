import os
import re
from pathlib import Path

import pandas as pd
import pymysql
from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = APP_DIR / ".env"


def load_db_env():
    """Muat variabel koneksi MySQL dari file .env."""
    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH, override=True)
    else:
        load_dotenv(override=True)


def get_db_config():
    """Ambil konfigurasi MySQL dari environment (.env)."""
    load_db_env()
    port_raw = os.getenv("DB_PORT", "3306").strip() or "3306"
    try:
        port = int(port_raw)
    except ValueError as exc:
        raise ValueError(f"Nilai DB_PORT di .env tidak valid: {port_raw}") from exc

    db_name = os.getenv("DB_NAME", "heart_rate_db").strip() or "heart_rate_db"
    if not re.fullmatch(r"[A-Za-z0-9_]+", db_name):
        raise ValueError(
            "Nilai DB_NAME di .env hanya boleh berisi huruf, angka, dan underscore (_)."
        )

    return {
        "host": os.getenv("DB_HOST", "localhost").strip() or "localhost",
        "port": port,
        "user": os.getenv("DB_USER", "root").strip() or "root",
        "password": os.getenv("DB_PASSWORD", ""),
        "database": db_name,
    }


def _connect(include_database=True):
    cfg = get_db_config()
    kwargs = {
        "host": cfg["host"],
        "port": cfg["port"],
        "user": cfg["user"],
        "password": cfg["password"],
        "charset": "utf8mb4",
        "connect_timeout": 5,
        "cursorclass": pymysql.cursors.DictCursor,
    }
    if include_database:
        kwargs["database"] = cfg["database"]
    return pymysql.connect(**kwargs)


def init_db():
    """Buat database dan tabel MySQL jika belum tersedia."""
    cfg = get_db_config()
    db_name = cfg["database"]
    with _connect(include_database=False) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()

    with _connect(include_database=True) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS `datasets` (
                  `id` INT AUTO_INCREMENT PRIMARY KEY,
                  `source_name` VARCHAR(255) NOT NULL,
                  `method` VARCHAR(50) NOT NULL,
                  `threshold_val` DOUBLE NOT NULL,
                  `row_count` INT NOT NULL,
                  `avg_bpm` DOUBLE NOT NULL,
                  `max_bpm` DOUBLE NOT NULL,
                  `min_bpm` DOUBLE NOT NULL,
                  `max_derivative` DOUBLE NULL,
                  `min_derivative` DOUBLE NULL,
                  `largest_change` DOUBLE NULL,
                  `largest_change_time` DOUBLE NULL,
                  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS `heart_rate_records` (
                  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
                  `dataset_id` INT NOT NULL,
                  `waktu` DOUBLE NOT NULL,
                  `bpm` DOUBLE NOT NULL,
                  `turunan` DOUBLE NULL,
                  `kondisi` VARCHAR(30) NOT NULL,
                  INDEX `idx_dataset_waktu` (`dataset_id`, `waktu`),
                  CONSTRAINT `fk_records_dataset`
                    FOREIGN KEY (`dataset_id`) REFERENCES `datasets` (`id`)
                    ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """
            )
        conn.commit()


def test_connection():
    """Uji koneksi ke MySQL sekaligus memastikan tabel siap digunakan."""
    try:
        cfg = get_db_config()
        init_db()
        return True, (
            f"Terhubung ke MySQL ({cfg['host']}:{cfg['port']}) "
            f"database `{cfg['database']}`."
        )
    except Exception as exc:
        return False, f"Gagal terhubung ke MySQL: {exc}"


def _to_nullable_float(value):
    return None if pd.isna(value) else float(value)


def save_analysis(result_df, stats, source_name, method, threshold):
    """Simpan ringkasan analisis dan seluruh titik data detak jantung ke MySQL."""
    init_db()
    source_label = (source_name or "Dataset CSV")[:255]
    rows = [
        (
            None,
            float(row.Waktu),
            float(row.BPM),
            _to_nullable_float(row.Turunan),
            str(row.Kondisi),
        )
        for row in result_df.itertuples(index=False)
    ]

    with _connect(include_database=True) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO `datasets` (
                  `source_name`, `method`, `threshold_val`, `row_count`,
                  `avg_bpm`, `max_bpm`, `min_bpm`,
                  `max_derivative`, `min_derivative`,
                  `largest_change`, `largest_change_time`
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    source_label,
                    str(method),
                    float(threshold),
                    int(len(result_df)),
                    float(stats["rata_rata"]),
                    float(stats["maksimum"]),
                    float(stats["minimum"]),
                    _to_nullable_float(stats["turunan_maksimum"]),
                    _to_nullable_float(stats["turunan_minimum"]),
                    _to_nullable_float(stats["perubahan_terbesar"]),
                    _to_nullable_float(stats["waktu_perubahan_terbesar"]),
                ),
            )
            dataset_id = cur.lastrowid
            rows_with_id = [(dataset_id, w, b, t, k) for _, w, b, t, k in rows]
            cur.executemany(
                """
                INSERT INTO `heart_rate_records`
                  (`dataset_id`, `waktu`, `bpm`, `turunan`, `kondisi`)
                VALUES (%s, %s, %s, %s, %s)
                """,
                rows_with_id,
            )
        conn.commit()
    return dataset_id


def list_datasets():
    """Ambil daftar dataset yang sudah tersimpan di MySQL."""
    init_db()
    with _connect(include_database=True) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                  `id`, `source_name`, `method`, `threshold_val`, `row_count`,
                  `avg_bpm`, `max_bpm`, `min_bpm`,
                  `largest_change`, `largest_change_time`, `created_at`
                FROM `datasets`
                ORDER BY `created_at` DESC, `id` DESC
                """
            )
            records = cur.fetchall()
    return pd.DataFrame(records)


def load_dataset_from_db(dataset_id):
    """Muat dataset (Waktu, BPM) dan metadatanya dari MySQL berdasarkan ID."""
    init_db()
    with _connect(include_database=True) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM `datasets` WHERE `id` = %s",
                (int(dataset_id),),
            )
            meta = cur.fetchone()
            if not meta:
                raise ValueError(f"Dataset dengan ID {dataset_id} tidak ditemukan.")

            cur.execute(
                """
                SELECT `waktu` AS `Waktu`, `bpm` AS `BPM`
                FROM `heart_rate_records`
                WHERE `dataset_id` = %s
                ORDER BY `waktu` ASC, `id` ASC
                """,
                (int(dataset_id),),
            )
            rows = cur.fetchall()

    if not rows:
        raise ValueError(f"Data rekaman untuk dataset ID {dataset_id} kosong.")

    df = pd.DataFrame(rows)
    return df, meta


def get_analysis_records(dataset_id):
    """Ambil data lengkap hasil analisis (Waktu, BPM, Turunan, Kondisi) dari MySQL."""
    init_db()
    with _connect(include_database=True) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                  `waktu` AS `Waktu`,
                  `bpm` AS `BPM`,
                  `turunan` AS `Turunan`,
                  `kondisi` AS `Kondisi`
                FROM `heart_rate_records`
                WHERE `dataset_id` = %s
                ORDER BY `waktu` ASC, `id` ASC
                """,
                (int(dataset_id),),
            )
            rows = cur.fetchall()
    return pd.DataFrame(rows)


def delete_dataset(dataset_id):
    """Hapus dataset beserta seluruh rekaman titik datanya dari MySQL."""
    init_db()
    with _connect(include_database=True) as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM `datasets` WHERE `id` = %s", (int(dataset_id),))
        conn.commit()
