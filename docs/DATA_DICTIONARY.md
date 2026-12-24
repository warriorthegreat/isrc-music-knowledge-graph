# 資料字典與架構演進說明（3NF → ISA → Neo4j）

本文件說明 ISRC 金曲獎音樂知識圖譜的資料表設計、主外鍵（PK / FK）編碼規則、從第三正規化（3NF）演進至 ISA 繼承架構的設計動機，以及匯入 Neo4j 時的屬性對照表。

## 1. 架構演進動機：為什麼從 3NF 升級為 ISA？

在第一階段 3NF 拆分中，所有演出者、創作者與製作公司統一收錄於單一實體表 `Table_C0_Entities`（以 `:Entity` 匯入圖形資料庫）。但在進行社會網路分析時發現，**製作／發行公司（如唱片公司）往往連結上百首曲目，若與個人創作者混在同一層級，會在合作網路中形成人為的超級樞紐節點，扭曲創作者社群結構**。

因此第二階段引入資料庫設計中的 **ISA 繼承架構（Supertype / Subtype）**：
- **母類別 `:Agent`（`Table_C0_Agents.csv`）**：保留統一的代理者編號 `Agent_ID`，讓六大參與關係表維持一致的外鍵結構。
- **子類別 `:Person`（`Table_C0a_Persons.csv`）**：歌手、作詞、作曲、編曲、個人製作人。
- **子類別 `:Company`（`Table_C0b_Companies.csv`）**：曾出現於 `Table_C6_ProductionCompanies` 的製作／出品公司。

如此在 Neo4j 查詢時，即可透過 `:Person` 精準鎖定個人創作者合作網路，或視研究問題納入 `:Company` 進行產業鏈分析。

## 2. 編碼規則總覽

| 表格 | 主鍵欄位 (PK) | 編碼格式 | 範例 | 說明 |
| :--- | :--- | :--- | :--- | :--- |
| `Table_B_Albums` | `Album_ID` | `A` + 4 碼年份 + 3 碼流水號 | `A2023001` | 每張專輯唯一識別碼 |
| `Table_A_Tracks` | `Track_ID` | `T` + 4 碼年份 + 3 碼專輯號 + 2 碼曲序 | `T202300101` | 每首曲目唯一識別碼 |
| `Table_C0_Agents` | `Agent_ID` | `E` + 6 碼流水號 | `E000001` | 所有人名與公司名權威代碼（沿用原 `Entity_ID` 編號） |
| `Table_C1_Performers` | `P_ID` | `P` + 5 碼流水號 | `P00001` | 演唱／表演關聯紀錄 |
| `Table_C2_Lyricists` | `L_ID` | `L` + 5 碼流水號 | `L00001` | 作詞關聯紀錄 |
| `Table_C3_Composers` | `C_ID` | `C` + 5 碼流水號 | `C00001` | 作曲關聯紀錄 |
| `Table_C4_Arrangers` | `A_ID` | `A` + 5 碼流水號 | `A00001` | 編曲關聯紀錄 |
| `Table_C5_Producers` | `Pr_ID` | `Pr` + 5 碼流水號 | `Pr00001` | 個人製作人關聯紀錄 |
| `Table_C6_ProductionCompanies` | `Pr_com_ID` | `PC` + 5 碼流水號 | `PC00001` | 製作／出品公司關聯紀錄 |

## 3. CSV 欄位與 Neo4j 圖形模型對照表

### 節點（Nodes）

| Neo4j 標籤 | 來源 CSV | CSV 原始欄位 | Neo4j 屬性 (Property) | 資料型別 | 備註 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `:Agent` | `Table_C0_Agents.csv` | `Agent_ID` | `Agent_ID` | String (Unique) | 母節點主鍵 |
| `:Agent` | `Table_C0_Agents.csv` | `Name` | `Name` | String | 權威控制後標準名稱 |
| `:Agent` | `Table_C0_Agents.csv` | `Agent_Type` | `Agent_Type` | String | `Person` 或 `Company` |
| `:Person` | `Table_C0a_Persons.csv` | `Agent_ID` | （附加標籤） | Label | 掛載於對應 `:Agent` 節點 |
| `:Company` | `Table_C0b_Companies.csv` | `Agent_ID` | （附加標籤） | Label | 掛載於對應 `:Agent` 節點 |
| `:Album` | `Table_B_Albums.csv` | `Album_ID` | `Album_ID` | String (Unique) | 專輯主鍵 |
| `:Album` | `Table_B_Albums.csv` | `專輯名稱` | `Title` | String | 專輯名稱 |
| `:Album` | `Table_B_Albums.csv` | `年份` | `Year` | Integer | 透過 `toInteger()` 轉換 |
| `:Track` | `Table_A_Tracks.csv` | `Track_ID` | `Track_ID` | String (Unique) | 曲目主鍵 |
| `:Track` | `Table_A_Tracks.csv` | `曲目名稱` | `Title` | String | 曲目名稱 |
| `:Track` | `Table_A_Tracks.csv` | `錄製日期` | `Rec_Date` | Date | 透過 `date()` 轉為原生日期型別 |
| `:Track` | `Table_A_Tracks.csv` | `錄製長度`、`ISRC編號` | （預設未匯入） | String | 保留於 CSV，可視研究需要於 `import_all.cypher` 2-2 補上 |

### 關係（Relationships）

| 關係類型 | 方向 | 來源 CSV | 連結鍵 |
| :--- | :--- | :--- | :--- |
| `:BELONGS_TO` | `(:Track)-[:BELONGS_TO]->(:Album)` | `Table_A_Tracks.csv` | `Track_ID` → `Album_ID` |
| `:PERFORMED` | `(:Agent)-[:PERFORMED]->(:Track)` | `Table_C1_Performers.csv` | `Agent_ID` → `Track_ID` |
| `:LYRICIZED` | `(:Agent)-[:LYRICIZED]->(:Track)` | `Table_C2_Lyricists.csv` | `Agent_ID` → `Track_ID` |
| `:COMPOSED` | `(:Agent)-[:COMPOSED]->(:Track)` | `Table_C3_Composers.csv` | `Agent_ID` → `Track_ID` |
| `:ARRANGED` | `(:Agent)-[:ARRANGED]->(:Track)` | `Table_C4_Arrangers.csv` | `Agent_ID` → `Track_ID` |
| `:PRODUCED` | `(:Agent)-[:PRODUCED]->(:Track)` | `Table_C5_Producers.csv` | `Agent_ID` → `Track_ID` |
| `:PRODUCTION_COMPANY` | `(:Agent)-[:PRODUCTION_COMPANY]->(:Track)` | `Table_C6_ProductionCompanies.csv` | `Agent_ID` → `Track_ID` |

## 4. 完整資料集規模與範例資料集對照

- **完整研究資料集（私有，不隨公開儲存庫釋出）**：共 **4,433 首曲目**，涵蓋 **30 個年份**（ISRC 錄製年份）。
- **公開範例資料集（`sample_data/`）**：精選 **20 首曲目**、**5 張專輯**（`AAA`、`OUTCOMES 結果論`、`QUEENDOM`、`Qrasun 格拉孫`、`Suí 水`，均為 2025 年金曲入圍專輯）、**47 個代理者（42 位個人 `:Person` + 5 家製作公司 `:Company`）** 以及 **191 筆六大參與關係**，所有外鍵與 ISO 日期皆通過 100% 完整性檢核，可直接匯入 Neo4j 展示與驗證。
