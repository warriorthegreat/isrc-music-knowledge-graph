import pandas as pd
import os

# --- 設定區：包含對應的自定義 ID 名稱與前綴 ---
ROLE_CONFIG = {
    '表演者': {'file': 'Table_C1_Performers.xlsx', 'id_col': 'P_ID', 'prefix': 'P'},
    '作詞者': {'file': 'Table_C2_Lyricists.xlsx', 'id_col': 'L_ID', 'prefix': 'L'},
    '作曲者': {'file': 'Table_C3_Composers.xlsx', 'id_col': 'C_ID', 'prefix': 'C'},
    '編曲者': {'file': 'Table_C4_Arrangers.xlsx', 'id_col': 'A_ID', 'prefix': 'A'},
    '製作人': {'file': 'Table_C5_Producers.xlsx', 'id_col': 'Pr_ID', 'prefix': 'Pr'},
    '製作公司': {'file': 'Table_C6_ProductionCompanies.xlsx', 'id_col': 'Pr_com_ID', 'prefix': 'PC'}
}
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
FILE_NAME = os.path.join(BASE_DIR, '權威控制後的總檔案.xlsx')  # 請確保檔案放在同一資料夾（或改為 ../sample_data/01_raw_sample/sample_authority_controlled_20_tracks.csv）

def smart_date_parser(val):
    """處理混合日期格式：解決 2023 變成 1970 的問題"""
    s = str(val).strip()
    if s.lower() in ['nan', 'none', '', '0', '0.0']:
        return ""
    
    # 處理純年份 (如 2023)
    if len(s) == 4 and s.isdigit():
        return f"{s}-01-01"
    
    # 處理 Jan-23 或其他格式
    try:
        dt = pd.to_datetime(val, errors='coerce')
        if pd.notna(dt):
            # 如果年份變成 1970 但原始字串包含 20xx 數字，手動修正
            if dt.year == 1970 and '20' in s:
                # 嘗試擷取字串中的四位數字
                import re
                year_match = re.search(r'20\d{2}', s)
                if year_match:
                    return f"{year_match.group()}-01-01"
            return dt.strftime('%Y-%m-%d')
    except:
        pass
    
    # 最後手段：直接切掉時間
    return s.split(" ")[0].split("T")[0]

def run_final_integrated_split():
    if not os.path.exists(FILE_NAME):
        print(f"錯誤：找不到檔案 '{FILE_NAME}'")
        return

    print("1. 正在讀取資料並執行智慧日期與格式清理...")
    raw_df = pd.read_excel(FILE_NAME)

    # 清理錄製日期
    raw_df['錄製日期'] = raw_df['錄製日期'].apply(smart_date_parser)
    
    # 清理年份 (Album 年份)
    raw_df['年份'] = pd.to_numeric(raw_df['年份'], errors='coerce').fillna(0).astype(int)

    # --- 步驟一：B 表 (Albums) ---
    print("2. 製作 B 表 (Albums) 與 A-ID...")
    albums_df = raw_df[['專輯名稱', '年份']].dropna(subset=['專輯名稱']).drop_duplicates()
    albums_df = albums_df.sort_values(by=['年份', '專輯名稱']).reset_index(drop=True)
    albums_df['seq'] = albums_df.groupby('年份').cumcount() + 1
    # 生成 A2023001 格式
    albums_df['Album_ID'] = albums_df.apply(lambda r: f"A{int(r['年份'])}{int(r['seq']):03d}", axis=1)
    albums_df[['Album_ID', '專輯名稱', '年份']].to_excel('Table_B_Albums.xlsx', index=False)

    # --- 步驟二：A 表 (Tracks) ---
    print("3. 製作 A 表 (Tracks) 與 T-ID...")
    merged_df = pd.merge(raw_df, albums_df, on=['專輯名稱', '年份'], how='left')
    merged_df['Album_ID'] = merged_df['Album_ID'].fillna('A0000000')
    
    merged_df['track_seq'] = merged_df.groupby('Album_ID').cumcount() + 1
    # 生成 T202300101 格式 (無小數點)
    merged_df['Track_ID'] = merged_df.apply(
        lambda r: f"T{r['Album_ID'].replace('A','')}{int(r['track_seq']):02d}", axis=1
    )
    merged_df[['Track_ID', '曲目名稱', '錄製日期', '錄製長度', 'ISRC編號', 'Album_ID']].to_excel('Table_A_Tracks.xlsx', index=False)

    # --- 步驟三：C0 實體總表 ---
    print("4. 製作 C0 實體總表 與 E-ID...")
    all_names = set()
    for role in ROLE_CONFIG.keys():
        if role in merged_df.columns:
            names = merged_df[role].dropna().astype(str).str.split(';').explode().str.strip()
            all_names.update(names[names != ""].unique())
    
    entities_table = pd.DataFrame(sorted(list(all_names)), columns=['名稱'])
    entities_table.insert(0, 'Entity_ID', [f"E{i:06d}" for i in range(1, len(entities_table) + 1)])
    entities_table.to_excel('Table_C0_Entities.xlsx', index=False)

    # --- 步驟四：C1~C6 關聯表 ---
    print("5. 製作 C1~C6 關聯表 並套用自定義 ID 名稱...")
    for role_name, config in ROLE_CONFIG.items():
        if role_name in merged_df.columns:
            role_df = merged_df[['Track_ID', '曲目名稱', role_name]].copy()
            role_df[role_name] = role_df[role_name].astype(str).str.split(';')
            role_df = role_df.explode(role_name)
            role_df[role_name] = role_df[role_name].str.strip()
            role_df = role_df[role_df[role_name].notna() & (role_df[role_name] != "") & (role_df[role_name] != "nan")]

            final_df = pd.merge(role_df, entities_table, left_on=role_name, right_on='名稱', how='left')
            
            # 設定自定義 ID 欄位 (如 P_ID, L_ID 等)
            id_col = config['id_col']
            prefix = config['prefix']
            final_df.insert(0, id_col, [f"{prefix}{i:05d}" for i in range(1, len(final_df) + 1)])
            
            final_df = final_df.rename(columns={role_name: '實體名稱'})
            final_df[[id_col, 'Track_ID', '曲目名稱', 'Entity_ID', '實體名稱']].to_excel(config['file'], index=False)

    print("\n" + "="*50)
    print("🚀 正規化拆分作業完成！")
    print(f"錄製日期修正：Jan-23 與 2023 均已標準化。")
    print(f"ID 格式：T (Track), A (Album), E (Entity) 已完成。")
    print(f"關聯表主鍵：P_ID, L_ID, C_ID, A_ID, Pr_ID, PC_ID 已套用。")
    print("="*50)

if __name__ == "__main__":
    run_final_integrated_split()