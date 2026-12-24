import pandas as pd
import os

# --- 1. 設定區 ---

# 1.1 四份輸入檔案名稱
target_files = [
    '20251015第一輪資料_cleaned.csv',
    '20251015第二輪資料_cleaned.csv',
    '20251022第三輪資料_cleaned.csv',
    '20251022第四輪資料_cleaned.csv'
]

# 1.2 檔案所在的資料夾
data_folder = 'data_files' 

# 1.3 去重規則：None 表示「所有欄位」都必須相同
SUBSET_COLUMNS = None 

# 1.4 最終匯出的乾淨檔案名稱 (*** 修改點 ***)
output_filename = 'cleaned_final_master.csv'

# --- 2. 程式執行區 ---

def clean_duplicate_files(folder, files_list, subset_cols, output_file):
    """
    載入指定的多個 CSV 檔案，合併，根據「所有欄位」去重，然後匯出。
    """
    
    print("--- 資料清理任務開始 ---")
    
    list_of_dataframes = []
    
    for f_name in files_list:
        file_path = os.path.join(folder, f_name)
        
        if not os.path.exists(file_path):
            print(f"警告：找不到檔案 {file_path}，已跳過。")
            continue
            
        try:
            # 嘗試用 'utf-8' 解碼，如果失敗，嘗試 'ms950' (繁中 Windows 預設)
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, encoding='ms950')
                
            list_of_dataframes.append(df)
            print(f"成功載入: {f_name} (共 {len(df)} 筆資料)")
            
        except Exception as e:
            print(f"錯誤：讀取檔案 {file_path} 失敗。原因: {e}")
            
    if not list_of_dataframes:
        print("錯誤：沒有成功載入任何資料，程式終止。")
        return

    # 步驟二: 垂直合併
    df_combined = pd.concat(list_of_dataframes, ignore_index=True)
    print("-----------------------------------")
    print(f"所有檔案已合併。去重前總筆數: {len(df_combined)}")

    # 步驟三 & 四: 執行去重
    print("將依據「所有欄位」進行去重...")
    df_cleaned = df_combined.drop_duplicates(subset=subset_cols, keep='first')
    df_cleaned = df_cleaned.reset_index(drop=True)
    
    removed_count = len(df_combined) - len(df_cleaned)
    print(f"去重完成。共移除了 {removed_count} 筆重複資料。")
    print(f"清理後總筆數: {len(df_cleaned)}")

    # 步驟五: 匯出結果 (*** 修改點 ***)
    try:
        output_path = os.path.join(folder, output_file)
        
        # 匯出為 CSV，index=False 表示不要把 pandas 的 index 寫入檔案
        # encoding='utf-8-sig' 確保 Excel 打開 CSV 不會亂碼
        print(f"正在匯出為 CSV 檔案至 {output_path} ...")
        df_cleaned.to_csv(output_path, index=False, encoding='utf-8-sig') 
        
        print("-----------------------------------")
        print(f"成功！乾淨的資料已匯出至: {output_path}")
        
    except Exception as e:
        print(f"錯誤：匯出檔案 {output_path} 失敗。原因: {e}")

# --- 3. 執行主程式 ---
if __name__ == "__main__":
    if data_folder and not os.path.exists(data_folder):
        os.makedirs(data_folder)
        print(f"已建立 '{data_folder}' 資料夾，請將四份 CSV 檔案放入其中。")
    
    clean_duplicate_files(
        folder=data_folder,
        files_list=target_files,
        subset_cols=SUBSET_COLUMNS,
        output_file=output_filename
    )