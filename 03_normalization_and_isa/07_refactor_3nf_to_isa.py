import pandas as pd
import os

def migrate_isa_entities():
    # 1. 設定路徑與檔名
    input_entities = 'Table_C0_Entities.csv'
    input_companies_ref = 'Table_C6_ProductionCompanies.csv'
    
    # 檢查檔案是否存在
    if not os.path.exists(input_entities) or not os.path.exists(input_companies_ref):
        print(f"錯誤：找不到 {input_entities} 或 {input_companies_ref}，請確認檔案位於同一目錄。")
        return

    print("正在讀取原始資料...")
    # 讀取 CSV (使用 utf-8-sig 以處理可能包含 BOM 的中文檔案)
    df_entities = pd.read_csv(input_entities, encoding='utf-8-sig')
    df_c6 = pd.read_csv(input_companies_ref, encoding='utf-8-sig')

    # 2. 擷取所有出現在 C6 (生產公司) 表中的 Entity_ID，並轉為集合以加快比對速度
    company_ids = set(df_c6['Entity_ID'].unique())

    # 3. 建立母表 Table_C0_Agents(就是copy一份input_entities)
    # 重新命名欄位名以符合新的 ERD 定義
    df_agents = df_entities.copy()
    df_agents.columns = ['Agent_ID', 'Name']
    
    # 核心邏輯：判定 Agent_Type
    # 如果 ID 在 C6 出現過 -> Company，否則 -> Person
    # 1. 判定 Agent_Type 的核心邏輯
    # .apply(lambda x: ...) 會像「走訪器」一樣，逐筆檢查 Agent_ID
    # x 代表當前那一筆 ID，若它在 company_ids 名單中，就貼上 'Company' 標籤，否則貼上 'Person'
    df_agents['Agent_Type'] = df_agents['Agent_ID'].apply(
        lambda x: 'Company' if x in company_ids else 'Person'
    )

    # 4. 建立子表 (Subtype Tables)
    # 依照 ISA 邏輯，子表僅需存放對應類型的 Agent_ID
    # [df_agents['Agent_Type'] == 'Person']：這是一個「過濾器」（或稱布林清單）
    # 它會產出像 [True, False, True...] 的通行證，只有 True (人) 的資料能通過濾網留下來
    
    # [['Agent_ID']]：使用雙中括號是為了保留「表格 (DataFrame)」的維度
    # 單括號會變成單純的資料線 (Series)，雙括號則確保匯出 CSV 時有正確的標題與結構
    df_persons = df_agents[df_agents['Agent_Type'] == 'Person'][['Agent_ID']]
    df_companies = df_agents[df_agents['Agent_Type'] == 'Company'][['Agent_ID']]

    # 5. 輸出新檔案
    try:
        df_agents.to_csv('Table_C0_Agents.csv', index=False, encoding='utf-8-sig')
        df_persons.to_csv('Table_C0a_Persons.csv', index=False, encoding='utf-8-sig')
        df_companies.to_csv('Table_C0b_Companies.csv', index=False, encoding='utf-8-sig')
        
        print("-" * 30)
        print("成功完成 ISA 資料遷移！")
        print(f"總代理數: {len(df_agents)}")
        print(f"分類為人 (Persons): {len(df_persons)}")
        print(f"分類為公司 (Companies): {len(df_companies)}")
        print("-" * 30)
    except Exception as e:
        print(f"寫入檔案時發生錯誤: {e}")

if __name__ == "__main__":
    migrate_isa_entities()