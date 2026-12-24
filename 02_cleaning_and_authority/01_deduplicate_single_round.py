import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

# --- 參數設定 ---
INPUT_CSV_FILE = '20251015第二輪資料完整版-gma_scraped_songs__final_output.csv'
OUTPUT_CLEANED_CSV_FILE = '20251015第二輪資料_cleaned.csv'

def remove_duplicate_rows():
    """
    讀取一個 CSV 檔案，移除完全重複的資料列，並儲存到新檔案。
    """
    if not os.path.exists(INPUT_CSV_FILE):
        print(f"錯誤：找不到來源檔案 '{INPUT_CSV_FILE}'")
        return

    print(f"正在讀取檔案: {INPUT_CSV_FILE}")
    try:
        df = pd.read_csv(INPUT_CSV_FILE)
    except Exception as e:
        print(f"讀取檔案時發生錯誤: {e}")
        return

    original_row_count = len(df)
    print(f"原始資料共有 {original_row_count} 筆。")

    df_cleaned = df.drop_duplicates()

    cleaned_row_count = len(df_cleaned)
    num_duplicates_removed = original_row_count - cleaned_row_count

    if num_duplicates_removed > 0:
        print(f"成功移除了 {num_duplicates_removed} 筆完全重複的資料。")
        print(f"清理後的資料剩下 {cleaned_row_count} 筆。")
    else:
        print("檢查完成，沒有發現任何完全重複的資料列。")

    try:
        df_cleaned.to_csv(OUTPUT_CLEANED_CSV_FILE, index=False, encoding='utf-8-sig')
        print(f"\n✅ 已將清理乾淨的資料儲存至檔案: {OUTPUT_CLEANED_CSV_FILE}")
    except Exception as e:
        print(f"\n❌ 儲存檔案失敗: {e}")

if __name__ == "__main__":
    remove_duplicate_rows()
