# ISRC 金曲獎音樂知識圖譜建置管線（ISRC Music Knowledge Graph Pipeline）

本專案紀錄如何將國家圖書館 **ISRC 國際標準錄音錄影資料代碼系統** 的金曲獎入圍歌曲資料，經過 **四輪網頁爬取 → 去重與人機協作權威控制 → 第三正規化（3NF）九表拆分 → ISA 繼承架構重構**，最終匯入 **Neo4j 圖形資料庫** 進行創作者合作網路分析的完整可重現管線。

> **資料公開說明**：完整研究資料集（共 **4,433 首曲目**、涵蓋 **30 個年份**）屬自行爬取與人工權威整理成果，不隨本公開儲存庫釋出。本專案於 `sample_data/` 提供 **20 首曲目、5 張專輯、47 位代理者（42 位創作者 + 5 家製作公司）、191 筆六大參與關係** 的關聯完整範例資料集，可供直接匯入 Neo4j 重現建圖與查詢流程。

## 專案背景與分工

這是我協助臺大 SNA Lab 完成的資料工作，不是我個人的研究。

- **我負責：** 主導資料爬取、權威控制架構、資料庫設計，並逐筆複核人名。
- **大學生助理：** 協助填寫第一版標準名稱。
- **AI 協作：** 權威控制的架構先與 Gemini 討論，再由我決定流程。相似人名只由程式列為候選，是否合併由人判斷。

## 專案目錄結構

- `README.md`：本操作說明書與完整流程指南
- `requirements.txt`：Python 執行環境與第三方套件清單
- `.gitignore`：排除私有完整資料、Neo4j 憑證與暫存檔
- `docs/DATA_DICTIONARY.md`：資料字典、PK/FK 編碼規則、3NF → ISA 設計動機與 Neo4j 屬性對照
- `01_scraping/`：國家圖書館 ISRC 四輪爬蟲腳本
- `02_cleaning_and_authority/`：去重、多值斷詞探索、權威控制 QA 與批次替換腳本
- `03_normalization_and_isa/`：3NF 九表拆分、外鍵驗證、模糊去重合併、複合實體拆解與 ISA 重構腳本
- `04_neo4j/`：Neo4j 整合建置腳本（`import_all.cypher`）與常用分析查詢（`sample_queries.cypher`）
- `sample_data/`：20 首關聯完整的公開展示資料
  - `01_raw_sample/sample_authority_controlled_20_tracks.csv`：權威控制後總表範例（20 筆）
  - `02_neo4j_import_csv/`：可直接匯入 Neo4j 的 11 張 ISA 標準 CSV 檔

## 快速體驗（使用 20 首範例資料直接建置 Neo4j 圖譜）

若只想直接驗證圖形資料庫架構與查詢功能，不需重跑爬蟲：

1. 開啟 Neo4j Desktop 或本機 Neo4j 實例，找到該資料庫的 `import/` 資料夾。
2. 將 `sample_data/02_neo4j_import_csv/` 內的 **11 個 CSV 檔案** 複製到 Neo4j 的 `import/` 目錄中。
3. 在 Neo4j Browser 開啟 `04_neo4j/import_all.cypher`，依序執行區塊 `0` 至 `4`。
4. 執行完成後，步驟 `4` 應回傳 `Total_Tracks = 20`，接著即可執行 `04_neo4j/sample_queries.cypher` 檢視專輯創作子圖與創作者跨職／合作排行。

## 完整四階段執行手冊

### 環境準備

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> 所有腳本皆已改為相對路徑執行（自動定位至各自所在資料夾），執行前請將該步驟所需的輸入檔置於同目錄下或依需求調整檔名參數。

### 階段一：ISRC 資料爬取（`01_scraping/`）

以歷屆金曲獎入圍名單（最佳專輯與年度最佳歌曲）為起點，透過 Selenium（Chrome Headless）分四輪補抓國家圖書館 ISRC 系統：

| 順序 | 腳本名稱 | 用途說明 | 主要輸入 / 輸出 |
| :--- | :--- | :--- | :--- |
| 1-1 | `01_scrape_album_metadata.py` | 依「專輯名稱 + 發行單位」進階查詢抓專輯清單 | 輸入：金曲獎名單 `.xlsx` → 輸出：`album_results_*.xlsx` |
| 1-2 | `02_scrape_album_urls.py` | 依「專輯名稱 + 作者」精準比對並抓專輯詳情頁網址 | 輸入：金曲獎名單 `.xlsx` → 輸出：`album_urls_final.xlsx` |
| 1-3 | `03_scrape_tracks_by_album_url.py` | 進入專輯頁 `#songsTable` 逐曲抓取 15 個完整欄位 | 輸入：專輯網址 `.xlsx` → 輸出：各輪曲目明細 `.csv` |
| 1-4 | `04_scrape_tracks_by_isrc.py` | 針對前兩輪漏抓專輯與單曲，改用 ISRC 編號直查補漏 | 輸入：含 ISRC 欄位 `.xlsx` → 輸出：補抓曲目 `.csv` |

### 階段二：去重、清理與人機協作權威控制（`02_cleaning_and_authority/`）

將多輪爬蟲結果合併去重，並針對 **表演者、作詞者、作曲者、編曲者、製作人、製作公司** 六大欄位進行人名與公司名標準化：

