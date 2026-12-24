// ============================================================================
// ISRC 音樂知識圖譜 — 常用驗證與合作網路分析 Cypher 查詢範例
// ============================================================================

// 1. 檢視各類節點與關係數量總覽
MATCH (n)
RETURN labels(n) AS NodeLabels, count(*) AS Count
ORDER BY Count DESC;

MATCH ()-[r]->()
RETURN type(r) AS RelType, count(*) AS Count
ORDER BY Count DESC;

// 2. 檢視單一專輯的完整創作班底子圖（適合在 Neo4j Browser 視覺化展示）
MATCH path = (a:Agent)-[r]->(t:Track)-[:BELONGS_TO]->(al:Album)
WITH al, collect(path) AS paths
LIMIT 1
UNWIND paths AS p
RETURN p;

// 3. 找出跨職務（一人身兼多職）的創作者排行
MATCH (p:Person)-[r]->(t:Track)
WITH p, collect(DISTINCT type(r)) AS roles, count(DISTINCT t) AS track_count
WHERE size(roles) >= 2
RETURN p.Name AS Creator, roles AS Roles, size(roles) AS RoleCount, track_count AS TrackCount
ORDER BY RoleCount DESC, TrackCount DESC
LIMIT 20;

// 4. 創作者（僅 :Person，排除 :Company）共同參與同一首曲目的合作排行
MATCH (p1:Person)-[:PERFORMED|LYRICIZED|COMPOSED|ARRANGED|PRODUCED]->(t:Track)
      <-[:PERFORMED|LYRICIZED|COMPOSED|ARRANGED|PRODUCED]-(p2:Person)
WHERE p1.Agent_ID < p2.Agent_ID
RETURN p1.Name AS Person_A,
       p2.Name AS Person_B,
       count(DISTINCT t) AS Shared_Tracks,
       collect(DISTINCT t.Title) AS Track_List
ORDER BY Shared_Tracks DESC
LIMIT 20;

// 5. 依專輯年份篩選（例如 2020–2024）檢視單模合作邊表（Person-Person）
MATCH (p1:Person)-[:PERFORMED|LYRICIZED|COMPOSED|ARRANGED|PRODUCED]->(t:Track)-[:BELONGS_TO]->(al:Album),
      (p2:Person)-[:PERFORMED|LYRICIZED|COMPOSED|ARRANGED|PRODUCED]->(t)
WHERE al.Year >= 2020 AND al.Year <= 2024 AND p1.Agent_ID < p2.Agent_ID
WITH p1, p2, count(DISTINCT t) AS weight, collect(DISTINCT t.Title) AS track_titles
RETURN p1.Agent_ID AS source,
       p2.Agent_ID AS target,
       p1.Agent_ID + '_' + p2.Agent_ID AS id,
       weight,
       reduce(s = '', title IN track_titles | CASE WHEN s = '' THEN title ELSE s + ' | ' + title END) AS tracks
ORDER BY weight DESC;
