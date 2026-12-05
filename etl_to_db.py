import pandas as pd
from pathlib import Path

# ============================================================
# 1. EXTRACT: KONFIGURASI FOLDER & KOLOM STANDAR
# ============================================================
FOLDER_DATA = Path(".")

URUTAN_BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]

KOLOM_STANDAR = ["Kode_HS", "Tahun", "Negara", "Pelabuhan", "Bulan", "Nilai_USD", "Berat_KG"]
KOLOM_KUNCI   = ["Kode_HS", "Tahun", "Negara", "Pelabuhan", "Bulan"]


# ============================================================
# 2. TRANSFORM (BAGIAN 1): UNPIVOTING FILE MENTAH BPS (WIDE)
# ============================================================
def ubah_ke_vertikal(file_path, nama_nilai):
    raw = pd.read_excel(file_path, header=None, engine="openpyxl")

    negara = raw.iloc[1, 3:].ffill()
    pelabuhan = raw.iloc[2, 3:].ffill()
    bulan = raw.iloc[3, 3:]
    data_nilai = raw.iloc[5:, 3:].copy()
    tahun = raw.iloc[5:, 1].copy()
    kode_hs = raw.iloc[5:, 0].ffill()

    data_nilai.insert(0, "Tahun", tahun.values)
    data_nilai.insert(0, "Kode_HS", kode_hs.values)

    df_long = data_nilai.melt(
        id_vars=["Kode_HS", "Tahun"],
        var_name="Kolom_Asal",
        value_name=nama_nilai
    )

    header_info = pd.DataFrame({
        "Kolom_Asal": list(range(3, raw.shape[1])),
        "Negara": negara.values,
        "Pelabuhan": pelabuhan.values,
        "Bulan": bulan.values
    })

    df_long = df_long.merge(header_info, on="Kolom_Asal", how="left").drop(columns="Kolom_Asal")

    df_long = df_long[df_long["Kode_HS"] != "Totals"]
    df_long["Tahun"] = pd.to_numeric(df_long["Tahun"], errors="coerce")
    df_long[nama_nilai] = pd.to_numeric(df_long[nama_nilai], errors="coerce")
    df_long = df_long.dropna(subset=[nama_nilai, "Tahun", "Bulan", "Negara", "Pelabuhan"])

    for kolom in ["Kode_HS", "Negara", "Pelabuhan", "Bulan"]:
        df_long[kolom] = df_long[kolom].astype(str).str.strip()

    df_long["Bulan"] = df_long["Bulan"].str.replace(r"^\[\d+\]\s*", "", regex=True).str.strip().str.title()
    df_long = df_long[df_long["Bulan"].isin(URUTAN_BULAN)]

    df_long["Tahun"] = df_long["Tahun"].astype(int)
    return df_long[["Kode_HS", "Tahun", "Negara", "Pelabuhan", "Bulan", nama_nilai]]


