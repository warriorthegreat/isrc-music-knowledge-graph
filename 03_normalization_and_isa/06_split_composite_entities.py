import pandas as pd
import os

# 切換到目前的資料夾
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def apply_split_fixes(split_file='Split_List.xlsx'):
    if not os.path.exists(split_file):
        print(f"❌ 錯誤：找不到 {split_file}")
        return

    # 1. 讀取 C0 作為對照
    c0_file = 'Table_C0_Entities.xlsx'
    if not os.path.exists(c0_file):
        print(f"❌ 錯誤：找不到 {c0_file}")
        return
        
    c0_df = pd.read_excel(c0_file)
    
    # --- 針對 E000001 格式的 ID 抓取邏輯 ---
    if not c0_df.empty:
        # 切掉第一個字元 'E'，將剩下的部分轉為數字
        numeric_ids = pd.to_numeric(c0_df['Entity_ID'].str[1:], errors='coerce')
        last_id_num = int(numeric_ids.max()) if not numeric_ids.isna().all() else 0
    else:
        last_id_num = 0
    # ------------------------------------
    
    split_df = pd.read_excel(split_file)
    
    relation_tables = [
        'Table_C1_Performers.xlsx', 'Table_C2_Lyricists.xlsx',
        'Table_C3_Composers.xlsx', 'Table_C4_Arrangers.xlsx',
        'Table_C5_Producers.xlsx', 'Table_C6_ProductionCompanies.xlsx'
    ]

    print(f"🚀 開始拆分手術 (目前最高編號: E{str(last_id_num).zfill(6)})...")

    for _, row in split_df.iterrows():
        # 取得舊的複合 ID
        old_id = str(row.iloc[0]).strip()
        # 取得拆分成員 (自動跳過空值)
        members = [str(m).strip() for m in row.iloc[1:] if pd.notna(m)]
        
        member_ids = []
        for m in members:
            # 判斷是 ID (例如 E000001) 還是姓名
            if m.startswith('E') and len(m) >= 4:
                member_ids.append(m)
            else:
                # 檢查 C0 是否已存在此姓名 (避免重複創建)
                existing = c0_df[c0_df['名稱'] == m]
                if not existing.empty:
                    member_ids.append(existing.iloc[0]['Entity_ID'])
                else:
                    # 創立新 ID，補足 6 位數 (zfill(6))
                    last_id_num += 1
                    new_id = f"E{str(last_id_num).zfill(6)}"
                    new_row = pd.DataFrame({'Entity_ID': [new_id], '名稱': [m]})
                    c0_df = pd.concat([c0_df, new_row], ignore_index=True)
                    member_ids.append(new_id)
                    print(f"  ✨ 為新實體 [{m}] 建立 ID: {new_id}")

        # 2. 更新 C1~C6 關聯表
        for file in relation_tables:
            if os.path.exists(file):
                df = pd.read_excel(file)
                df['Entity_ID'] = df['Entity_ID'].astype(str)
                
                # 找到符合複合 ID 的所有列
                to_split = df[df['Entity_ID'] == old_id]
                if not to_split.empty:
                    # 先刪除舊的複合列
                    df = df[df['Entity_ID'] != old_id]
                    
                    # 針對每個成員 ID 複製出一列
                    new_rows_list = []
                    for m_id in member_ids:
                        temp_split = to_split.copy()
                        temp_split['Entity_ID'] = m_id
                        new_rows_list.append(temp_split)
                    
                    # 合併回去並存檔
                    df = pd.concat([df] + new_rows_list, ignore_index=True)
                    df.to_excel(file, index=False)
                    print(f"  - {file}: 已處理複合 ID {old_id} -> 拆分為 {len(member_ids)} 筆")

        # 3. 從總表移除舊的複合實體
        c0_df = c0_df[c0_df['Entity_ID'] != old_id]

    # 存回更新後的總表
    c0_df.to_excel(c0_file, index=False)
    
    # 4. 同步所有關聯表的「實體名稱」
    print("\n🔄 正在進行最後的名稱同步...")
    name_lookup = dict(zip(c0_df['Entity_ID'], c0_df['名稱']))
    for file in relation_tables:
        if os.path.exists(file):
            df = pd.read_excel(file)
            df['實體名稱'] = df['Entity_ID'].map(name_lookup)
            df.to_excel(file, index=False)

    print("\n" + "="*40)
    print("✅ 複合實體拆分作業圓滿結束！")
    print("="*40)

if __name__ == "__main__":
    apply_split_fixes()