import pandas as pd
import os

# 強制切換到檔案所在的資料夾
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def apply_merge_fixes(fix_file='Fix_List.xlsx'):
    if not os.path.exists(fix_file):
        print(f"❌ 錯誤：找不到 {fix_file}。請確認檔名是否正確。")
        return

    # 1. 讀取修正清單
    # 假設第一欄是「舊 ID」，第二欄是「新 ID」
    fix_df = pd.read_excel(fix_file)
    merge_map = dict(zip(fix_df.iloc[:, 0].astype(str), fix_df.iloc[:, 1].astype(str)))
    print(f"🚀 開始執行合併，共計 {len(merge_map)} 組項目...")

    # 2. 定義所有相關表格
    all_tables = [
        'Table_C0_Entities.xlsx',
        'Table_C1_Performers.xlsx',
        'Table_C2_Lyricists.xlsx',
        'Table_C3_Composers.xlsx',
        'Table_C4_Arrangers.xlsx',
        'Table_C5_Producers.xlsx',
        'Table_C6_ProductionCompanies.xlsx'
    ]

    # 3. 執行全域 ID 替換
    for file in all_tables:
        if os.path.exists(file):
            print(f"正在修正: {file}...")
            df = pd.read_excel(file)
            
            # 建立手術前備份 (檔名加字尾)
            df.to_excel(file.replace('.xlsx', '_pre_merge_backup.xlsx'), index=False)

            # 替換 Entity_ID
            if 'Entity_ID' in df.columns:
                # 使用 map 進行精確替換，沒對到的保持原樣
                df['Entity_ID'] = df['Entity_ID'].replace(merge_map)
            
            # 如果是 C0 總表，刪除那些已經被併入別人的「舊 ID」列
            if file == 'Table_C0_Entities.xlsx':
                df = df[~df['Entity_ID'].isin(merge_map.keys())]
                # 順便檢查有無完全重複的列並刪除
                df = df.drop_duplicates(subset=['Entity_ID'])

            df.to_excel(file, index=False)

    # 4. 同步更新名稱欄位 (讓 C1~C6 的「實體名稱」欄位對齊 C0 的本尊名字)
    print("\n🔄 正在同步所有表格的名稱標籤...")
    c0_df = pd.read_excel('Table_C0_Entities.xlsx')
    # 建立最新的 ID -> 名稱對照表
    name_lookup = dict(zip(c0_df['Entity_ID'], c0_df['名稱']))
    
    for file in all_tables[1:]: # 略過 C0，處理 C1~C6
        if os.path.exists(file):
            df = pd.read_excel(file)
            if '實體名稱' in df.columns:
                df['實體名稱'] = df['Entity_ID'].map(name_lookup)
                df.to_excel(file, index=False)

    print("\n" + "="*40)
    print("✅ 合併修正已全部完成！")
    print("1. 關聯表中的舊 ID 已全部指向新 ID。")
    print("2. C0 總表已刪除重複的分身項目。")
    print("3. 所有備份已存為 _pre_merge_backup.xlsx。")
    print("="*40)

if __name__ == "__main__":
    apply_merge_fixes()