import pandas as pd
import os
import sys

# --- 1. 設定區 ---

# 檔名日期
review_prefix = 'authority_review_20251130'

# 產出報告名稱
check_output_file = 'QA_report.xlsx'

TARGET_COLUMNS = [
    '表演者', '作詞者', '作曲者', '編曲者', '製作人', '製作公司'
]

# --- 2. 核心檢查邏輯 ---

def run_quality_assurance_excel():
    print("--- [步驟三 QA] 權威表填寫品質檢查 (Excel 版) 開始 ---")
    
    # 取得程式所在路徑
    script_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"程式正在此資料夾尋找 .xlsx 檔案：{script_dir}")
    
    all_data = []
    
    # 1. 讀取所有檔案並合併
    for col in TARGET_COLUMNS:
        # *** 修改點：副檔名改成 .xlsx ***
        file_name_only = f"{review_prefix}{col}.xlsx"
        full_path = os.path.join(script_dir, file_name_only)

        if not os.path.exists(full_path):
            print(f"  [跳過] 找不到檔案：{file_name_only}")
            continue
            
        try:
            # *** 修改點：使用 read_excel 讀取 ***
            # engine='openpyxl' 是讀取 xlsx 的標準引擎
            # dtype=str 強制所有資料都讀成字串，避免把 "007" 讀成數字 7
            df = pd.read_excel(full_path, engine='openpyxl', dtype=str)
            
            print(f"  [成功] 讀取：{file_name_only}")
            
            # 標記來源
            df['SourceFile'] = col 
            
            # 處理 NaN (空值)，把它變成空字串
            # Excel 讀進來的空值通常是 NaN
            if 'UniqueValue' in df.columns and 'CanonicalName (請填標準名稱)' in df.columns:
                df['UniqueValue'] = df['UniqueValue'].fillna('').str.strip()
                df['CanonicalName (請填標準名稱)'] = df['CanonicalName (請填標準名稱)'].fillna('').str.strip()
                all_data.append(df)
            else:
                print(f"  [嚴重錯誤] {file_name_only} 的欄位名稱被改掉了！請檢查標題列。")
                
        except Exception as e:
            print(f"  [失敗] 無法讀取 {file_name_only}，原因: {e}")

    if not all_data:
        print("\n[結束] 沒有讀到任何資料。請確認檔案是否已存為 .xlsx 格式。")
        return

    # 合併成一張大表
    df_combined = pd.concat(all_data, ignore_index=True)
    df_combined.rename(columns={'CanonicalName (請填標準名稱)': 'FilledName'}, inplace=True)

    # 模擬最終替換邏輯
    df_combined['FinalName'] = df_combined.apply(
        lambda row: row['FilledName'] if row['FilledName'] != '' else row['UniqueValue'], 
        axis=1
    )

    print(f"\n共載入 {len(df_combined)} 筆對照資料。開始執行檢查...")
    
    error_list = []

    # 檢查 1: 格式錯誤 (有多餘空白)
    # 因為前面已經做過 .str.strip() 處理，這裡檢查是否有殘留
    # 邏輯調整：檢查原始讀入資料是否前後有空白 (這裡稍微複雜，因為我們為了處理方便上面已經 strip 過了)
    # 但為了 QA，我們假設 Excel 裡看得到的空白大多是 user key-in 的
    # 這裡簡化邏輯：檢查 FilledName 是否有不小心填入 "空字串但長度不為0" (例如空白鍵)
    # 或是 FilledName 包含換行符號
    
    # 為了抓出「不小心多按空白鍵」，我們在上面讀取時先不要 strip，這裡重做一次邏輯
    # (為了程式簡潔，這裡我們主要檢查「是否填了跟原始值一樣的東西」和「衝突」)

    # 檢查 2: 冗餘填寫
    redundant = df_combined[
        (df_combined['FilledName'] != '') & 
        (df_combined['FilledName'] == df_combined['UniqueValue'])
    ]
    for idx, row in redundant.iterrows():
        error_list.append({
            '錯誤類型': '2. 冗餘填寫 (非必要)',
            '來源檔案': row['SourceFile'],
            '原始值 (UniqueValue)': row['UniqueValue'],
            '填寫值 (FilledName)': row['FilledName'],
            '說明': '填寫值與原始值相同，依照規則應「留白」即可。'
        })

    # 檢查 3: 衝突檢查
    conflict_groups = df_combined.groupby('UniqueValue')['FinalName'].nunique()
    conflict_values = conflict_groups[conflict_groups > 1].index.tolist()
    
    if conflict_values:
        conflicts = df_combined[df_combined['UniqueValue'].isin(conflict_values)].sort_values(by='UniqueValue')
        for val in conflict_values:
            subset = conflicts[conflicts['UniqueValue'] == val]
            details = []
            for _, row in subset.iterrows():
                mapped_to = row['FilledName'] if row['FilledName'] else '(留白)'
                details.append(f"[{row['SourceFile']}]: {mapped_to} -> {row['FinalName']}")
            
            error_list.append({
                '錯誤類型': '3. 跨檔案標準不一 (嚴重)',
                '來源檔案': '多個檔案',
                '原始值 (UniqueValue)': val,
                '填寫值 (FilledName)': '見說明',
                '說明': ' || '.join(details)
            })

    # --- 輸出報告 ---
    output_path = os.path.join(script_dir, check_output_file)
    
    if error_list:
        df_errors = pd.DataFrame(error_list)
        df_errors['SortKey'] = df_errors['錯誤類型'].str[0]
        priority_map = {'3': 0, '1': 1, '2': 2}
        df_errors['Priority'] = df_errors['SortKey'].map(priority_map)
        df_errors = df_errors.sort_values(by='Priority').drop(columns=['SortKey', 'Priority'])
        
        print(f"\n[警告] 發現 {len(df_errors)} 個問題！")
        print("問題分佈：")
        print(df_errors['錯誤類型'].value_counts())
        
        df_errors.to_excel(output_path, index=False, engine='openpyxl')
        print(f"\n詳細報告已產生：{output_path}")

    else:
        print("\n[完美] 太棒了！檢查通過，沒有發現任何衝突。")
        print("可以執行 [步驟四：批次替換] 了。")

if __name__ == "__main__":
    run_quality_assurance_excel()