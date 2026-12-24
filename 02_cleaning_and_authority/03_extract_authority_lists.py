import pandas as pd
import os
import re

# --- 1. 設定區 ---

# 1.1 上一階段的成果
master_file_path = 'cleaned_final_master.csv'

# 1.2 要進行權威控制的欄位
COLUMNS_TO_EXPLORE = [
    '表演者', 
    '作詞者', 
    '作曲者', 
    '編曲者', 
    '製作人', 
    '製作公司'
]

# 1.3 匯出供人工檢視的 CSV 檔案的「前綴」
review_output_prefix = 'authority_review'

# 1.4 分隔符號設定
# 依原始資料中實際出現的分隔符號整理
SPLIT_DELIMITERS = [
    '、', # 中文頓號
    ',',  # 半形逗號
    '，', # 全形逗號
    '/',  # 斜線
    ';',  # 分號
    '+',  # 加號
    '|',  # 管道符
    '即興', # 文字
    '原曲', # 文字
    '編創', # 文字
    '﹔' ,
    '｜',
    '／',
    '&',
    '／',
    '、'
    # --- 關於「空格」 ---
    # ' ', # 單一空格
    # 我「沒有」把空格加進來，因為這會導致 "Jay Chou" 被拆成 "Jay" 和 "Chou"。
    # 腳本預設會自動清除符號「周圍」的空格，例如 "A ; B" -> "A" 和 "B"。
    # 如果確認 "Jay Chou" 確實要拆分，請把上一行的 # 刪除。
]

# --- 2. 程式執行區 ---

def explore_unique_values_with_split(input_csv, columns_list, output_prefix, delimiters):
    """
    讀取 CSV，先「拆分」多值欄位，再提取不重複值，並分別存到多個 CSV 檔案中。
    """
    
    print(f"--- 權威控制 [步驟二：資料探索] (v6 - 完整分隔符號版) 開始 ---")
    
    if not delimiters:
        print("警告：分隔符號 (SPLIT_DELIMITERS) 列表為空，將不進行拆分。")
        delimiter_regex = None
    else:
        # 使用 re.escape() 來安全處理特殊字元 (+, |)
        delimiter_regex = '|'.join([re.escape(d) for d in delimiters])
        print(f"將使用以下分隔符號進行拆分: {delimiters}")
    
    # 檢查檔案是否存在
    if not os.path.exists(input_csv):
        print(f"錯誤：找不到主檔案 {input_csv}，請確認路徑。")
        return

    # 讀取主檔案
    try:
        try:
            df = pd.read_csv(input_csv, encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(input_csv, encoding='ms950')
        print(f"成功載入: {input_csv}")
    except Exception as e:
        print(f"錯誤：讀取檔案 {input_csv} 失敗。原因: {e}")
        return

    print("準備寫入獨立的 CSV 檔案...")

    for col in columns_list:
        if col not in df.columns:
            print(f"警告：欄位 '{col}' 不在 {input_csv} 中，已跳過。")
            continue
        
        try:
            # 1. 先移除空值 (NaN)
            valid_data = df[col].dropna()
            
            # 2. 將所有值都轉為字串 (以防有數字混入)
            s_series = valid_data.astype(str)

            # 3. 如果有設定分隔符號，才進行拆分
            if delimiter_regex:
                # *** 核心修改點 ***
                # 3a. 使用 .str.split() 根據多個分隔符號拆分
                df_split = s_series.str.split(delimiter_regex, expand=True)
                
                # 3b. 使用 .stack() 將所有欄位「堆疊」成一欄 (Series)
                s_stacked = df_split.stack()
            else:
                # 如果沒有分隔符號，就使用原始的 Series
                s_stacked = s_series
            
            # 4. 清理每個值前後多餘的空格
            s_cleaned = s_stacked.str.strip()
            
            # 5. 最後才取 .unique()
            unique_values = s_cleaned.unique()
            
            # 排序
            try:
                sorted_values = sorted(list(unique_values))
            except TypeError:
                sorted_values = list(unique_values)

            print(f"欄位 '{col}' (拆分後) 找到 {len(sorted_values)} 個不重複值。")
            
            # 轉換為 DataFrame
            df_unique = pd.DataFrame(sorted_values, columns=['UniqueValue'])
            
            # 6. 移除「空字串」 (例如 'A;;B' 或 'A編曲B' 拆分後可能會產生空值)
            df_unique = df_unique[df_unique['UniqueValue'] != '']
            
            df_unique['CanonicalName (請填標準名稱)'] = ''
            
            # 組合輸出檔名
            output_csv_name = f"20251029{output_prefix}_{col}.csv"
            
            # 寫入獨立的 CSV 檔案
            df_unique.to_csv(output_csv_name, index=False, encoding='utf-8-sig')
            
            print(f" -> 成功匯出至: {output_csv_name}")

        except Exception as e:
            print(f"錯誤：處理或寫入欄位 '{col}' 的 CSV 檔案失敗。原因: {e}")

    print("-----------------------------------")
    print(f"成功！已匯出所有 (已拆分) 不重複值清單 (共 {len(columns_list)} 個 CSV 檔案)。")
    print("請打開這些 CSV 檔案，開始 [步驟三：建立對照表]。")

# --- 3. 執行主程式 ---
if __name__ == "__main__":
    explore_unique_values_with_split(
        input_csv=master_file_path,
        columns_list=COLUMNS_TO_EXPLORE,
        output_prefix=review_output_prefix,
        delimiters=SPLIT_DELIMITERS
    )