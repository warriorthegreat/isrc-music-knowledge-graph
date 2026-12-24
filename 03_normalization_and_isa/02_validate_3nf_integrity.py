import pandas as pd
import os

def run_validation():
    print("🔍 開始自動化資料核對...\n")
    
    files = {
        'A': 'Table_A_Tracks.xlsx',
        'B': 'Table_B_Albums.xlsx',
        'C0': 'Table_C0_Entities.xlsx'
    }

    # 檢查檔案是否存在
    for key, f in files.items():
        if not os.path.exists(f):
            print(f"❌ 錯誤：找不到 {f}，請確保檔案在同一個目錄。")
            return

    # 讀取主表
    a_df = pd.read_excel(files['A'])
    b_df = pd.read_excel(files['B'])
    c0_df = pd.read_excel(files['C0'])

    # --- 驗證 1：Album 與 Track 的父子連結 ---
    # 檢查 Table_A 裡的 Album_ID 是否都在 Table_B 裡出現過
    invalid_albums = a_df[~a_df['Album_ID'].isin(b_df['Album_ID'])]
    if not invalid_albums.empty:
        print(f"❌ 警告：{len(invalid_albums)} 筆曲目指向了不存在的 Album_ID！")
    else:
        print("✅ [OK] Album_ID 關聯完全正確。")

    # --- 驗證 2：日期異常值 ---
    # 檢查是否有 1970 或 空值
    bad_dates = a_df[a_df['錄製日期'].astype(str).str.contains('1970-01-01', na=False)]
    if not bad_dates.empty:
        print(f"❌ 警告：發現 {len(bad_dates)} 筆資料日期為 1970-01-01 (解析失敗)！")
    else:
        print("✅ [OK] 錄製日期未發現 Unix 1970 異常。")

    # --- 驗證 3：ID 格式檢查 (是否帶有小數點) ---
    if a_df['Track_ID'].astype(str).str.contains(r'\.0', regex=True).any():
        print("❌ 警告：Track_ID 欄位發現小數點 (.0)！")
    else:
        print("✅ [OK] Track_ID 格式正確，無小數點。")

    # --- 驗證 4：關聯表 (C1~C6) 與 C0 總表的連結 ---
    roles = {
        'Table_C1_Performers.xlsx': 'Entity_ID',
        'Table_C2_Lyricists.xlsx': 'Entity_ID',
        'Table_C3_Composers.xlsx': 'Entity_ID',
        'Table_C4_Arrangers.xlsx': 'Entity_ID',
        'Table_C5_Producers.xlsx': 'Entity_ID',
        'Table_C6_ProductionCompanies.xlsx': 'Entity_ID'
    }

    print("\n--- 檢查關聯表 (Foreign Key Integrity) ---")
    for f, id_col in roles.items():
        if os.path.exists(f):
            rel_df = pd.read_excel(f)
            # 檢查關聯表裡的 Entity_ID 是否都在 C0 總表裡
            missing_entities = rel_df[~rel_df['Entity_ID'].isin(c0_df['Entity_ID'])]
            if not missing_entities.empty:
                print(f"❌ {f}: 發現 {len(missing_entities)} 筆 Entity_ID 在總表中找不到！")
            else:
                print(f"✅ {f}: 連結完整性檢查通過。")

    print("\n🏁 核對結束。")

if __name__ == "__main__":
    run_validation()