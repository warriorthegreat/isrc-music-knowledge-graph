import pandas as pd
import os

# 強制切換到程式所在的資料夾
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def run_global_merge():
    # 1. 讀取合併決策表
    if not os.path.exists('Potential_Duplicates.xlsx'):
        print("❌ 錯誤：找不到 Potential_Duplicates.xlsx")
        return
    
    decisions = pd.read_excel('Potential_Duplicates.xlsx')
    # 只取標記為 y 的項目
    to_merge = decisions[decisions['是否合併? (請填 y)'].astype(str).str.lower() == 'y']
    
    if to_merge.empty:
        print("⚠️ 沒有偵測到標記為 'y' 的合併項目。")
        return

    # 建立對照表：舊 ID -> 新 ID
    merge_map = dict(zip(to_merge['相似ID'], to_merge['原始ID']))
    print(f"🔄 準備合併 {len(merge_map)} 組實體...")

    # 2. 定義需要掃描的表格
    relation_tables = [
        'Table_C1_Performers.xlsx', 'Table_C2_Lyricists.xlsx',
        'Table_C3_Composers.xlsx', 'Table_C4_Arrangers.xlsx',
        'Table_C5_Producers.xlsx', 'Table_C6_ProductionCompanies.xlsx'
    ]

    # 3. 開始在關聯表中替換 ID
    print("\n--- 正在更新關聯表 ID ---")
    for file in relation_tables:
        if os.path.exists(file):
            df = pd.read_excel(file)
            # 備份原始檔案
            df.to_excel(file.replace('.xlsx', '_backup.xlsx'), index=False)
            
            # 替換 Entity_ID
            df['Entity_ID'] = df['Entity_ID'].replace(merge_map)
            # 因為 ID 合併後，原本的「實體名稱」校對欄位可能變舊，我們重新對應
            # 先讀取最新的 C0 才能對應 (待會做)，所以這裡暫時移除名稱校對欄位或標註
            df.to_excel(file, index=False)
            print(f"✅ {file} 更新完成。")

    # 4. 更新 C0 總表 (刪除重複項)
    print("\n--- 正在清理實體總表 (C0) ---")
    c0_file = 'Table_C0_Entities.xlsx'
    c0_df = pd.read_excel(c0_file)
    c0_df.to_excel(c0_file.replace('.xlsx', '_backup.xlsx'), index=False)
    
    # 移除那些被當作「相似ID」合併掉的列
    c0_df_cleaned = c0_df[~c0_df['Entity_ID'].isin(merge_map.keys())]
    c0_df_cleaned.to_excel(c0_file, index=False)
    print(f"✅ {c0_file} 已清理，剩餘 {len(c0_df_cleaned)} 個唯一實體。")

    # 5. 更新關聯表中的「實體名稱」欄位 (讓核對欄位變正確)
    print("\n--- 正在同步關聯表的核對名稱 ---")
    entity_lookup = dict(zip(c0_df_cleaned['Entity_ID'], c0_df_cleaned['名稱']))
    for file in relation_tables:
        if os.path.exists(file):
            df = pd.read_excel(file)
            if '實體名稱' in df.columns:
                df['實體名稱'] = df['Entity_ID'].map(entity_lookup)
                df.to_excel(file, index=False)

    print("\n" + "="*40)
    print("🎊 實體合併作業全部完成！")
    print("1. 舊 ID 已自動導向至新 ID。")
    print("2. 關聯表中的名稱已同步更新。")
    print("3. 原始檔案已存為 _backup.xlsx 以供備查。")
    print("="*40)

if __name__ == "__main__":
    run_global_merge()