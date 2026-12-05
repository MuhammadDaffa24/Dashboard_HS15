from clean_data import buat_star_schema, ekstrak_dan_bersihkan
import os
from urllib.parse import quote_plus
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.types import Integer, String, Numeric

URUTAN_BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]


def _bangun_url_dari_secrets_atau_env(default_url, ganti_dbname=None):
    try:
        import streamlit as st
        if "postgres" in st.secrets:
            pg = st.secrets["postgres"]
            user = quote_plus(str(pg["user"]))
            password = quote_plus(str(pg["password"]))
            host = str(pg["host"])
            port = int(pg.get("port", 5432))
            dbname = ganti_dbname if ganti_dbname else str(pg["dbname"])
            sslmode = str(pg.get("sslmode", "prefer"))
            return f"postgresql://{user}:{password}@{host}:{port}/{dbname}?sslmode={sslmode}"
        if "DB_URL" in st.secrets:
            return str(st.secrets["DB_URL"])
    except Exception:
        pass
    return os.getenv("DATABASE_URL", default_url)


DEFAULT_DB_URL = os.getenv(
    "DEFAULT_DB_URL",
    _bangun_url_dari_secrets_atau_env("postgresql://postgres:muhdaffa24@localhost:5432/postgres", ganti_dbname="postgres")
)
TARGET_DB_URL = _bangun_url_dari_secrets_atau_env(
    "postgresql://postgres:muhdaffa24@localhost:5432/db_ekspor_hs15"
)


def _is_remote_host(db_url):
    lowered = (db_url or "").lower()
    return ("localhost" not in lowered) and ("127.0.0.1" not in lowered)


