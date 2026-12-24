import pandas as pd
import os
import re

# --- 1. 設定區 ---

# 1.1 輸入檔案：主檔名 (Excel 格式)
input_master_file = 'ISRC音樂資料原始檔.xlsx'

# 1.2 輸出檔案：處理完畢後的乾淨檔案
output_file = 'authority_controlled.csv'

# 1.3 對照表的前綴
review_prefix = 'authority_review_20251130'

# 1.4 我們要處理的欄位
TARGET_COLUMNS = [
    '表演者', '作詞者', '作曲者', '編曲者', '製作人', '製作公司'
]

# 1.5 分隔符號
# 包含全形標點、特殊符號
SPLIT_DELIMITERS = [
    '、', ',', '，', '/', ';', '+', '|', 
    '即興', '原曲', '編創',
    '﹔',  # 全形/特殊分號
    '｜',  # 全形管道符號
    '／',  # 全形斜線
    '&'    # AND 符號
]

# 1.6 重組時的標準分隔符號 (替換後用分號串接)
JOIN_DELIMITER = ';'

# --- 2. 核心函式 ---

def load_authority_dict_from_excel(column_name, script_dir):
    """
    讀取 Excel 對照表，並回傳字典。
    """
    file_name_xlsx = f"{review_prefix}{column_name}.xlsx"
    path_xlsx = os.path.join(script_dir, file_name_xlsx)
    
    file_name_xls = f"{review_prefix}{column_name}.xls"
    path_xls = os.path.join(script_dir, file_name_xls)

    target_path = None
    engine = None
    
    if os.path.exists(path_xlsx):
        target_path = path_xlsx
        engine = 'openpyxl'
        print(f"  [載入] 對照表：{file_name_xlsx}")
    elif os.path.exists(path_xls):
        target_path = path_xls
        print(f"  [載入] 對照表：{file_name_xls}")
    else:
        print(f"  [跳過] 找不到對照表：{file_name_xlsx}")
        return None
    
    try:
        # 讀取 Excel，強制轉字串
        df = pd.read_excel(target_path, engine=engine, dtype=str)
        
        if 'UniqueValue' not in df.columns or 'CanonicalName (請填標準名稱)' not in df.columns:
            print(f"  [錯誤] 欄位名稱不正確，跳過。")
            return None

        # 清理空格
        df['UniqueValue'] = df['UniqueValue'].fillna('').str.strip()
        df['CanonicalName (請填標準名稱)'] = df['CanonicalName (請填標準名稱)'].fillna('').str.strip()
        
        # 建立字典
        mapping_dict = {}
        for _, row in df.iterrows():
            k = row['UniqueValue']
            v = row['CanonicalName (請填標準名稱)']
            if k:
                mapping_dict[k] = v if v else k
        
        print(f"  [成功] 載入 {len(mapping_dict)} 筆規則。")
        return mapping_dict
        
    except Exception as e:
        print(f"  [失敗] 讀取對照表失敗: {e}")
        return None

def clean_and_replace_cell(cell_value, mapping_dict, regex_pattern):
    """
    單一儲存格處理：拆分 -> 查表 -> 去重 -> 重組
    """
    if pd.isna(cell_value) or str(cell_value).strip() == '':
        return None
    
    text = str(cell_value)
    
    # 1. 拆分
    if regex_pattern:
        parts = re.split(regex_pattern, text)
    else:
        parts = [text]
        
    cleaned_parts = []
    for part in parts:
        p = part.strip()
        if not p: continue
            
        # 2. 查表替換
        standard_name = mapping_dict.get(p, p)
        
        # 3. 去重與收集
        if standard_name and standard_name not in cleaned_parts:
            cleaned_parts.append(standard_name)
            
    if not cleaned_parts:
        return None
        
    # 4. 重組
    return JOIN_DELIMITER.join(cleaned_parts)

# --- 3. 主程式 ---

def run_batch_replacement():
    print("--- [步驟四] 批次權威控制替換 (完整符號版) 開始 ---")
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 1. 讀取主檔案
    master_path = os.path.join(script_dir, input_master_file)
    if not os.path.exists(master_path):
        print(f"錯誤：找不到主檔案 {input_master_file}")
        print(f"請確認檔案是否在：{script_dir}")
        return

    print(f"正在讀取主檔案：{input_master_file} (這可能需要幾秒鐘)...")
    try:
        df_master = pd.read_excel(master_path, engine='openpyxl', dtype=str)
        print(f"成功載入主檔案，共 {len(df_master)} 筆資料。")
    except Exception as e:
        print(f"讀取主檔案失敗: {e}")
        return

    # 準備 Regex (自動處理特殊符號轉義)
    if SPLIT_DELIMITERS:
        # 使用 re.escape 確保 + | & 這些符號被正確視為文字，而不是正則指令
        regex_pattern = '|'.join([re.escape(d) for d in SPLIT_DELIMITERS])
    else:
        regex_pattern = None

    # 2. 逐一處理每個欄位
    for col in TARGET_COLUMNS:
        print(f"\n正在處理欄位: [{col}] ...")
        
        if col not in df_master.columns:
            print(f"  警告：主檔案中沒有 {col} 欄位，跳過。")
            continue
            
        # 載入對照表
        mapping = load_authority_dict_from_excel(col, script_dir)
        
        if not mapping:
            print("  無法建立對照字典，跳過此欄位。")
            continue
            
        # 執行替換
        df_master[col] = df_master[col].fillna('').astype(str)
        
        original_values = df_master[col].copy()
        df_master[col] = df_master[col].apply(
            lambda x: clean_and_replace_cell(x, mapping, regex_pattern)
        )
        
        changed_count = (original_values != df_master[col]).sum()
        print(f"  欄位 [{col}] 處理完成，共修正了 {changed_count} 格資料。")

    # 3. 匯出結果
    output_path = os.path.join(script_dir, output_file)
    print("\n-----------------------------------")
    print("正在匯出結果...")
    try:
        df_master.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"成功！清理後的檔案已儲存為: {output_file}")
        print("檢查重點：請確認像 'A & B' 或 'A／B' 這樣的資料是否已正確拆分為 'A;B'。")
        
    except Exception as e:
        print(f"匯出失敗: {e}")

if __name__ == "__main__":
    run_batch_replacement()