# ============================================================
# 3. DETEKSI OTOMATIS FILE MENTAH BPS (exim_*.xlsx)
# ============================================================
def baca_semua_file_exim(folder=FOLDER_DATA):
    file_exim = sorted(
        [f for f in folder.glob("exim_*.xlsx") if not f.name.startswith("~$")],
        key=lambda f: f.stat().st_mtime
    )

    if not file_exim:
        return pd.DataFrame(columns=KOLOM_STANDAR)

    hasil_ekstrak = []
    for f in file_exim:
        df_tmp = ubah_ke_vertikal(f, "Nilai_Sementara")
        periode = tuple(sorted(df_tmp["Tahun"].unique()))
        total_nilai = df_tmp["Nilai_Sementara"].sum()
        hasil_ekstrak.append((f, periode, total_nilai, df_tmp))

    grup_periode = {}
    for item in hasil_ekstrak:
        grup_periode.setdefault(item[1], []).append(item)

    list_usd = []
    list_kg = []

    for periode, grup in grup_periode.items():
        if len(grup) % 2 != 0:
            raise ValueError(
                f"Jumlah file exim_*.xlsx untuk periode {periode} ganjil ({len(grup)} file). "
                "Pastikan setiap unduhan BPS memiliki pasangan lengkap (file USD dan file KG)."
            )

        # Urutkan dari total terbesar (Nilai_USD) ke terkecil (Berat_KG)
        grup_sorted = sorted(grup, key=lambda x: x[2], reverse=True)
        tengah = len(grup_sorted) // 2

        for f, _, _, df_u in grup_sorted[:tengah]:
            list_usd.append(df_u.rename(columns={"Nilai_Sementara": "Nilai_USD"}))
            print(f"[AUTO EXIM - USD] '{f.name}' berhasil dibaca ({len(df_u)} baris).")

        for f, _, _, df_k in grup_sorted[tengah:]:
            list_kg.append(df_k.rename(columns={"Nilai_Sementara": "Berat_KG"}))
            print(f"[AUTO EXIM - KG ] '{f.name}' berhasil dibaca ({len(df_k)} baris).")

    df_usd_all = pd.concat(list_usd, ignore_index=True).drop_duplicates(subset=KOLOM_KUNCI, keep="last")
    df_kg_all  = pd.concat(list_kg, ignore_index=True).drop_duplicates(subset=KOLOM_KUNCI, keep="last")

    df_usd_all = df_usd_all.groupby(KOLOM_KUNCI, as_index=False).agg({"Nilai_USD": "sum"})
    df_kg_all  = df_kg_all.groupby(KOLOM_KUNCI, as_index=False).agg({"Berat_KG": "sum"})

    return pd.merge(df_usd_all, df_kg_all, on=KOLOM_KUNCI, how="outer")


# ============================================================
# 4. DETEKSI OTOMATIS FILE SUDAH VERTIKAL (*.xlsx)
# ============================================================
def baca_semua_file_vertikal(folder=FOLDER_DATA):
    hasil = []
    for f in sorted(folder.glob("*.xlsx"), key=lambda x: x.stat().st_mtime):
        if f.name.startswith("~$") or f.name.startswith("exim_") or f.name == "Data_Ekspor_HS15.xlsx":
            continue

        df = pd.read_excel(f, engine="openpyxl")
        df.columns = [str(c).strip() for c in df.columns]

        if set(KOLOM_STANDAR).issubset(df.columns):
            df = df[KOLOM_STANDAR].copy()
            df = df[df["Kode_HS"] != "Totals"]
            df["Tahun"] = pd.to_numeric(df["Tahun"], errors="coerce")
            df["Nilai_USD"] = pd.to_numeric(df["Nilai_USD"], errors="coerce")
            df["Berat_KG"] = pd.to_numeric(df["Berat_KG"], errors="coerce")
            df = df.dropna(subset=["Tahun", "Bulan", "Negara", "Pelabuhan", "Nilai_USD", "Berat_KG"])
            df["Tahun"] = df["Tahun"].astype(int)

            for kolom in ["Kode_HS", "Negara", "Pelabuhan", "Bulan"]:
                df[kolom] = df[kolom].astype(str).str.strip()

            # Normalisasi penulisan bulan (misal ' juli ', 'JULI' -> 'Juli') & saring bulan valid
            df["Bulan"] = df["Bulan"].str.replace(r"^\[\d+\]\s*", "", regex=True).str.strip().str.title()
            df = df[df["Bulan"].isin(URUTAN_BULAN)]

            hasil.append(df)
            print(f"[AUTO VERTIKAL] '{f.name}' berhasil dibaca ({len(df)} baris).")

    if not hasil:
        return pd.DataFrame(columns=KOLOM_STANDAR)

    return pd.concat(hasil, ignore_index=True)


