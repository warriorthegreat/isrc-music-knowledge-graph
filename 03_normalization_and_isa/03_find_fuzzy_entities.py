import pandas as pd
from rapidfuzz import process, fuzz
import os

# 強制切換到程式所在的資料夾
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def find_fuzzy_duplicates():
    print("🔍 正在加載實體總表進行模糊比對...")
    df = pd.read_excel('Table_C0_Entities.xlsx')
    names = df['名稱'].astype(str).tolist()
    ids = df['Entity_ID'].tolist()
    
    results = []
    processed = set()

    print("🚀 開始比對（這可能需要一點時間，請稍候）...")
    for i, name in enumerate(names):
        if name in processed: continue
        
        # 找出與當前名稱相似度超過 80% 的其他名稱
        # scorer=fuzz.token_sort_ratio 能有效處理「周杰倫」與「周杰倫 (Jay Chou)」這種情況
        matches = process.extract(name, names[i+1:], scorer=fuzz.token_sort_ratio, score_cutoff=80)
        
        for match_name, score, index in matches:
            results.append({
                '原始名稱': name,
                '原始ID': ids[i],
                '相似名稱': match_name,
                '相似ID': ids[index + i + 1],
                '相似度分數': round(score, 2),
                '是否合併? (請填 y)': ''
            })
            processed.add(match_name)

    if results:
        report_df = pd.DataFrame(results)
        report_df.to_excel('Potential_Duplicates.xlsx', index=False)
        print(f"\n✅ 掃描完成！發現 {len(results)} 組疑似重複。")
        print("📍 請打開 'Potential_Duplicates.xlsx'，在『是否合併?』欄位對確定的組合填入 'y' 並存檔。")
    else:
        print("\n✨ 恭喜！未發現明顯的模糊重複名稱。")

if __name__ == "__main__":
    find_fuzzy_duplicates()