import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import re
import os
from io import BytesIO
from urllib.parse import quote

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="Dashboard Performance Helsa", layout="wide", page_icon="📈")

# --- KONFIGURASI KREDENSIAL LOGIN ---
USER_CREDENTIALS = {
    "admin": "helsa2026","visitor"
    "management": "helsa2026","P4ssword"
}

# --- INISIALISASI SESSION STATE ---
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

# =====================================================================
# --- 1. PROSES PENGECEKAN HALAMAN LOGIN ---
# =====================================================================
if not st.session_state["logged_in"]:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.write("")
        st.write("")
        LOGO_FILE = "Logo_Helsa Hospital_Horizontal.png"
        if os.path.exists(LOGO_FILE):
            st.image(LOGO_FILE, use_container_width=False, width=250)
        
        st.subheader("🔐 Silakan Login Terlebih Dahulu")
        
        username = st.text_input("Username", placeholder="Masukkan username Anda")
        password = st.text_input("Password", type="password", placeholder="Masukkan password Anda")
        
        if st.button("Login", use_container_width=True):
            if username in USER_CREDENTIALS and USER_CREDENTIALS[username] == password:
                st.session_state["logged_in"] = True
                st.success("Login Berhasil! Membuka Dashboard...")
                st.rerun()
            else:
                st.error("❌ Username atau Password salah. Silakan coba lagi.")
    st.stop()

# =====================================================================
# --- 2. JIKA SUDAH LOGIN, TAMPILKAN SELURUH DASHBOARD DI BAWAH INI ---
# =====================================================================

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state["logged_in"] = False
    st.rerun()