| 順序 | 腳本名稱 | 用途說明 | 關鍵處理邏輯 |
| :--- | :--- | :--- | :--- |
| 2-1 | `01_deduplicate_single_round.py` | 單輪爬蟲檔去重 | `drop_duplicates()` 移除完全重複列 |
| 2-2 | `02_merge_and_deduplicate.py` | 合併四輪資料並總去重 | 垂直合併四輪檔案並輸出主檔（之後可人工清除異常斷詞標點） |
| 2-3 | `03_extract_authority_lists.py` | 拆解「一格多人」並產出 6 份權威檢核表 | 依 14 種中英文標點與 `即興、原曲、編創` 拆分（不拆單一空白以保護英文姓名） |
| — | *人工步驟* | 大學生助理填寫初版，再由作者逐筆複核 | 原則：無異體／別名者留白，需統一者於 `CanonicalName` 填標準名稱 |
| 2-4 | `04_qa_authority_tables.py` | 權威表品質檢核 | 產出 `QA_report.xlsx`，抓出「冗餘填寫」與「跨檔案標準不一」衝突 |
| 2-5 | `05_apply_authority_replace.py` | 批次權威替換 | 逐格執行「拆分 → 查表替換 → 格內去重 → 統一以 `;` 重組」 |
| 2-6 | `06_fuzzy_check_names.py` | 二次模糊人名查重 | `thefuzz`（`token_sort_ratio >= 80`）產出疑似異體清單 |
| 2-7 | `07_check_isrc_uniqueness.py` | ISRC 主鍵唯一性檢查 | 輸出重複 ISRC 報告供人工核對 |

### 階段三：3NF 九表拆分、實體精修與 ISA 重構（`03_normalization_and_isa/`）

解決「一格多人」與「一人多職」的多對多關係，並將製作公司與個人創作者區隔為 ISA 繼承結構：

| 順序 | 腳本名稱 | 用途說明 | 關鍵產出 |
| :--- | :--- | :--- | :--- |
| 3-1 | `01_split_to_3nf.py` | 單表拆為 3NF 九張表並自動清理日期格式 | `Table_A_Tracks`、`Table_B_Albums`、`Table_C0_Entities`、`Table_C1` ~ `C6` |
| 3-2 | `02_validate_3nf_integrity.py` | 外鍵與格式完整性自動驗證 | 檢核 `Album_ID`、`Entity_ID` 參照完整、無 `1970-01-01` 與 `.0` 異常 |
| 3-3 | `03_find_fuzzy_entities.py` | 對 C0 實體總表跑模糊查重 | `rapidfuzz`（門檻 80）輸出 `Potential_Duplicates.xlsx` |
| 3-4 | `04_merge_fuzzy_entities.py` | 依人工標記 `y` 執行跨表 ID 合併 | 更新 C1–C6 外鍵、清理 C0 並留存 `_backup.xlsx` |
| 3-5 | `05_apply_manual_merges.py` | 依人工清冊 `Fix_List.xlsx` 再做精準合併 | 全域替換舊 ID → 新 ID 並同步名稱 |
| 3-6 | `06_split_composite_entities.py` | 依 `Split_List.xlsx` 拆解黏在同一格的複合實體 | 為新成員核發 `E` 碼、展開 C1–C6 多列並移除舊複合 ID |
| 3-7 | `07_refactor_3nf_to_isa.py` | 3NF 升級為 ISA 繼承架構 | 依 C6 區分並輸出 `Table_C0_Agents`、`Table_C0a_Persons`、`Table_C0b_Companies` |
| 3-8 | `08_rename_relation_fk_to_agent.py` | 統一中介表外鍵欄名 | 將 C1–C6 的 `Entity_ID` 更名為 `Agent_ID` |

### 階段四：匯入 Neo4j 與圖形分析（`04_neo4j/`）

執行 `04_neo4j/import_all.cypher` 即可建立完整知識圖譜（詳見 `docs/DATA_DICTIONARY.md`），並可透過 `04_neo4j/sample_queries.cypher` 進行：
- 節點與關係數量總覽驗證
- 單一專輯完整創作班底子圖檢視
- 跨職務（一人身兼多職）創作者排行
- 排除 `:Company` 後的純創作者（`:Person`）共同參與曲目網路分析

## 實作避坑註記

- **Neo4j `date()` 型別檢查**：執行 `import_all.cypher` 步驟 2-2 時，`Table_A_Tracks.csv` 的 `錄製日期` 須為合法 ISO 格式（`YYYY-MM-DD`）；若原始資料含空值或異常年份，匯入前應先清查（本專案提供的 20 首範例檔皆已通過檢查）。
- **未匯入欄位保留**：`Table_A_Tracks.csv` 內仍保留 `錄製長度` 與 `ISRC編號`，若後續研究需要，於 `import_all.cypher` 步驟 2-2 的 `CREATE (t:Track { ... })` 補上 `Duration: row.錄製長度, ISRC: row.ISRC編號` 即可。
- **機密保護**：若使用 Neo4j AuraDB，切勿將含連線帳密的 `Neo4j-*.txt` 檔提交至版本控制（已於 `.gitignore` 預設排除）。
