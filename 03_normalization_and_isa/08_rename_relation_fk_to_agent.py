import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

def update_bridge_headers():
    bridge_tables = [
        'Table_C1_Performers.csv',
        'Table_C2_Lyricists.csv',
        'Table_C3_Composers.csv',
        'Table_C4_Arrangers.csv',
        'Table_C5_Producers.csv',
        'Table_C6_ProductionCompanies.csv'
    ]

    for file_name in bridge_tables:
        if os.path.exists(file_name):
            print(f"正在更新: {file_name} ...")
            df = pd.read_csv(file_name, encoding='utf-8-sig')

            if 'Entity_ID' in df.columns:
                df.rename(columns={'Entity_ID': 'Agent_ID'}, inplace=True)
                df.to_csv(file_name, index=False, encoding='utf-8-sig')
            else:
                print(f"提示：{file_name} 中找不到 Entity_ID 欄位。")
        else:
            print(f"警告：找不到檔案 {file_name}")

if __name__ == "__main__":
    update_bridge_headers()