if st.sidebar.button("🔄 Refresh Data Sheet", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

LOGO_FILE = "Logo_Helsa Hospital_Horizontal.png"
if os.path.exists(LOGO_FILE):
    st.image(LOGO_FILE, use_container_width=False, width=250)

COLOR_MAP = {
    "Jatirahayu": "#636EFA", 
    "Cikampek": "#EF553B",   
    "Citeureup": "#00CC96",  
    "Ciputat": "#AB63FA",    
    "Bunda Nanda": "#FFA15A",
    "Rawalumbu": "#19D3F3"
}
DEFAULT_COLORS = px.colors.qualitative.Plotly

DAYS_IN_MONTH = {
    'Januari': 31, 'Februari': 28, 'Maret': 31,
    'April': 30, 'Mei': 31, 'Juni': 30,
    'Juli': 31, 'Agustus': 31, 'September': 30,
    'Oktober': 31, 'November': 30, 'Desember': 31
}

SHEET_ID = "1oqXKKPNnlMOSBhkWi9_7Isjo_NYtHE2ytfeO-bSNMxY"

def format_rupiah_human(n):
    prefix = "-" if n < 0 else ""
    val = abs(n)
    if val >= 1_000_000_000:
        return f"{prefix}Rp {val / 1_000_000_000:.2f} Miliar"
    elif val >= 1_000_000:
        return f"{prefix}Rp {val / 1_000_000:.2f} Juta"
    else:
        return f"{prefix}Rp {val:,.0f}"

def clean_to_numeric(value):
    if pd.isna(value) or str(value).strip() == "":
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    val_str = str(value).strip()
    if val_str.startswith('(') and val_str.endswith(')'):
        val_str = '-' + val_str[1:-1]
    
    has_pct = '%' in val_str
    cleaned = re.sub(r'[^0-9\.\-]', '', val_str)
    try:
        num = float(cleaned) if cleaned != "" else 0.0
        return num if not has_pct else num
    except ValueError:
        return 0.0

def get_quarter(bulan):
    q_map = {
        'Januari': 'Q1', 'Februari': 'Q1', 'Maret': 'Q1',
        'April': 'Q2', 'Mei': 'Q2', 'Juni': 'Q2',
        'Juli': 'Q3', 'Agustus': 'Q3', 'September': 'Q3',
        'Oktober': 'Q4', 'November': 'Q4', 'Desember': 'Q4'
    }
    return q_map.get(bulan, 'Unknown')

@st.cache_data(ttl=300)
def load_combined_data():
    sheets_candidates = {
        "2026": ["app_data_2026", "app_data"],
        "2025": ["app_data_2025"]
    }
    combined_list = []
    
    numeric_cols = [
        'Target Revenue (Total)', 'Actual Revenue (Total)',
        'Target Revenue (Rajal Total)', 'Actual Revenue (Rajal Total)',
        'Target Revenue (Rajal JKN)', 'Actual Revenue (Rajal JKN)',
        'Target Revenue (Rajal Non JKN)', 'Actual Revenue (Rajal Non JKN)',
        'Target Revenue (Ranap Total)', 'Actual Revenue (Ranap Total)',
        'Target Revenue (Ranap JKN)', 'Actual Revenue (Ranap JKN)',
        'Target Revenue (Ranap Non JKN)', 'Actual Revenue (Ranap Non JKN)',
        'Target HPP (Total)', 'Actual HPP (Total)',
        'Target OPEX', 'Actual OPEX',
        'Target EBITDA', 'Actual EBITDA',
        'Target EBITDA Margin (%)', 'Actual EBITDA Margin (%)',
        'Achievement Revenue (%)', 'Achievement EBITDA (%)',
        'Gap Revenue (Rp)', 'Gap EBITDA (Rp)',
        'Aktual Kunjungan (Rajal JKN)', 'Aktual Kunjungan (Rajal Non JKN)',
        'Aktual Kunjungan (Ranap JKN)', 'Aktual Kunjungan (Ranap Non JKN)',
        'Target Kunjungan (Rajal JKN)', 'Target Kunjungan (Rajal Non JKN)',
        'Target Kunjungan (Ranap JKN)', 'Target Kunjungan (Ranap Non JKN)',
        'Aktual Kunjungan (IGD JKN)', 'Aktual Kunjungan (IGD Non JKN)',
        'Conversion Rate IGD ke Ranap',
        'Trajectory Revenue', 'Trajectory EBITDA',
        'Pintu Poli', 'Bed', 'Jumlah Bed', 'Kapasitas Bed', 'Bed Terpasang', 'Jumlah TT',
        'BOR', 'BOR (%)', 'Aktual BOR'
    ]

    for year, sheet_names in sheets_candidates.items():
        for s_name in sheet_names:
            try:
                url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={quote(s_name)}"
                df_tmp = pd.read_csv(url, dtype=str)
                df_tmp.columns = [str(col).strip() for col in df_tmp.columns]
                
                if 'Cabang' not in df_tmp.columns or 'Bulan' not in df_tmp.columns:
                    continue

                df_tmp = df_tmp[df_tmp['Cabang'].notna() & (df_tmp['Cabang'].str.strip() != '')].copy()
                df_tmp['Cabang'] = df_tmp['Cabang'].str.strip()
                df_tmp['Bulan'] = df_tmp['Bulan'].str.strip()

                for col in df_tmp.columns:
                    if any(k in col.lower() for k in ['trajectory', 'bed', ' tt', 'tempat tidur', 'bor', 'margin', 'gap']) and col not in numeric_cols:
                        numeric_cols.append(col)
                
                df_tmp['Tahun'] = year
                df_tmp['Kuartal'] = df_tmp['Bulan'].apply(get_quarter)
                
                for col in numeric_cols:
                    if col in df_tmp.columns:
                        df_tmp[col] = df_tmp[col].apply(clean_to_numeric)
                        df_tmp[col] = pd.to_numeric(df_tmp[col], errors='coerce').fillna(0.0)
                    else:
                        df_tmp[col] = 0.0
                
                combined_list.append(df_tmp)
                break
            except Exception:
                continue

    return pd.concat(combined_list, ignore_index=True) if combined_list else pd.DataFrame()

@st.cache_data(ttl=300)
def load_weekly_review_log():
    try:
        url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={quote('weekly_review_log')}"
        df_raw = pd.read_csv(url, dtype=str, header=None)
        if df_raw.empty:
            return pd.DataFrame()

        # Cari baris header secara fleksibel (case-insensitive)
        header_idx = None
        for idx, row in df_raw.iterrows():
            row_vals_lower = [str(v).strip().lower() for v in row.values if pd.notna(v) and str(v).strip() != '']
            if any('cabang' in v for v in row_vals_lower) and (
                any('week' in v for v in row_vals_lower) or any('deviation' in v for v in row_vals_lower) or any('bukti' in v for v in row_vals_lower)
            ):
                header_idx = idx
                break

        # Fallback: jika tidak ketemu baris header khusus, pakai baris pertama yang punya >= 3 kolom terisi
        if header_idx is None:
            for idx, row in df_raw.iterrows():
                non_empty = [str(v).strip() for v in row.values if pd.notna(v) and str(v).strip() != '']
                if len(non_empty) >= 3:
                    header_idx = idx
                    break

        if header_idx is None:
            return pd.DataFrame()

        raw_headers = [str(c).strip() if pd.notna(c) and str(c).strip() != '' else f"Col_{i}" for i, c in enumerate(df_raw.iloc[header_idx])]
        df_log = df_raw.iloc[header_idx + 1:].copy()
        df_log.columns = raw_headers

        # Hapus baris yang seluruh selnya kosong atau hanya duplikat header/banner
        df_log = df_log.dropna(how='all').copy()
        for col in df_log.columns:
            df_log[col] = df_log[col].fillna('').astype(str).str.strip()

        # Buang baris yang benar-benar kosong di semua kolom
        df_log = df_log[df_log.apply(lambda r: any(val != '' for val in r.values), axis=1)].copy()

        # Normalisasi nama kolom standar jika mirip
        rename_map = {}
        for col in df_log.columns:
            cl = col.lower()
            if 'week' in cl and 'code' in cl:
                rename_map[col] = 'Week Code'
            elif 'tanggal' in cl and 'review' in cl:
                rename_map[col] = 'Tanggal Review'
            elif cl == 'bulan':
                rename_map[col] = 'Bulan'
            elif cl == 'cabang':
                rename_map[col] = 'Cabang'
            elif 'deviation' in cl:
                rename_map[col] = 'Top Deviation Metric'
            elif 'bukti' in cl:
                rename_map[col] = 'Bukti (Data Internal & Eksternal)'
            elif 'insight' in cl:
                rename_map[col] = 'Insight (Akar Masalah & Pola Pasar)'
            elif 'dampak' in cl:
                rename_map[col] = 'Dampak Bisnis (Revenue / EBITDA Margin)'
            elif 'rekomendasi' in cl or 'action plan' in cl:
                rename_map[col] = 'Rekomendasi & Action Plan BOD RS'
            elif 'eskalasi' in cl:
                rename_map[col] = 'Eskalasi ke HMD / MD Hospital'
            elif cl == 'pic':
                rename_map[col] = 'PIC'
            elif 'due' in cl:
                rename_map[col] = 'Due Date'
            elif cl == 'status':
                rename_map[col] = 'Status'

        df_log.rename(columns=rename_map, inplace=True)
        return df_log.replace('', '-')
    except Exception:
        return pd.DataFrame()
        
def to_excel(df):
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Performance_Data')
    return output.getvalue()

try:
    df_all = load_combined_data()
    df_weekly_log = load_weekly_review_log()
    
    quarter_order = ['Q1', 'Q2', 'Q3', 'Q4']
    month_order = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 
                   'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']

    st.sidebar.header("⚙️ Filter Panel")
    if not df_all.empty:
        list_tahun = sorted(df_all['Tahun'].unique(), reverse=True)
        selected_tahun = st.sidebar.multiselect("Pilih Tahun Analisis", list_tahun, default=list_tahun)
        
        list_cabang = sorted(df_all['Cabang'].unique())
        selected_cabang = st.sidebar.multiselect("Pilih Cabang", list_cabang, default=list_cabang)
        
        available_months = [m for m in month_order if m in df_all['Bulan'].unique()]
        selected_bulan = st.sidebar.multiselect("Pilih Bulan", available_months, default=available_months)

        # 1. FILTER LAYANAN
        st.sidebar.markdown("---")
        st.sidebar.subheader("🏥 Dimensi Pelayanan")
        layanan_opsi = ["Total", "Rawat Jalan (Rajal)", "Rawat Inap (Ranap)"]
        selected_layanan = st.sidebar.radio("Pilih Tipe Pelayanan", layanan_opsi, index=0)

        # 2. FILTER SEGMEN PASIEN
        st.sidebar.subheader("💳 Segmen Pasien")
        segmen_opsi = ["Total Pasien", "JKN", "Non JKN"]
        selected_segmen = st.sidebar.selectbox("Pilih Segmen Penjamin", segmen_opsi, index=0)

        # --- MAPPING VARIABEL FILTER ---
        if selected_layanan == "Rawat Jalan (Rajal)":
            jkn_rev_source = "Actual Revenue (Rajal JKN)"
            non_jkn_rev_source = "Actual Revenue (Rajal Non JKN)"
            jkn_kunj_cols = ['Aktual Kunjungan (Rajal JKN)']
            non_jkn_kunj_cols = ['Aktual Kunjungan (Rajal Non JKN)']
            
            if selected_segmen == "JKN":
                target_rev_column = "Target Revenue (Rajal JKN)"
                actual_rev_column = "Actual Revenue (Rajal JKN)"
                kunjungan_columns = jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Rajal JKN)']
            elif selected_segmen == "Non JKN":
                target_rev_column = "Target Revenue (Rajal Non JKN)"
                actual_rev_column = "Actual Revenue (Rajal Non JKN)"
                kunjungan_columns = non_jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Rajal Non JKN)']
            else:
                target_rev_column = "Target Revenue (Rajal Total)"
                actual_rev_column = "Actual Revenue (Rajal Total)"
                kunjungan_columns = jkn_kunj_cols + non_jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Rajal JKN)', 'Target Kunjungan (Rajal Non JKN)']
        
        elif selected_layanan == "Rawat Inap (Ranap)":
            jkn_rev_source = "Actual Revenue (Ranap JKN)"
            non_jkn_rev_source = "Actual Revenue (Ranap Non JKN)"
            jkn_kunj_cols = ['Aktual Kunjungan (Ranap JKN)']
            non_jkn_kunj_cols = ['Aktual Kunjungan (Ranap Non JKN)']
            
            if selected_segmen == "JKN":
                target_rev_column = "Target Revenue (Ranap JKN)"
                actual_rev_column = "Actual Revenue (Ranap JKN)"
                kunjungan_columns = jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Ranap JKN)']
            elif selected_segmen == "Non JKN":
                target_rev_column = "Target Revenue (Ranap Non JKN)"
                actual_rev_column = "Actual Revenue (Ranap Non JKN)"
                kunjungan_columns = non_jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Ranap Non JKN)']
            else:
                target_rev_column = "Target Revenue (Ranap Total)"
                actual_rev_column = "Actual Revenue (Ranap Total)"
                kunjungan_columns = jkn_kunj_cols + non_jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Ranap JKN)', 'Target Kunjungan (Ranap Non JKN)']
        
        else:  # TOTAL
            jkn_rev_source = ["Actual Revenue (Rajal JKN)", "Actual Revenue (Ranap JKN)"]
            non_jkn_rev_source = ["Actual Revenue (Rajal Non JKN)", "Actual Revenue (Ranap Non JKN)"]
            jkn_kunj_cols = ['Aktual Kunjungan (Rajal JKN)', 'Aktual Kunjungan (Ranap JKN)']
            non_jkn_kunj_cols = ['Aktual Kunjungan (Rajal Non JKN)', 'Aktual Kunjungan (Ranap Non JKN)']
            
            if selected_segmen == "JKN":
                target_rev_column = ["Target Revenue (Rajal JKN)", "Target Revenue (Ranap JKN)"]
                actual_rev_column = ["Actual Revenue (Rajal JKN)", "Actual Revenue (Ranap JKN)"]
                kunjungan_columns = jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Rajal JKN)', 'Target Kunjungan (Ranap JKN)']
            elif selected_segmen == "Non JKN":
                target_rev_column = ["Target Revenue (Rajal Non JKN)", "Target Revenue (Ranap Non JKN)"]
                actual_rev_column = ["Actual Revenue (Rajal Non JKN)", "Actual Revenue (Ranap Non JKN)"]
                kunjungan_columns = non_jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Rajal Non JKN)', 'Target Kunjungan (Ranap Non JKN)']
            else:
                target_rev_column = "Target Revenue (Total)"
                actual_rev_column = "Actual Revenue (Total)"
                kunjungan_columns = jkn_kunj_cols + non_jkn_kunj_cols
                target_kunj_cols = ['Target Kunjungan (Rajal JKN)', 'Target Kunjungan (Rajal Non JKN)', 'Target Kunjungan (Ranap JKN)', 'Target Kunjungan (Ranap Non JKN)']

        segmen_suffix = f" - {selected_segmen}" if selected_segmen != "Total Pasien" else ""
        layanan_suffix = f" ({selected_layanan})" if selected_layanan != "Total" else ""
        title_addon = f"{layanan_suffix}{segmen_suffix}"

        df_filtered = df_all[
            (df_all['Tahun'].isin(selected_tahun)) & 
            (df_all['Cabang'].isin(selected_cabang)) & 
            (df_all['Bulan'].isin(selected_bulan))
        ].copy()

        df_2026 = df_all[(df_all['Tahun'] == '2026') & (df_all['Cabang'].isin(selected_cabang)) & (df_all['Bulan'].isin(selected_bulan))].copy()

        # =====================================================================
        # --- PROSES UTAMA KALKULASI LOGIKA BARIS ---
        # =====================================================================
        def apply_row_logic(df_target):
            if df_target.empty:
                return df_target
            
            if isinstance(actual_rev_column, list):
                df_target['Calculated_Actual_Revenue'] = df_target[actual_rev_column].sum(axis=1)
            else:
                df_target['Calculated_Actual_Revenue'] = df_target[actual_rev_column]

            if isinstance(target_rev_column, list):
                df_target['Target_Rev_Sum_Row'] = df_target[target_rev_column].sum(axis=1)
            else:
                df_target['Target_Rev_Sum_Row'] = df_target[target_rev_column]

            traj_rev_cols = [c for c in df_target.columns if 'trajectory' in c.lower() and ('revenue' in c.lower() or 'rev' in c.lower())]
            if not traj_rev_cols:
                traj_rev_cols = [c for c in ['Trajectory', 'Trajectory Revenue', 'Target Trajectory', 'Trajectory (Total)'] if c in df_target.columns]
            df_target['Calculated_Trajectory_Revenue'] = df_target[traj_rev_cols].sum(axis=1) if traj_rev_cols else 0.0

            traj_ebit_cols = [c for c in df_target.columns if 'trajectory' in c.lower() and 'ebitda' in c.lower()]
            df_target['Calculated_Trajectory_EBITDA'] = df_target[traj_ebit_cols].sum(axis=1) if traj_ebit_cols else 0.0

            def sum_cols_safe(df_obj, cols):
                if isinstance(cols, list): return df_obj[cols].sum(axis=1)
                return df_obj[cols]
                
            df_target['Calculated_JKN_Revenue'] = sum_cols_safe(df_target, jkn_rev_source)
            df_target['Calculated_Non_JKN_Revenue'] = sum_cols_safe(df_target, non_jkn_rev_source)
            
            df_target['Total_Kunjungan_Row'] = df_target[kunjungan_columns].sum(axis=1)
            df_target['Total_Target_Kunjungan_Row'] = df_target[[c for c in target_kunj_cols if c in df_target.columns]].sum(axis=1)
            
            # Perhitungan EBITDA Margin & Target EBITDA Margin (Selaras Revisi 6)
            df_target['EBITDA Margin %'] = (df_target['Actual EBITDA'] / df_target['Calculated_Actual_Revenue'] * 100).replace([float('inf'), -float('inf')], 0).fillna(0)
            df_target['Target EBITDA Margin %'] = (df_target['Target EBITDA'] / df_target['Target_Rev_Sum_Row'] * 100).replace([float('inf'), -float('inf')], 0).fillna(0)
            df_target['Gap Revenue Row'] = df_target['Calculated_Actual_Revenue'] - df_target['Target_Rev_Sum_Row']
            df_target['Gap EBITDA Row'] = df_target['Actual EBITDA'] - df_target['Target EBITDA']
            
            # Kolom khusus breakdown Rajal & Ranap
            df_target['Aktual_Kunjungan_Rajal_Total'] = df_target[['Aktual Kunjungan (Rajal JKN)', 'Aktual Kunjungan (Rajal Non JKN)']].sum(axis=1)
            df_target['Target_Kunjungan_Rajal_Total'] = df_target[['Target Kunjungan (Rajal JKN)', 'Target Kunjungan (Rajal Non JKN)']].sum(axis=1)
            df_target['Aktual_Kunjungan_Ranap_Total'] = df_target[['Aktual Kunjungan (Ranap JKN)', 'Aktual Kunjungan (Ranap Non JKN)']].sum(axis=1)
            df_target['Target_Kunjungan_Ranap_Total'] = df_target[['Target Kunjungan (Ranap JKN)', 'Target Kunjungan (Ranap Non JKN)']].sum(axis=1)
            
            # Kolom deteksi kapasitas Bed
            bed_col_candidates = [c for c in df_target.columns if any(k in c.lower() for k in ['bed', 'tt', 'tempat tidur'])]
            df_target['Kapasitas_Bed_Row'] = df_target[bed_col_candidates].max(axis=1) if bed_col_candidates else 0.0

            # Pendapatan Ranap Total
            df_target['Actual_Revenue_Ranap_Total_Row'] = df_target['Actual Revenue (Ranap Total)']

            # Deteksi langsung kolom BOR dari database
            bor_col_candidates = [c for c in df_target.columns if c.strip().lower() in ['bor', 'bor (%)', 'aktual bor']]
            if not bor_col_candidates:
                bor_col_candidates = [c for c in df_target.columns if 'bor' in c.lower()]

            if bor_col_candidates:
                raw_bor = df_target[bor_col_candidates[0]]
                df_target['BOR_Decimal_Row'] = raw_bor.apply(lambda v: v / 100.0 if v > 1.0 else v)
                df_target['BOR_Percent_Row'] = raw_bor.apply(lambda v: v if v > 1.0 else v * 100.0)
            else:
                df_target['Days_In_Month_Calc'] = df_target['Bulan'].apply(lambda b: DAYS_IN_MONTH.get(b, 30))
                bed_days = df_target['Kapasitas_Bed_Row'] * df_target['Days_In_Month_Calc']
                df_target['BOR_Decimal_Row'] = (df_target['Aktual_Kunjungan_Ranap_Total'] / bed_days).fillna(0.0)
                df_target['BOR_Percent_Row'] = df_target['BOR_Decimal_Row'] * 100.0

            def process_single_row(row):
                if row['Total_Kunjungan_Row'] == 0:
                    return 0.0
                arpp_act = row['Calculated_Actual_Revenue'] / row['Total_Kunjungan_Row']
                if row['Total_Target_Kunjungan_Row'] > 0:
                    arpp_tar = row['Target_Rev_Sum_Row'] / row['Total_Target_Kunjungan_Row']
                else:
                    arpp_tar = arpp_act
                    
                if arpp_act < arpp_tar:
                    return row['Total_Kunjungan_Row'] * arpp_tar
                else:
                    return row['Calculated_Actual_Revenue']

            df_target['Pendapatan_Potensial_Row'] = df_target.apply(process_single_row, axis=1)
            return df_target

        df_filtered = apply_row_logic(df_filtered)
        if not df_2026.empty:
            df_2026 = apply_row_logic(df_2026)

        st.title(f"🏥 Performance & CSBD Governance Dashboard Helsa Group{title_addon}")
        st.caption("Direktorat CSBD — Market Research & Analysis | Baseline Kinerja, Weekly Review & Executive Scorecard (Revisi 6)")

        # =====================================================================
        # --- TABS UTAMA DASHBOARD ---
        # =====================================================================
        tab_perf, tab_weekly, tab_scorecard = st.tabs([
            "📊 Performance Analytics (2025–2026)",
            "📋 Weekly Review Log & Action Tracker",
            "🎯 Executive One-Pager Scorecard (MD Hospital)"
        ])

        # =====================================================================
        # TAB 1: PERFORMANCE ANALYTICS
        # =====================================================================
        with tab_perf:
            if not df_filtered.empty:
                # --- ROW 1: KPI CARDS ---
                if not df_2026.empty:
                    rev_act_26 = df_2026['Calculated_Actual_Revenue'].sum()
                    rev_tar_26 = df_2026['Target_Rev_Sum_Row'].sum()
                    gap_rev_26 = rev_act_26 - rev_tar_26
                    traj_rev_26 = df_2026['Calculated_Trajectory_Revenue'].sum()
                    traj_ebit_26 = df_2026['Calculated_Trajectory_EBITDA'].sum()
                        
                    ach_rev = (rev_act_26 / rev_tar_26 * 100) if rev_tar_26 > 0 else 0
                    ach_traj_rev = (rev_act_26 / traj_rev_26 * 100) if traj_rev_26 > 0 else 0
                    
                    ebit_act_26 = df_2026['Actual EBITDA'].sum()
                    ebit_tar_26 = df_2026['Target EBITDA'].sum()
                    gap_ebit_26 = ebit_act_26 - ebit_tar_26
                    ach_ebit = (ebit_act_26 / ebit_tar_26 * 100) if ebit_tar_26 != 0 else 0
                    ach_traj_ebit = (ebit_act_26 / traj_ebit_26 * 100) if traj_ebit_26 > 0 else 0
                    
                    ebitda_margin_act_26 = (ebit_act_26 / rev_act_26 * 100) if rev_act_26 > 0 else 0
                    ebitda_margin_tar_26 = (ebit_tar_26 / rev_tar_26 * 100) if rev_tar_26 > 0 else 0
                    margin_diff_pp = ebitda_margin_act_26 - ebitda_margin_tar_26

                    total_kunjungan_26 = df_2026['Total_Kunjungan_Row'].sum()
                    rev_potensial_26 = df_2026['Pendapatan_Potensial_Row'].sum()
                    loss_revenue = max(0.0, rev_potensial_26 - rev_act_26)
                    arpp_aktual_26 = (rev_act_26 / total_kunjungan_26) if total_kunjungan_26 > 0 else 0

                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.subheader("Revenue 2026")
                        st.write(f"### {format_rupiah_human(rev_act_26)}")
                        st.caption(f"Target: {format_rupiah_human(rev_tar_26)} | Gap: {format_rupiah_human(gap_rev_26)}")
                        st.write(f":green[{ach_rev:.1f}% vs Target]" if ach_rev >= 100 else f":orange[{ach_rev:.1f}% vs Target]")
                        if traj_rev_26 > 0:
                            st.caption(f"📈 IPO Traj: :blue[{ach_traj_rev:.1f}%] ({format_rupiah_human(traj_rev_26)})")
                    with col2:
                        st.subheader("Total EBITDA & Margin")
                        st.write(f"### {format_rupiah_human(ebit_act_26)} ({ebitda_margin_act_26:.1f}%)")
                        st.caption(f"Target: {format_rupiah_human(ebit_tar_26)} (Target Margin: {ebitda_margin_tar_26:.1f}%)")
                        margin_badge = f":green[+{margin_diff_pp:.1f} pp]" if margin_diff_pp >= 0 else f":red[{margin_diff_pp:.1f} pp]"
                        st.write(f"{':green' if ach_ebit >= 100 else ':orange'}[{ach_ebit:.1f}% vs Target] | Margin: {margin_badge}")
                        if traj_ebit_26 > 0:
                            st.caption(f"📈 IPO Traj: :blue[{ach_traj_ebit:.1f}%] ({format_rupiah_human(traj_ebit_26)})")
                    with col3:
                        st.subheader("ARPP Aktual 2026")
                        st.write(f"### Rp {arpp_aktual_26:,.0f}")
                        st.caption("Rata-rata pendapatan per satu kunjungan pasien")
                        st.write(f"Vol: {total_kunjungan_26:,.0f} Kunjungan Pasien")
                    with col4:
                        st.subheader(
                            "Pendapatan Potensial", 
                            help="Estimasi total pendapatan yang seharusnya diperoleh dari volume kunjungan pasien saat ini jika nilai transaksi rata-rata (ARPP) minimal memenuhi Target ARPP."
                        )
                        st.write(f"### {format_rupiah_human(rev_potensial_26)}")
                        if loss_revenue > 0:
                            st.write(f":orange[⚠️ Potential Loss: {format_rupiah_human(loss_revenue)}]")
                        else:
                            st.write(":green[✅ Target ARPP Terpenuhi]")

                    st.markdown("---")

                # --- PERBANDINGAN EBITDA MARGIN PER CABANG (BARU REVISI 6) ---
                if not df_2026.empty:
                    st.subheader("💹 Perbandingan Actual vs Target EBITDA Margin (%) per Cabang (2026)")
                    df_margin_rs = df_2026.groupby('Cabang')[['Calculated_Actual_Revenue', 'Target_Rev_Sum_Row', 'Actual EBITDA', 'Target EBITDA']].sum().reset_index()
                    df_margin_rs['Actual Margin (%)'] = (df_margin_rs['Actual EBITDA'] / df_margin_rs['Calculated_Actual_Revenue'] * 100).fillna(0)
                    df_margin_rs['Target Margin (%)'] = (df_margin_rs['Target EBITDA'] / df_margin_rs['Target_Rev_Sum_Row'] * 100).fillna(0)

                    fig_margin_rs = go.Figure()
                    fig_margin_rs.add_trace(go.Bar(
                        x=df_margin_rs['Cabang'], y=df_margin_rs['Target Margin (%)'],
                        name="Target EBITDA Margin (%)", marker_color="#BDC3C7"
                    ))
                    fig_margin_rs.add_trace(go.Bar(
                        x=df_margin_rs['Cabang'], y=df_margin_rs['Actual Margin (%)'],
                        name="Actual EBITDA Margin (%)", marker_color="#16A085"
                    ))
                    fig_margin_rs.update_layout(
                        barmode='group', template='plotly_white', yaxis_ticksuffix='%',
                        hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                    )
                    fig_margin_rs.update_traces(hovertemplate='<b>RS:</b> %{x}<br><b>%{trace.name}:</b> %{y:.1f}%')
                    st.plotly_chart(fig_margin_rs, use_container_width=True)
                    st.markdown("---")

                # --- ROW: INPATIENT PERFORMANCE (ARPOB DENGAN BOR DARI DATABASE) ---
                if not df_2026.empty:
                    st.subheader(
                        "🛏️ Inpatient Performance Metrics: ARPOB & ARPD 2026",
                        help="ARPOB = Actual Revenue (Ranap Total) / (BOR x Jumlah Bed x Periode).\nData BOR diambil langsung dari kolom BOR di database."
                    )

                    hari_rawat_26 = df_2026['Aktual_Kunjungan_Ranap_Total'].sum()
                    rev_ranap_total_26 = df_2026['Actual_Revenue_Ranap_Total_Row'].sum()

                    df_sorted_m = df_2026.copy()
                    df_sorted_m['Bulan_Idx'] = df_sorted_m['Bulan'].apply(lambda x: month_order.index(x) if x in month_order else -1)
                    latest_bed_per_rs = df_sorted_m.sort_values('Bulan_Idx').groupby('Cabang')['Kapasitas_Bed_Row'].last()
                    total_bed_terakhir_26 = latest_bed_per_rs.sum()

                    total_days_period = sum([DAYS_IN_MONTH.get(m, 30) for m in selected_bulan])
                    total_bed_days = total_bed_terakhir_26 * total_days_period

                    df_2026['Bed_Days_Single'] = df_2026['Kapasitas_Bed_Row'] * df_2026['Bulan'].apply(lambda b: DAYS_IN_MONTH.get(b, 30))
                    sum_bed_days_all = df_2026['Bed_Days_Single'].sum()
                    if sum_bed_days_all > 0:
                        bor_decimal_weighted = (df_2026['BOR_Decimal_Row'] * df_2026['Bed_Days_Single']).sum() / sum_bed_days_all
                    else:
                        bor_decimal_weighted = df_2026['BOR_Decimal_Row'].mean()
                    
                    bor_pct_weighted = bor_decimal_weighted * 100.0
                    pembagi_arpob = bor_decimal_weighted * total_bed_terakhir_26 * total_days_period
                    arpob_26 = (rev_ranap_total_26 / pembagi_arpob) if pembagi_arpob > 0 else 0.0
                    arpd_26 = (rev_ranap_total_26 / total_bed_days) if total_bed_days > 0 else 0.0

                    c_arp1, c_arp2, c_arp3, c_arp4 = st.columns(4)
                    with c_arp1:
                        st.metric(label="ARPOB (Per Occupied Bed)", value=f"Rp {arpob_26:,.0f}")
                        st.caption(f"Actual Revenue Ranap Total: {format_rupiah_human(rev_ranap_total_26)}")
                    with c_arp2:
                        st.metric(label="ARPD (Per Available Bed)", value=f"Rp {arpd_26:,.0f}")
                        st.caption(f"Hari Rawat (HP): {hari_rawat_26:,.0f} Hari")
                    with c_arp3:
                        st.metric(label="Bed Terpasang (Periode Terakhir)", value=f"{total_bed_terakhir_26:,.0f} Tempat Tidur")
                        st.caption(f"Durasi Periode: {total_days_period} Hari Kalender")
                    with c_arp4:
                        st.metric(label="Bed Occupancy Rate (BOR)", value=f"{bor_pct_weighted:.1f}%")
                        st.caption(f"BOR Desimal: {bor_decimal_weighted:.4f}")

                    df_arp_rs_list = []
                    for rs_name in df_2026['Cabang'].unique():
                        df_sub_rs = df_2026[df_2026['Cabang'] == rs_name]
                        rs_rev_ranap = df_sub_rs['Actual_Revenue_Ranap_Total_Row'].sum()
                        rs_hp = df_sub_rs['Aktual_Kunjungan_Ranap_Total'].sum()
                        rs_bed_latest = latest_bed_per_rs.get(rs_name, 0.0)
                        rs_bed_days = rs_bed_latest * total_days_period
                        
                        rs_sub_bd = df_sub_rs['Bed_Days_Single'].sum()
                        if rs_sub_bd > 0:
                            rs_bor_dec = (df_sub_rs['BOR_Decimal_Row'] * df_sub_rs['Bed_Days_Single']).sum() / rs_sub_bd
                        else:
                            rs_bor_dec = df_sub_rs['BOR_Decimal_Row'].mean()

                        rs_pembagi_arpob = rs_bor_dec * rs_bed_latest * total_days_period
                        rs_arpob = (rs_rev_ranap / rs_pembagi_arpob) if rs_pembagi_arpob > 0 else 0.0
                        rs_arpd = (rs_rev_ranap / rs_bed_days) if rs_bed_days > 0 else 0.0
                        
                        df_arp_rs_list.append({
                            'Cabang': rs_name,
                            'ARPOB': rs_arpob,
                            'ARPD': rs_arpd
                        })

                    df_arp_rs = pd.DataFrame(df_arp_rs_list)
                    if not df_arp_rs.empty:
                        fig_arp_rs = go.Figure()
                        fig_arp_rs.add_trace(go.Bar(x=df_arp_rs['Cabang'], y=df_arp_rs['ARPOB'], name="ARPOB (Rp / Occupied Bed)", marker_color="#00CC96"))
                        fig_arp_rs.add_trace(go.Bar(x=df_arp_rs['Cabang'], y=df_arp_rs['ARPD'], name="ARPD (Rp / Available Bed)", marker_color="#FFA15A"))
                        fig_arp_rs.update_layout(barmode='group', template='plotly_white', yaxis_tickformat=',.0f', hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                        fig_arp_rs.update_traces(hovertemplate='<b>RS:</b> %{x}<br><b>%{trace.name}:</b> Rp %{y:,.0f}')
                        st.plotly_chart(fig_arp_rs, use_container_width=True)

                    st.markdown("---")

                # --- SEKSI: ACTUAL VS TRAJECTORY IPO ---
                if not df_2026.empty and (df_2026['Calculated_Trajectory_Revenue'].sum() > 0 or df_2026['Calculated_Trajectory_EBITDA'].sum() > 0):
                    st.subheader("🚀 Strategic IPO Readiness: Actual vs Trajectory 2026")
                    col_traj1, col_traj2 = st.columns(2)
                    
                    with col_traj1:
                        st.markdown("<h5 style='text-align: center; color:#2c3e50;'>Tren Bulanan: Actual vs Trajectory IPO</h5>", unsafe_allow_html=True)
                        df_m_traj = df_2026.groupby('Bulan')[['Calculated_Actual_Revenue', 'Calculated_Trajectory_Revenue', 'Actual EBITDA', 'Calculated_Trajectory_EBITDA']].sum().reindex(month_order).dropna(how='all').reset_index()
                        
                        fig_traj_m = go.Figure()
                        fig_traj_m.add_trace(go.Bar(x=df_m_traj['Bulan'], y=df_m_traj['Calculated_Actual_Revenue'], name="Actual Revenue", marker_color="#2E86C1", offsetgroup="Rev"))
                        fig_traj_m.add_trace(go.Scatter(x=df_m_traj['Bulan'], y=df_m_traj['Calculated_Trajectory_Revenue'], name="Trajectory Revenue", mode='lines+markers', line=dict(color="#E74C3C", width=3, dash='dash')))
                        fig_traj_m.add_trace(go.Bar(x=df_m_traj['Bulan'], y=df_m_traj['Actual EBITDA'], name="Actual EBITDA", marker_color="#F39C12", offsetgroup="Ebit"))
                        fig_traj_m.add_trace(go.Scatter(x=df_m_traj['Bulan'], y=df_m_traj['Calculated_Trajectory_EBITDA'], name="Trajectory EBITDA", mode='lines+markers', line=dict(color="#8E44AD", width=3, dash='dot')))
                        fig_traj_m.update_layout(yaxis_tickformat=',.0f', template="plotly_white", barmode='group', hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                        st.plotly_chart(fig_traj_m, use_container_width=True)

                    with col_traj2:
                        st.markdown("<h5 style='text-align: center; color:#2c3e50;'>Kesiapan IPO per Cabang RS (Actual vs Trajectory)</h5>", unsafe_allow_html=True)
                        df_rs_traj = df_2026.groupby('Cabang')[['Calculated_Actual_Revenue', 'Calculated_Trajectory_Revenue', 'Actual EBITDA', 'Calculated_Trajectory_EBITDA']].sum().reset_index()
                        
                        fig_traj_rs = go.Figure()
                        fig_traj_rs.add_trace(go.Bar(x=df_rs_traj['Cabang'], y=df_rs_traj['Calculated_Actual_Revenue'], name="Actual Revenue", marker_color="#2E86C1", offsetgroup="Rev"))
                        fig_traj_rs.add_trace(go.Scatter(x=df_rs_traj['Cabang'], y=df_rs_traj['Calculated_Trajectory_Revenue'], name="Trajectory Revenue", mode='lines+markers', line=dict(color="#E74C3C", width=3, dash='dash')))
                        fig_traj_rs.add_trace(go.Bar(x=df_rs_traj['Cabang'], y=df_rs_traj['Actual EBITDA'], name="Actual EBITDA", marker_color="#F39C12", offsetgroup="Ebit"))
                        fig_traj_rs.add_trace(go.Scatter(x=df_rs_traj['Cabang'], y=df_rs_traj['Calculated_Trajectory_EBITDA'], name="Trajectory EBITDA", mode='lines+markers', line=dict(color="#8E44AD", width=3, dash='dot')))
                        fig_traj_rs.update_layout(yaxis_tickformat=',.0f', template="plotly_white", barmode='group', hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                        st.plotly_chart(fig_traj_rs, use_container_width=True)

                    st.markdown("---")

                # --- ROW 2: TREN YOY GRAPH ---
                st.subheader("📊 Analisis Tren & Growth YoY per Kuartal")
                df_q_yoy = df_filtered.groupby(['Kuartal', 'Tahun'])[['Calculated_Actual_Revenue', 'Actual EBITDA']].sum().reset_index()
                df_q_yoy['Kuartal'] = pd.Categorical(df_q_yoy['Kuartal'], categories=quarter_order, ordered=True)
                df_q_yoy = df_q_yoy.sort_values(['Kuartal', 'Tahun'])
                
                fig_q_comb = go.Figure()
                for yr, color in zip(["2025", "2026"], ["#AED6F1", "#2E86C1"]):
                    if yr in selected_tahun:
                        yr_data = df_q_yoy[df_q_yoy['Tahun'] == yr]
                        fig_q_comb.add_trace(go.Bar(x=yr_data['Kuartal'], y=yr_data['Calculated_Actual_Revenue'], name=f"Rev {yr}", marker_color=color, offsetgroup=yr))
                
                for yr, color, dash in zip(["2025", "2026"], ["#FAD7A0", "#D35400"], ["dash", "solid"]):
                    if yr in selected_tahun:
                        yr_data = df_q_yoy[df_q_yoy['Tahun'] == yr]
                        fig_q_comb.add_trace(go.Scatter(x=yr_data['Kuartal'], y=yr_data['Actual EBITDA'], name=f"EBITDA {yr}", mode='lines+markers', line=dict(color=color, width=3, dash=dash)))

                if "2025" in selected_tahun and "2026" in selected_tahun:
                    for q in df_q_yoy['Kuartal'].unique():
                        rows = df_q_yoy[df_q_yoy['Kuartal'] == q]
                        v26_r = rows[rows['Tahun'] == '2026']['Calculated_Actual_Revenue'].sum()
                        v25_r = rows[rows['Tahun'] == '2025']['Calculated_Actual_Revenue'].sum()
                        if v26_r != 0 and v25_r != 0:
                            pct_r = ((v26_r - v25_r) / v25_r * 100)
                            fig_q_comb.add_annotation(x=q, y=v26_r, text=f"Growth Rev: {'▲' if pct_r >= 0 else '▼'} {abs(pct_r):.1f}%", showarrow=False, yshift=15, font=dict(color="#1E8449" if pct_r>=0 else "#C0392B", size=10, family="Arial Bold"))
                        
                        v26_e = rows[rows['Tahun'] == '2026']['Actual EBITDA'].sum()
                        v25_e = rows[rows['Tahun'] == '2025']['Actual EBITDA'].sum()
                        if v26_e != 0 and v25_e != 0:
                            pct_e = ((v26_e - v25_e) / abs(v25_e) * 100)
                            fig_q_comb.add_annotation(x=q, y=v26_e, text=f"Growth EBITDA: {'▲' if pct_e >= 0 else '▼'} {abs(pct_e):.1f}%", showarrow=False, yshift=-20, font=dict(color="#D35400", size=9, family="Arial"))

                fig_q_comb.update_layout(yaxis_tickformat=',.0f', template="plotly_white", barmode='group', hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                st.plotly_chart(fig_q_comb, use_container_width=True)

                # Grafik Bulanan Finansial
                st.subheader("📅 Analisis Tren & Growth YoY per Bulan")
                df_m_yoy = df_filtered.groupby(['Bulan', 'Tahun'])[['Calculated_Actual_Revenue', 'Actual EBITDA']].sum().reset_index()
                df_m_yoy['Bulan'] = pd.Categorical(df_m_yoy['Bulan'], categories=month_order, ordered=True)
                df_m_yoy = df_m_yoy.sort_values(['Bulan', 'Tahun'])
                
                fig_m_comb = go.Figure()
                for yr, color in zip(["2025", "2026"], ["#AED6F1", "#2E86C1"]):
                    if yr in selected_tahun:
                        yr_data = df_m_yoy[df_m_yoy['Tahun'] == yr]
                        fig_m_comb.add_trace(go.Bar(x=yr_data['Bulan'], y=yr_data['Calculated_Actual_Revenue'], name=f"Rev {yr}", marker_color=color, offsetgroup=yr))
                
                for yr, color, dash in zip(["2025", "2026"], ["#FAD7A0", "#D35400"], ["dash", "solid"]):
                    if yr in selected_tahun:
                        yr_data = df_m_yoy[df_m_yoy['Tahun'] == yr]
                        fig_m_comb.add_trace(go.Scatter(x=yr_data['Bulan'], y=yr_data['Actual EBITDA'], name=f"EBITDA {yr}", mode='lines+markers', line=dict(color=color, width=3, dash=dash)))

                if "2025" in selected_tahun and "2026" in selected_tahun:
                    for b in selected_bulan:
                        rows = df_m_yoy[df_m_yoy['Bulan'] == b]
                        v26_r = rows[rows['Tahun'] == '2026']['Calculated_Actual_Revenue'].sum()
                        v25_r = rows[rows['Tahun'] == '2025']['Calculated_Actual_Revenue'].sum()
                        if v26_r != 0 and v25_r != 0:
                            pct_r = ((v26_r - v25_r) / v25_r * 100)
                            fig_m_comb.add_annotation(x=b, y=v26_r, text=f"{'▲' if pct_r >= 0 else '▼'} {abs(pct_r):.0f}%", showarrow=False, yshift=10, font=dict(color="#1E8449" if pct_r>=0 else "#C0392B", size=9, family="Arial Bold"))
                        
                        v26_e = rows[rows['Tahun'] == '2026']['Actual EBITDA'].sum()
                        v25_e = rows[rows['Tahun'] == '2025']['Actual EBITDA'].sum()
                        if v26_e != 0 and v25_e != 0:
                            pct_e = ((v26_e - v25_e) / abs(v25_e) * 100)
                            fig_m_comb.add_annotation(x=b, y=v26_e, text=f"{'▲' if pct_e >= 0 else '▼'} {abs(pct_e):.0f}%", showarrow=False, yshift=-15, font=dict(color="#D35400", size=8, family="Arial"))

                fig_m_comb.update_layout(yaxis_tickformat=',.0f', template="plotly_white", barmode='group', hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                st.plotly_chart(fig_m_comb, use_container_width=True)

                # --- SEKSI: PENCAPAIAN KUNJUNGAN PASIEN PER RS ---
                st.markdown("---")
                st.subheader("👥 Pencapaian Kunjungan Pasien per RS (Khusus Tahun 2026)")
                if not df_2026.empty:
                    col_rajal, col_ranap = st.columns(2)
                    
                    with col_rajal:
                        st.markdown("<h5 style='text-align: center; color:#2c3e50;'>Pencapaian Kunjungan Rawat Jalan (Rajal)</h5>", unsafe_allow_html=True)
                        df_rajal_kunj = df_2026.groupby('Cabang')[['Aktual_Kunjungan_Rajal_Total', 'Target_Kunjungan_Rajal_Total']].sum().reset_index()
                        fig_rajal = go.Figure()
                        fig_rajal.add_trace(go.Bar(x=df_rajal_kunj['Cabang'], y=df_rajal_kunj['Aktual_Kunjungan_Rajal_Total'], name="Aktual Rajal 2026", marker_color="#3498DB"))
                        fig_rajal.add_trace(go.Bar(x=df_rajal_kunj['Cabang'], y=df_rajal_kunj['Target_Kunjungan_Rajal_Total'], name="Target Rajal 2026", marker_color="#BDC3C7"))

                        for _, row in df_rajal_kunj.iterrows():
                            act_k, tar_k = row['Aktual_Kunjungan_Rajal_Total'], row['Target_Kunjungan_Rajal_Total']
                            if act_k > 0 and tar_k > 0:
                                fig_rajal.add_annotation(x=row['Cabang'], y=max(act_k, tar_k), text=f"Ach: {(act_k / tar_k) * 100:.1f}%", showarrow=False, yshift=12, font=dict(color="#2980B9", size=10, family="Arial Bold"))

                        fig_rajal.update_layout(barmode='group', template='plotly_white', yaxis_tickformat=',.0f', legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                        st.plotly_chart(fig_rajal, use_container_width=True)

                    with col_ranap:
                        st.markdown("<h5 style='text-align: center; color:#2c3e50;'>Pencapaian Kunjungan Rawat Inap (Ranap)</h5>", unsafe_allow_html=True)
                        df_ranap_kunj = df_2026.groupby('Cabang')[['Aktual_Kunjungan_Ranap_Total', 'Target_Kunjungan_Ranap_Total']].sum().reset_index()
                        fig_ranap = go.Figure()
                        fig_ranap.add_trace(go.Bar(x=df_ranap_kunj['Cabang'], y=df_ranap_kunj['Aktual_Kunjungan_Ranap_Total'], name="Aktual Ranap 2026", marker_color="#E67E22"))
                        fig_ranap.add_trace(go.Bar(x=df_ranap_kunj['Cabang'], y=df_ranap_kunj['Target_Kunjungan_Ranap_Total'], name="Target Ranap 2026", marker_color="#BDC3C7"))

                        for _, row in df_ranap_kunj.iterrows():
                            act_k, tar_k = row['Aktual_Kunjungan_Ranap_Total'], row['Target_Kunjungan_Ranap_Total']
                            if act_k > 0 and tar_k > 0:
                                fig_ranap.add_annotation(x=row['Cabang'], y=max(act_k, tar_k), text=f"Ach: {(act_k / tar_k) * 100:.1f}%", showarrow=False, yshift=12, font=dict(color="#D35400", size=10, family="Arial Bold"))

                        fig_ranap.update_layout(barmode='group', template='plotly_white', yaxis_tickformat=',.0f', legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                        st.plotly_chart(fig_ranap, use_container_width=True)

                # --- ROW 3: TREN PER RS & KONTRIBUSI ---
                st.markdown("---")
                col_a, col_b = st.columns(2)
                with col_a:
                    st.subheader("🏥 Tren Pencapaian per RS (Khusus Tahun 2026)")
                    if not df_2026.empty:
                        df_rs_actual = df_2026.pivot_table(index='Bulan', columns='Cabang', values='Calculated_Actual_Revenue', aggfunc='sum').reindex(month_order)
                        fig_line = go.Figure()
                        for rs in df_rs_actual.columns:
                            color = COLOR_MAP.get(rs, DEFAULT_COLORS[0])
                            fig_line.add_trace(go.Scatter(x=df_rs_actual.index, y=df_rs_actual[rs], name=f"Act {rs}", mode='lines+markers', line=dict(color=color)))
                        fig_line.update_layout(yaxis_tickformat=',.0f', template="plotly_white", hovermode="x unified")
                        st.plotly_chart(fig_line, use_container_width=True)
                    
                with col_b:
                    st.subheader("📊 Komposisi Pendapatan per RS (Khusus Tahun 2026)")
                    if not df_2026.empty:
                        fig_pie = px.pie(df_2026, values='Calculated_Actual_Revenue', names='Cabang', hole=0.4, color='Cabang', color_discrete_map=COLOR_MAP)
                        fig_pie.update_traces(textinfo='percent+label', hovertemplate='<b>Cabang:</b> %{label}<br><b>Revenue:</b> Rp %{value:,.0f}<br><b>Persentase:</b> %{percent}')
                        st.plotly_chart(fig_pie, use_container_width=True)

                # --- ROW 4: PIE CHARTS KOMPOSISI JKN VS NON JKN ---
                st.markdown("---")
                st.subheader("📊 Analisis Komposisi Pasien JKN vs Non JKN (Khusus Tahun 2026)")
                if not df_2026.empty:
                    col_pie1, col_pie2 = st.columns(2)
                    tot_jkn_rev = df_2026['Calculated_JKN_Revenue'].sum()
                    tot_non_jkn_rev = df_2026['Calculated_Non_JKN_Revenue'].sum()
                    tot_jkn_kunj = df_2026[jkn_kunj_cols].sum().sum()
                    tot_non_jkn_kunj = df_2026[non_jkn_kunj_cols].sum().sum()
                    
                    with col_pie1:
                        st.markdown("<h5 style='text-align: center; color:#2c3e50;'>Porsi Berdasarkan Nilai Finansial (Revenue)</h5>", unsafe_allow_html=True)
                        fig_pie_rev = px.pie(names=['Revenue JKN', 'Revenue Non JKN'], values=[tot_jkn_rev, tot_non_jkn_rev], hole=0.4, color_discrete_sequence=["#2ecc71", "#e74c3c"])
                        fig_pie_rev.update_traces(textinfo='percent+label')
                        st.plotly_chart(fig_pie_rev, use_container_width=True)
                        
                    with col_pie2:
                        st.markdown("<h5 style='text-align: center; color:#2c3e50;'>Porsi Berdasarkan Volume Kunjungan Pasien</h5>", unsafe_allow_html=True)
                        fig_pie_kunj = px.pie(names=['Kunjungan JKN', 'Kunjungan Non JKN'], values=[tot_jkn_kunj, tot_non_jkn_kunj], hole=0.4, color_discrete_sequence=["#3498db", "#f39c12"])
                        fig_pie_kunj.update_traces(textinfo='percent+label')
                        st.plotly_chart(fig_pie_kunj, use_container_width=True)

                # --- ROW 5: TABEL DETAIL ---
                st.markdown("---")
                st.subheader("🔍 Tabel Informasi Detail & Fitur Export")
                
                df_display = df_filtered[[
                    'Tahun', 'Kuartal', 'Bulan', 'Cabang', 
                    'Calculated_Actual_Revenue', 'Target_Rev_Sum_Row', 'Gap Revenue Row',
                    'Actual EBITDA', 'Target EBITDA', 'Gap EBITDA Row',
                    'EBITDA Margin %', 'Target EBITDA Margin %',
                    'Actual_Revenue_Ranap_Total_Row', 'Aktual_Kunjungan_Ranap_Total', 'Kapasitas_Bed_Row', 'BOR_Percent_Row',
                    'Pendapatan_Potensial_Row', 'Total_Kunjungan_Row'
                ]].copy()

                df_display.rename(columns={
                    'Calculated_Actual_Revenue': 'Actual Revenue',
                    'Target_Rev_Sum_Row': 'Target Revenue',
                    'Gap Revenue Row': 'Gap Revenue',
                    'Gap EBITDA Row': 'Gap EBITDA',
                    'Actual_Revenue_Ranap_Total_Row': 'Actual Revenue Ranap Total',
                    'Aktual_Kunjungan_Ranap_Total': 'Hari Rawat (HP)',
                    'Kapasitas_Bed_Row': 'Bed Terpasang',
                    'BOR_Percent_Row': 'BOR (%)',
                    'Pendapatan_Potensial_Row': 'Pendapatan Potensial',
                    'Total_Kunjungan_Row': 'Total Kunjungan'
                }, inplace=True)
                
                df_display['Days_In_Month'] = df_display['Bulan'].apply(lambda b: DAYS_IN_MONTH.get(b, 30))
                df_display['Bed_Days_Row'] = df_display['Bed Terpasang'] * df_display['Days_In_Month']
                df_display['BOR_Dec_Row'] = df_display['BOR (%)'] / 100.0
                
                pembagi_arpob_row = df_display['BOR_Dec_Row'] * df_display['Bed Terpasang'] * df_display['Days_In_Month']
                df_display['ARPOB (Rp)'] = (df_display['Actual Revenue Ranap Total'] / pembagi_arpob_row).replace([float('inf'), -float('inf')], 0).fillna(0)
                df_display['ARPD (Rp)'] = (df_display['Actual Revenue Ranap Total'] / df_display['Bed_Days_Row']).replace([float('inf'), -float('inf')], 0).fillna(0)
                df_display['ARPP (Pasien)'] = (df_display['Actual Revenue'] / df_display['Total Kunjungan']).replace([float('inf'), -float('inf')], 0).fillna(0)
                
                df_display = df_display.sort_values(['Cabang', 'Tahun', 'Bulan'], ascending=[True, False, True])

                col_btn1, col_btn2, _ = st.columns([1, 1, 4])
                with col_btn1:
                    excel_data = to_excel(df_display)
                    st.download_button(label="🟢 Export to Excel", data=excel_data, file_name="Performance_Report_Helsa.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                with col_btn2:
                    csv_data = df_display.to_csv(index=False).encode('utf-8')
                    st.download_button(label="🔵 Export to CSV", data=csv_data, file_name="Performance_Report_Helsa.csv", mime="text/csv")

                st.dataframe(
                    df_display, 
                    use_container_width=True, 
                    column_config={
                        "Actual Revenue": st.column_config.NumberColumn("Actual Revenue", format="%,.0f"), 
                        "Target Revenue": st.column_config.NumberColumn("Target Revenue", format="%,.0f"), 
                        "Gap Revenue": st.column_config.NumberColumn("Gap Revenue", format="%,.0f"),
                        "Actual EBITDA": st.column_config.NumberColumn("Actual EBITDA", format="%,.0f"),
                        "Target EBITDA": st.column_config.NumberColumn("Target EBITDA", format="%,.0f"),
                        "Gap EBITDA": st.column_config.NumberColumn("Gap EBITDA", format="%,.0f"),
                        "EBITDA Margin %": st.column_config.NumberColumn("Actual Margin", format="%.1f%%"),
                        "Target EBITDA Margin %": st.column_config.NumberColumn("Target Margin", format="%.1f%%"),
                        "Actual Revenue Ranap Total": st.column_config.NumberColumn("Revenue Ranap Total", format="%,.0f"),
                        "Hari Rawat (HP)": st.column_config.NumberColumn("Hari Rawat (HP)", format="%,.0f"),
                        "Bed Terpasang": st.column_config.NumberColumn("Bed Terpasang", format="%,.0f"),
                        "BOR (%)": st.column_config.NumberColumn("BOR (%)", format="%.1f%%"),
                        "ARPOB (Rp)": st.column_config.NumberColumn("ARPOB", format="Rp %,.0f"),
                        "ARPD (Rp)": st.column_config.NumberColumn("ARPD", format="Rp %,.0f"),
                        "Pendapatan Potensial": st.column_config.NumberColumn("Revenue Potensial", format="%,.0f"), 
                        "Total Kunjungan": st.column_config.NumberColumn("Total Volume Pasien", format="%,.0f"),
                        "ARPP (Pasien)": st.column_config.NumberColumn("ARPP (Pasien)", format="Rp %,.0f")
                    }
                )

        # =====================================================================
        # TAB 2: WEEKLY REVIEW LOG & ACTION TRACKER (REVISI 6)
        # =====================================================================
        with tab_weekly:
            st.subheader("📋 Weekly Review Log — Disiplin Eksekusi BOD RS & Eskalasi HMD")
            st.caption("Sumber data langsung dari tab `weekly_review_log` (Alur wajib: BUKTI → INSIGHT → DAMPAK BISNIS → REKOMENDASI).")

            if not df_weekly_log.empty:
                df_log_view = df_weekly_log.copy()
                if 'Cabang' in df_log_view.columns:
                    df_log_view = df_log_view[df_log_view['Cabang'].isin(selected_cabang)]
                if 'Bulan' in df_log_view.columns:
                    df_log_view = df_log_view[df_log_view['Bulan'].isin(selected_bulan)]

                status_list = sorted(df_log_view['Status'].unique()) if 'Status' in df_log_view.columns else []
                selected_status = st.multiselect("Filter Status Action Plan", status_list, default=status_list)
                if selected_status and 'Status' in df_log_view.columns:
                    df_log_view = df_log_view[df_log_view['Status'].isin(selected_status)]

                # Ringkasan Status
                m1, m2, m3, m4 = st.columns(4)
                total_items = len(df_log_view)
                open_cnt = len(df_log_view[df_log_view['Status'].str.lower().isin(['open', 'in progress'])]) if 'Status' in df_log_view.columns else 0
                esc_cnt = len(df_log_view[df_log_view['Status'].str.lower() == 'escalated']) if 'Status' in df_log_view.columns else 0
                res_cnt = len(df_log_view[df_log_view['Status'].str.lower() == 'resolved']) if 'Status' in df_log_view.columns else 0

                m1.metric("Total Catatan Deviasi", f"{total_items} Item")
                m2.metric("Open / In Progress", f"{open_cnt} Item")
                m3.metric("Escalated ke HMD / MD", f"{esc_cnt} Item")
                m4.metric("Resolved / Selesai", f"{res_cnt} Item")

                st.markdown("---")
                # Kartu Terstruktur per Temuan Mingguan
                for idx, row in df_log_view.iterrows():
                    header_title = f"[{row.get('Week Code', '-')}] RS Helsa {row.get('Cabang', '-')} — {row.get('Top Deviation Metric', '-')} | Status: {row.get('Status', '-')}"
                    with st.expander(header_title, expanded=True):
                        c_l1, c_l2 = st.columns(2)
                        with c_l1:
                            st.markdown(f"**1. BUKTI (Data Internal & Eksternal):**\n\n{row.get('Bukti (Data Internal & Eksternal)', '-')}")
                            st.markdown(f"**2. INSIGHT (Akar Masalah & Pola Pasar):**\n\n{row.get('Insight (Akar Masalah & Pola Pasar)', '-')}")
                        with c_l2:
                            st.markdown(f"**3. DAMPAK BISNIS (Revenue / EBITDA Margin):**\n\n{row.get('Dampak Bisnis (Revenue / EBITDA Margin)', '-')}")
                            st.markdown(f"**4. REKOMENDASI & ACTION PLAN BOD RS:**\n\n{row.get('Rekomendasi & Action Plan BOD RS', '-')}")
                        st.info(f"🚀 **Eskalasi ke HMD / MD Hospital:** {row.get('Eskalasi ke HMD / MD Hospital', '-')}  |  👤 **PIC:** {row.get('PIC', '-')}  |  📅 **Due Date:** {row.get('Due Date', '-')}")

                st.markdown("### 📑 Tabel Rekap Weekly Review Log")
                st.dataframe(df_log_view, use_container_width=True)
            else:
                st.warning("⚠️ Belum ada data yang terbaca dari tab `weekly_review_log` atau filter saat ini tidak menghasilkan baris.")

        # =====================================================================
        # TAB 3: EXECUTIVE ONE-PAGER SCORECARD (MD HOSPITAL)
        # =====================================================================
        with tab_scorecard:
            st.subheader("🎯 Executive One-Pager Scorecard per Cabang RS (2026)")
            st.caption("Ringkasan eksekutif otomatis untuk Weekly Review BOD RS dan Laporan Bulanan ke MD Hospital.")

            df_2026_all_branches = df_all[df_all['Tahun'] == '2026'].copy()
            if not df_2026_all_branches.empty:
                df_2026_all_branches = apply_row_logic(df_2026_all_branches)
                
                sc_col1, sc_col2 = st.columns(2)
                with sc_col1:
                    sc_cabang = st.selectbox("Pilih Cabang RS", sorted(df_2026_all_branches['Cabang'].unique()))
                with sc_col2:
                    avail_sc_months = [m for m in month_order if m in df_2026_all_branches['Bulan'].unique()]
                    sc_bulan = st.selectbox("Pilih Bulan Laporan", avail_sc_months)

                df_sc = df_2026_all_branches[
                    (df_2026_all_branches['Cabang'] == sc_cabang) &
                    (df_2026_all_branches['Bulan'] == sc_bulan)
                ]

                if not df_sc.empty:
                    r = df_sc.iloc[0]
                    rev_act = r['Actual Revenue (Total)']
                    rev_tar = r['Target Revenue (Total)']
                    rev_ach = (rev_act / rev_tar * 100) if rev_tar > 0 else 0

                    eb_act = r['Actual EBITDA']
                    eb_tar = r['Target EBITDA']
                    eb_ach = (eb_act / abs(eb_tar) * 100) if eb_tar != 0 else 0

                    m_act = (eb_act / rev_act * 100) if rev_act > 0 else 0
                    m_tar = (eb_tar / rev_tar * 100) if rev_tar > 0 else 0

                    k1, k2, k3, k4 = st.columns(4)
                    k1.metric("Total Revenue", format_rupiah_human(rev_act), f"{rev_ach:.1f}% vs Target")
                    k2.metric("Actual EBITDA", format_rupiah_human(eb_act), f"Gap: {format_rupiah_human(eb_act - eb_tar)}")
                    k3.metric("EBITDA Margin", f"{m_act:.1f}%", f"{m_act - m_tar:+.1f} pp vs Target ({m_tar:.1f}%)")
                    k4.metric("BOR & Bed", f"{r['BOR_Percent_Row']:.1f}%", f"{r['Kapasitas_Bed_Row']:.0f} Bed | CR IGD: {r.get('Conversion Rate IGD ke Ranap', 0):.1f}%")

                    st.markdown("---")
                    st.markdown("#### 📊 Breakdown Segmen & Operasional Cabang")
                    breakdown_df = pd.DataFrame([
                        {"Indikator": "Revenue Rajal (JKN)", "Target": r['Target Revenue (Rajal JKN)'], "Aktual": r['Actual Revenue (Rajal JKN)'], "Gap": r['Actual Revenue (Rajal JKN)'] - r['Target Revenue (Rajal JKN)']},
                        {"Indikator": "Revenue Rajal (Non JKN)", "Target": r['Target Revenue (Rajal Non JKN)'], "Aktual": r['Actual Revenue (Rajal Non JKN)'], "Gap": r['Actual Revenue (Rajal Non JKN)'] - r['Target Revenue (Rajal Non JKN)']},
                        {"Indikator": "Revenue Ranap (JKN)", "Target": r['Target Revenue (Ranap JKN)'], "Aktual": r['Actual Revenue (Ranap JKN)'], "Gap": r['Actual Revenue (Ranap JKN)'] - r['Target Revenue (Ranap JKN)']},
                        {"Indikator": "Revenue Ranap (Non JKN)", "Target": r['Target Revenue (Ranap Non JKN)'], "Aktual": r['Actual Revenue (Ranap Non JKN)'], "Gap": r['Actual Revenue (Ranap Non JKN)'] - r['Target Revenue (Ranap Non JKN)']},
                        {"Indikator": "HPP Total", "Target": r['Target HPP (Total)'], "Aktual": r['Actual HPP (Total)'], "Gap": r['Actual HPP (Total)'] - r['Target HPP (Total)']},
                        {"Indikator": "OPEX Total", "Target": r['Target OPEX'], "Aktual": r['Actual OPEX'], "Gap": r['Actual OPEX'] - r['Target OPEX']},
                    ])
                    breakdown_df['Pencapaian (%)'] = breakdown_df.apply(lambda x: (x['Aktual'] / x['Target'] * 100) if x['Target'] != 0 else 0, axis=1)

                    st.dataframe(
                        breakdown_df,
                        use_container_width=True,
                        column_config={
                            "Target": st.column_config.NumberColumn("Target (Rp)", format="%,.0f"),
                            "Aktual": st.column_config.NumberColumn("Aktual (Rp)", format="%,.0f"),
                            "Gap": st.column_config.NumberColumn("Gap (Rp)", format="%,.0f"),
                            "Pencapaian (%)": st.column_config.NumberColumn("Pencapaian (%)", format="%.1f%%")
                        }
                    )

                    # Tampilkan catatan Weekly Review Log yang cocok dengan Cabang & Bulan terpilih
                    st.markdown("#### 📝 Catatan Evaluasi & Aksi Aktif Cabang Ini")
                    if not df_weekly_log.empty and 'Cabang' in df_weekly_log.columns:
                        df_sc_notes = df_weekly_log[df_weekly_log['Cabang'].str.lower() == sc_cabang.lower()]
                        if 'Bulan' in df_sc_notes.columns:
                            df_sc_notes = df_sc_notes[df_sc_notes['Bulan'].str.lower() == sc_bulan.lower()]
                        if not df_sc_notes.empty:
                            st.dataframe(df_sc_notes, use_container_width=True)
                        else:
                            st.info(f"Belum ada catatan deviasi pada tab `weekly_review_log` untuk {sc_cabang} bulan {sc_bulan}.")
                else:
                    st.info("Data tidak ditemukan untuk kombinasi Cabang dan Bulan yang dipilih.")

except Exception as e:
    st.error(f"Sistem Error saat memuat fitur dashboard terbaru: {e}")
