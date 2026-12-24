// ============================================================================
// ISRC 金曲獎音樂知識圖譜 — Neo4j 完整建置與匯入腳本 (ISA 架構)
// ============================================================================
// 使用前提：
//   請將 sample_data/02_neo4j_import_csv/（或完整資料集）中的所有 CSV 檔案
//   複製到 Neo4j 資料庫的 import/ 目錄中，再於 Neo4j Browser 分段執行。
// ============================================================================

// ----------------------------------------------------------------------------
// 0. 清空既有資料（僅在全新重跑時執行）
// ----------------------------------------------------------------------------
MATCH (n) DETACH DELETE n;

// ----------------------------------------------------------------------------
// 0-1. 建立唯一性約束與索引（加速後續 MERGE 與關聯比對）
// ----------------------------------------------------------------------------
CREATE CONSTRAINT agent_id_unique IF NOT EXISTS
FOR (a:Agent) REQUIRE a.Agent_ID IS UNIQUE;

CREATE CONSTRAINT album_id_unique IF NOT EXISTS
FOR (al:Album) REQUIRE al.Album_ID IS UNIQUE;

CREATE CONSTRAINT track_id_unique IF NOT EXISTS
FOR (t:Track) REQUIRE t.Track_ID IS UNIQUE;

// ----------------------------------------------------------------------------
// 1. 建立 Agents 節點與雙子標籤（Person / Company）
// ----------------------------------------------------------------------------
// 1-1. 匯入所有 Agents 母節點
LOAD CSV WITH HEADERS FROM 'file:///Table_C0_Agents.csv' AS row
CREATE (a:Agent {
    Agent_ID: row.Agent_ID,
    Name: row.Name,
    Agent_Type: row.Agent_Type
});

// 1-2. 貼上 Person 子標籤
LOAD CSV WITH HEADERS FROM 'file:///Table_C0a_Persons.csv' AS row
MATCH (a:Agent {Agent_ID: row.Agent_ID})
SET a:Person;

// 1-3. 貼上 Company 子標籤
LOAD CSV WITH HEADERS FROM 'file:///Table_C0b_Companies.csv' AS row
MATCH (a:Agent {Agent_ID: row.Agent_ID})
SET a:Company;

// ----------------------------------------------------------------------------
// 2. 建立專輯（Album）、曲目（Track）與所屬關係（BELONGS_TO）
// ----------------------------------------------------------------------------
// 2-1. 匯入專輯
LOAD CSV WITH HEADERS FROM 'file:///Table_B_Albums.csv' AS row
CREATE (al:Album {
    Album_ID: row.Album_ID,
    Title: row.專輯名稱,
    Year: toInteger(row.年份)
});

// 2-2. 匯入曲目並建立 BELONGS_TO 關係
// 備註：若未來需分析曲長或外部串接 ISRC，可於下方 CREATE 補上：
//       Duration: row.錄製長度, ISRC: row.ISRC編號
LOAD CSV WITH HEADERS FROM 'file:///Table_A_Tracks.csv' AS row
CREATE (t:Track {
    Track_ID: row.Track_ID,
    Title: row.曲目名稱,
    Rec_Date: date(row.錄製日期)
})
WITH t, row
MATCH (al:Album {Album_ID: row.Album_ID})
MERGE (t)-[:BELONGS_TO]->(al);

// ----------------------------------------------------------------------------
// 3. 建立六大參與關係（C1–C6）
// ----------------------------------------------------------------------------
// C1: 演唱／表演者
LOAD CSV WITH HEADERS FROM 'file:///Table_C1_Performers.csv' AS row
MATCH (a:Agent {Agent_ID: row.Agent_ID})
MATCH (t:Track {Track_ID: row.Track_ID})
MERGE (a)-[:PERFORMED]->(t);

// C2: 作詞者
LOAD CSV WITH HEADERS FROM 'file:///Table_C2_Lyricists.csv' AS row
MATCH (a:Agent {Agent_ID: row.Agent_ID})
MATCH (t:Track {Track_ID: row.Track_ID})
MERGE (a)-[:LYRICIZED]->(t);

// C3: 作曲者
LOAD CSV WITH HEADERS FROM 'file:///Table_C3_Composers.csv' AS row
MATCH (a:Agent {Agent_ID: row.Agent_ID})
MATCH (t:Track {Track_ID: row.Track_ID})
MERGE (a)-[:COMPOSED]->(t);

// C4: 編曲者
LOAD CSV WITH HEADERS FROM 'file:///Table_C4_Arrangers.csv' AS row
MATCH (a:Agent {Agent_ID: row.Agent_ID})
MATCH (t:Track {Track_ID: row.Track_ID})
MERGE (a)-[:ARRANGED]->(t);

// C5: 製作人
LOAD CSV WITH HEADERS FROM 'file:///Table_C5_Producers.csv' AS row
MATCH (a:Agent {Agent_ID: row.Agent_ID})
MATCH (t:Track {Track_ID: row.Track_ID})
MERGE (a)-[:PRODUCED]->(t);

// C6: 製作／出品公司
LOAD CSV WITH HEADERS FROM 'file:///Table_C6_ProductionCompanies.csv' AS row
MATCH (a:Agent {Agent_ID: row.Agent_ID})
MATCH (t:Track {Track_ID: row.Track_ID})
MERGE (a)-[:PRODUCTION_COMPANY]->(t);

// ----------------------------------------------------------------------------
// 4. 匯入結果驗證
// ----------------------------------------------------------------------------
// 完整資料集預期：Total_Tracks = 4433, Years_Covered = 30
// 20 首範例資料集預期：Total_Tracks = 20
MATCH (t:Track)
RETURN count(t) AS Total_Tracks,
       count(DISTINCT t.Rec_Date.year) AS Years_Covered;

MATCH (a:Agent)
RETURN a.Agent_ID, a.Name, a.Agent_Type, labels(a) AS Labels
LIMIT 10;
