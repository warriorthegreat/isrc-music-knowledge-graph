import pandas as pd
from thefuzz import process, fuzz
import os

# --- 設定區 ---
FILE_NAME ='authority_controlled.xlsx'  # <--- 請修改成你的 Excel 檔名
COLUMNS_TO_CHECK = ['表演者', '作詞者', '作曲者', '編曲者', '製作人', '製作公司']
SIMILARITY_THRESHOLD = 80  # 相似度門檻 (0-100)，建議先從 80 開始
# --------------

def run_authority_check():
    if not os.path.exists(FILE_NAME):
        print(f"錯誤：找不到檔案 '{FILE_NAME}'，請檢查檔名或路徑。")
        return

    print(f"正在讀取檔案：{FILE_NAME}...")
    df = pd.read_excel(FILE_NAME)

    # 1. 提取所有不重複的名字 (Flattening)
    all_names = set()
    for col in COLUMNS_TO_CHECK:
        if col in df.columns:
            # 取得該欄位非空的資料，轉字串
            data = df[col].dropna().astype(str)
            for entry in data:
                # 依分號拆分，去除空白，過濾掉空字串
                names = [n.strip() for n in entry.split(';') if n.strip()]
                all_names.update(names)
        else:
            print(f"警告：欄位 '{col}' 不在 Excel 中，已跳過。")

    unique_names_list = sorted(list(all_names))
    total_unique = len(unique_names_list)
    print(f"共偵測到 {total_unique} 個唯一人名/公司名。開始進行模糊比對...")

    # 2. 進行模糊比對
    results = []
    for i, name in enumerate(unique_names_list):
        # 顯示進度
        if i % 100 == 0 and i > 0:
            print(f"已處理 {i}/{total_unique} 個名稱...")

        # 只比對清單中位置在自己後面的項目，避免 A-B, B-A 重複比對
        remaining_names = unique_names_list[i+1:]
        
        # 使用 token_sort_ratio，這對於「周杰倫」與「周杰倫a」或「周杰倫;方文山」排序變動很有效
        matches = process.extract(name, remaining_names, limit=5, scorer=fuzz.token_sort_ratio)
        
        for target, score in matches:
            if score >= SIMILARITY_THRESHOLD:
                results.append({
                    "名稱 A": name,
                    "可能是同人的名稱 B": target,
                    "相似度分數": score
                })

    # 3. 產出報告
    if results:
        report_df = pd.DataFrame(results)
        report_df = report_df.sort_values(by="相似度分數", ascending=False)
        output_file = '人名權威檢查報告.xlsx'
        report_df.to_excel(output_file, index=False)
        print(f"\n檢查完成！發現 {len(results)} 組可疑重複。")
        print(f"報告已匯出至：{output_file}")
    else:
        print("\n檢查完成！未發現相似度高於門檻的項目。")

if __name__ == "__main__":
    run_authority_check()