# ============================================================
# 1. PEMBUATAN BASIS DATA POSTGRESQL
# ============================================================
def buat_database_jika_belum_ada(default_url=DEFAULT_DB_URL, target_url=TARGET_DB_URL):
    """Memeriksa dan membuat database db_ekspor_hs15 jika belum ada di PostgreSQL lokal"""
    if _is_remote_host(target_url) or "neon.tech" in (target_url or "").lower():
        return
    engine_default = create_engine(default_url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    with engine_default.connect() as conn:
        result = conn.execute(text("SELECT 1 FROM pg_database WHERE datname='db_ekspor_hs15'"))
        if not result.scalar():
            conn.execute(text("CREATE DATABASE db_ekspor_hs15"))
            print("Database 'db_ekspor_hs15' berhasil dibuat di PostgreSQL!")
        else:
            print("Database 'db_ekspor_hs15' sudah terdeteksi.")


def cek_tabel_sudah_ada(engine):
    """Memeriksa apakah tabel-tabel Star Schema sudah ada di Data Warehouse"""
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT COUNT(*) 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
              AND table_name IN ('dim_waktu', 'dim_negara', 'dim_pelabuhan', 'fact_ekspor')
        """))
        return result.scalar() == 4


# ============================================================
# 2. INITIAL LOAD (PEMUATAN AWAL FULL STAR SCHEMA)
# ============================================================
def initial_load(engine_target):
    print("=== [INITIAL LOAD] MEMUAT DATA AWAL KE DATA WAREHOUSE ===")
    dim_waktu, dim_negara, dim_pelabuhan, fact_ekspor, _ = buat_star_schema()

    dim_waktu['Bulan'] = dim_waktu['Bulan'].astype(str).str.slice(0, 20)
    dim_negara['Nama_Negara'] = dim_negara['Nama_Negara'].astype(str).str.slice(0, 100)
    dim_pelabuhan['Nama_Pelabuhan'] = dim_pelabuhan['Nama_Pelabuhan'].astype(str).str.slice(0, 100)

    with engine_target.begin() as conn:
        dim_waktu.to_sql(
            'dim_waktu', conn, if_exists='replace', index=False,
            dtype={'Waktu_ID': Integer(), 'Tahun': Integer(), 'Bulan': String(20)}
        )
        dim_negara.to_sql(
            'dim_negara', conn, if_exists='replace', index=False,
            dtype={'Negara_ID': Integer(), 'Nama_Negara': String(100)}
        )
        dim_pelabuhan.to_sql(
            'dim_pelabuhan', conn, if_exists='replace', index=False,
            dtype={'Pelabuhan_ID': Integer(), 'Nama_Pelabuhan': String(100)}
        )
        fact_ekspor.to_sql(
            'fact_ekspor', conn, if_exists='replace', index=False,
            dtype={
                'Fakta_ID': Integer(),
                'Waktu_ID': Integer(),
                'Negara_ID': Integer(),
                'Pelabuhan_ID': Integer(),
                'Nilai_Ekspor_USD': Numeric(precision=18, scale=2),
                'Berat_Ekspor_KG': Numeric(precision=18, scale=2)
            }
        )

    print(f"Initial Load selesai! Total Fakta dimuat: {len(fact_ekspor):,} baris.")


# ============================================================
# 3. INCREMENTAL LOAD (PEMBARUAN DATA PERIODE BARU)
# ============================================================
def incremental_load(engine_target):
    print("=== [INCREMENTAL LOAD] MEMERIKSA PERIODE DATA BARU ===")

    # 1. Ambil hasil Extract & Transform dari clean_data.py
    df_sumber = ekstrak_dan_bersihkan()
    df_sumber = df_sumber.dropna(subset=["Tahun", "Bulan"]).copy()
    df_sumber["Bulan"] = df_sumber["Bulan"].astype(str).str.strip()
    df_sumber = df_sumber[df_sumber["Bulan"].isin(URUTAN_BULAN)].copy()

    # 2. Ambil periode, master dimensi, & jumlah baris lama di PostgreSQL
    with engine_target.connect() as conn:
        existing_waktu = pd.read_sql('SELECT "Waktu_ID", "Tahun", "Bulan" FROM dim_waktu', conn)
        existing_negara = pd.read_sql('SELECT "Negara_ID", "Nama_Negara" FROM dim_negara', conn)
        existing_pelabuhan = pd.read_sql('SELECT "Pelabuhan_ID", "Nama_Pelabuhan" FROM dim_pelabuhan', conn)
        max_fakta_id = conn.execute(text('SELECT COALESCE(MAX("Fakta_ID"), 0) FROM fact_ekspor')).scalar()
        jumlah_data_lama = conn.execute(text('SELECT COUNT(*) FROM fact_ekspor')).scalar()

    # 3. Identifikasi periode (Tahun, Bulan) yang belum ada di Data Warehouse
    periode_tersimpan = set(zip(existing_waktu["Tahun"].astype(int), existing_waktu["Bulan"].astype(str).str.strip()))
    df_baru = df_sumber[
        ~df_sumber.apply(lambda r: (int(r["Tahun"]), str(r["Bulan"]).strip()) in periode_tersimpan, axis=1)
    ].copy()

    if df_baru.empty:
        print("=" * 55)
        print("RINGKASAN INCREMENTAL LOAD:")
        print(f"• Jumlah data lama di Data Warehouse : {jumlah_data_lama:,} baris")
        print(f"• Jumlah data baru ditambahkan       : 0 baris (Tidak ada periode baru)")
        print(f"• Total data di Data Warehouse       : {jumlah_data_lama:,} baris")
        print("=" * 55)
        return

    periode_baru_list = sorted(
        df_baru[["Tahun", "Bulan"]].drop_duplicates().itertuples(index=False, name=None),
        key=lambda x: (int(x[0]), URUTAN_BULAN.index(str(x[1])))
    )
    print(f"Ditemukan {len(periode_baru_list)} periode baru: {periode_baru_list}")

    with engine_target.begin() as conn:
        # 4. Append anggota baru ke Dim_Waktu
        waktu_baru = df_baru[["Tahun", "Bulan"]].drop_duplicates().copy()
        waktu_baru["Bulan_Idx"] = waktu_baru["Bulan"].apply(lambda b: URUTAN_BULAN.index(str(b)))
        waktu_baru = waktu_baru.sort_values(["Tahun", "Bulan_Idx"]).drop(columns=["Bulan_Idx"]).reset_index(drop=True)
        waktu_baru["Bulan"] = waktu_baru["Bulan"].astype(str).str.slice(0, 20)
        next_waktu_id = int(existing_waktu["Waktu_ID"].max()) + 1 if not existing_waktu.empty else 1
        waktu_baru.insert(0, "Waktu_ID", range(next_waktu_id, next_waktu_id + len(waktu_baru)))
        waktu_baru.to_sql("dim_waktu", conn, if_exists="append", index=False)

        # 5. Append anggota baru ke Dim_Negara (jika ada negara tujuan baru)
        negara_tersimpan = set(existing_negara["Nama_Negara"].astype(str))
        negara_baru_list = sorted([str(n)[:100] for n in df_baru["Negara"].unique() if str(n)[:100] not in negara_tersimpan])
        if negara_baru_list:
            next_neg_id = int(existing_negara["Negara_ID"].max()) + 1 if not existing_negara.empty else 1
            df_neg_baru = pd.DataFrame({
                "Negara_ID": range(next_neg_id, next_neg_id + len(negara_baru_list)),
                "Nama_Negara": negara_baru_list
            })
            df_neg_baru.to_sql("dim_negara", conn, if_exists="append", index=False)

        # 6. Append anggota baru ke Dim_Pelabuhan (jika ada pelabuhan muat baru)
        pel_tersimpan = set(existing_pelabuhan["Nama_Pelabuhan"].astype(str))
        pel_baru_list = sorted([str(p)[:100] for p in df_baru["Pelabuhan"].unique() if str(p)[:100] not in pel_tersimpan])
        if pel_baru_list:
            next_pel_id = int(existing_pelabuhan["Pelabuhan_ID"].max()) + 1 if not existing_pelabuhan.empty else 1
            df_pel_baru = pd.DataFrame({
                "Pelabuhan_ID": range(next_pel_id, next_pel_id + len(pel_baru_list)),
                "Nama_Pelabuhan": pel_baru_list
            })
            df_pel_baru.to_sql("dim_pelabuhan", conn, if_exists="append", index=False)

        # 7. Ambil ulang seluruh dimensi untuk pemetaan Foreign Key
        dim_w_all = pd.read_sql('SELECT "Waktu_ID", "Tahun", "Bulan" FROM dim_waktu', conn)
        dim_n_all = pd.read_sql('SELECT "Negara_ID", "Nama_Negara" FROM dim_negara', conn)
        dim_p_all = pd.read_sql('SELECT "Pelabuhan_ID", "Nama_Pelabuhan" FROM dim_pelabuhan', conn)

        df_baru["Bulan"] = df_baru["Bulan"].astype(str).str.slice(0, 20)
        df_baru["Negara"] = df_baru["Negara"].astype(str).str.slice(0, 100)
        df_baru["Pelabuhan"] = df_baru["Pelabuhan"].astype(str).str.slice(0, 100)

        # 8. Pemetaan Foreign Key & Append ke Fact_Ekspor
        fact_baru = (
            df_baru.merge(dim_w_all, on=["Tahun", "Bulan"])
                   .merge(dim_n_all, left_on="Negara", right_on="Nama_Negara")
                   .merge(dim_p_all, left_on="Pelabuhan", right_on="Nama_Pelabuhan")
        )
        fact_baru = fact_baru[["Waktu_ID", "Negara_ID", "Pelabuhan_ID", "Nilai_USD", "Berat_KG"]].copy()
        fact_baru.rename(columns={"Nilai_USD": "Nilai_Ekspor_USD", "Berat_KG": "Berat_Ekspor_KG"}, inplace=True)
        fact_baru.insert(0, "Fakta_ID", range(int(max_fakta_id) + 1, int(max_fakta_id) + 1 + len(fact_baru)))

        fact_baru.to_sql("fact_ekspor", conn, if_exists="append", index=False)

        # 9. Validasi & tampilkan perbandingan jumlah data lama, baru, dan total akhir
        jumlah_data_baru = len(fact_baru)
        total_fakta_sekarang = conn.execute(text('SELECT COUNT(*) FROM fact_ekspor')).scalar()

        print("=" * 55)
        print("RINGKASAN INCREMENTAL LOAD:")
        print(f"• Jumlah data lama di Data Warehouse : {jumlah_data_lama:,} baris")
        print(f"• Jumlah data baru ditambahkan       : {jumlah_data_baru:,} baris")
        print(f"• Total data di Data Warehouse       : {total_fakta_sekarang:,} baris")
        print("=" * 55)


# ============================================================
# 4. EKSEKUSI OTOMATIS (INITIAL ATAU INCREMENTAL)
# ============================================================
def load_ke_database():
    target_url = _bangun_url_dari_secrets_atau_env(
        "postgresql://postgres:muhdaffa24@localhost:5432/db_ekspor_hs15"
    )
    buat_database_jika_belum_ada(target_url=target_url)
    engine_target = create_engine(target_url, pool_pre_ping=True)

    if not cek_tabel_sudah_ada(engine_target):
        initial_load(engine_target)
    else:
        incremental_load(engine_target)


if __name__ == "__main__":
    try:
        load_ke_database()
    except Exception as e:
        print(f"Gagal memproses Data Warehouse PostgreSQL: {e}")
