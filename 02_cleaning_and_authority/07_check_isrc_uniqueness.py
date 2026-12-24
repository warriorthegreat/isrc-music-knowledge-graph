import pandas as pd

# 1. 讀取檔案
file_path = '權威控制後的總檔案.xlsx' # 請確保路徑正確
df = pd.read_excel(file_path)

# 2. 定義 ISRC 欄位名稱
isrc_col = 'ISRC編號'

# 3. 檢查總列數與唯一值數量
total_rows = len(df)
unique_isrc_count = df[isrc_col].nunique()

print(f"--- 基本統計 ---")
print(f"總列數：{total_rows}")
print(f"不重複的 ISRC 數量：{unique_isrc_count}")

# 4. 判斷並抓出重複值
if total_rows == unique_isrc_count:
    print("\n✅ 恭喜！ISRC 編號完全沒有重複，可以作為 Primary Key。")
else:
    print(f"\n❌ 警告：發現重複值！重複的列數共有 {total_rows - unique_isrc_count} 筆。")
    
    # 抓出所有重複出現的 ISRC 資料（包含所有重複的行，方便對比哪裡不同）
    duplicates = df[df.duplicated(subset=[isrc_col], keep=False)]
    
    # 依照 ISRC 排序，讓重複的列排在一起
    duplicates = duplicates.sort_values(by=isrc_col)
    
    # 5. 匯出重複清單供人工核對
    duplicates.to_excel('ISRC重複值報告.xlsx', index=False)
    print("已經將重複的資料匯出至 'ISRC重複異常報告.xlsx'，請打開核對。")
    
    # 預覽前幾筆重複
    print("\n重複資料預覽：")
    print(duplicates[[isrc_col, '專輯名稱', '曲目名稱']].head(10))