# ============================================================
# 5. GABUNGKAN SELURUH SUMBER DATA & TAMPILKAN RINGKASAN JUMLAH
# ============================================================
def ekstrak_dan_bersihkan():
    df_exim = baca_semua_file_exim(FOLDER_DATA)
    df_vert = baca_semua_file_vertikal(FOLDER_DATA)

    sumber_valid = [df for df in [df_exim, df_vert] if not df.empty]
    if not sumber_valid:
        raise FileNotFoundError(
            "Tidak ditemukan file data (baik 'exim_*.xlsx' maupun file vertikal berkolom standar) di folder."
        )

    df_gabung = pd.concat(sumber_valid, ignore_index=True)
    jumlah_sebelum_dedup = len(df_gabung)

    df_final = df_gabung.drop_duplicates(subset=KOLOM_KUNCI, keep="last")
    jumlah_duplikat = jumlah_sebelum_dedup - len(df_final)

    df_final = df_final.groupby(KOLOM_KUNCI, as_index=False).agg({
        "Nilai_USD": "sum",
        "Berat_KG": "sum"
    })

    df_final = df_final[df_final["Bulan"].isin(URUTAN_BULAN)].copy()
    df_final["Bulan"] = pd.Categorical(df_final["Bulan"], categories=URUTAN_BULAN, ordered=True)
    df_final = df_final.sort_values(by=["Kode_HS", "Tahun", "Negara", "Pelabuhan", "Bulan"]).reset_index(drop=True)

    print("-" * 55)
    print(f"Jumlah baris dari sumber EXIM (BPS)   : {len(df_exim):,} baris")
    print(f"Jumlah baris dari sumber Vertikal     : {len(df_vert):,} baris")
    if jumlah_duplikat > 0:
        print(f"Baris tumpang tindih (deduplikasi)    : {jumlah_duplikat:,} baris")
    print(f"Total data gabungan bersih            : {len(df_final):,} baris")
    print("-" * 55)
    return df_final


# ============================================================
# 6. PEMBENTUKAN STAR SCHEMA
# ============================================================
def buat_star_schema():
    print("=== [EXTRACT & TRANSFORM] MEMPROSES DATA EKSPOR ===")
    df_final = ekstrak_dan_bersihkan()

    dim_waktu = df_final[['Tahun', 'Bulan']].drop_duplicates().reset_index(drop=True)
    dim_waktu.insert(0, 'Waktu_ID', dim_waktu.index + 1)

    dim_negara = df_final[['Negara']].drop_duplicates().reset_index(drop=True)
    dim_negara.insert(0, 'Negara_ID', dim_negara.index + 1)
    dim_negara.rename(columns={'Negara': 'Nama_Negara'}, inplace=True)

    dim_pelabuhan = df_final[['Pelabuhan']].drop_duplicates().reset_index(drop=True)
    dim_pelabuhan.insert(0, 'Pelabuhan_ID', dim_pelabuhan.index + 1)
    dim_pelabuhan.rename(columns={'Pelabuhan': 'Nama_Pelabuhan'}, inplace=True)

    fact_ekspor = df_final.merge(dim_waktu, on=['Tahun', 'Bulan']) \
                          .merge(dim_negara, left_on='Negara', right_on='Nama_Negara') \
                          .merge(dim_pelabuhan, left_on='Pelabuhan', right_on='Nama_Pelabuhan')

    fact_ekspor = fact_ekspor[['Waktu_ID', 'Negara_ID', 'Pelabuhan_ID', 'Nilai_USD', 'Berat_KG']].copy()
    fact_ekspor.rename(columns={'Nilai_USD': 'Nilai_Ekspor_USD', 'Berat_KG': 'Berat_Ekspor_KG'}, inplace=True)
    fact_ekspor.insert(0, 'Fakta_ID', fact_ekspor.index + 1)

    print(f"Star Schema Berhasil Dibangun! Total Fakta: {len(fact_ekspor):,} baris.")
    return dim_waktu, dim_negara, dim_pelabuhan, fact_ekspor, df_final


if __name__ == "__main__":
    _, _, _, _, df_final = buat_star_schema()
    df_final.to_excel("Data_Ekspor_HS15.xlsx", index=False, engine="openpyxl")
    print("File Data_Ekspor_HS15.xlsx berhasil disimpan!")
