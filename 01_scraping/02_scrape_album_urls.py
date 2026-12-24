import time
import re
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ---------- 工具函式 ----------
def norm(s: str) -> str:
    """欄名正規化：去空白、換行、全形空格"""
    if s is None:
        return ""
    return str(s).replace("\ufeff", "").replace("\n","").replace(" ","").replace("　","").strip()

def clean_text(text: str) -> str:
    """清理書名號、頭尾空格、• 換成 。"""
    text = str(text).replace("《", "").replace("》", "").replace("•", "。")
    return re.sub(r"^[\s\u3000]+|[\s\u3000]+$", "", text)

def detect_header_row(df_raw: pd.DataFrame) -> int:
    """偵測哪一列是標題列（包含「專輯」與「作者」）"""
    for i in range(min(10, len(df_raw))):
        row = "".join([str(x) for x in df_raw.iloc[i].tolist()])
        if "專輯" in row and "作者" in row:
            return i
    return 0

# ---------- 主程式 ----------
def main():
    # === 1) 讀取 Excel，偵測 header ===
    xls = "20250928_final_金曲獎提名歌曲名單.xlsx"
    sheet = "最佳專輯"

    df_raw = pd.read_excel(xls, sheet_name=sheet, header=None)
    header_row = detect_header_row(df_raw)

    df = pd.read_excel(xls, sheet_name=sheet, header=header_row)
    df.columns = [norm(c) for c in df.columns]

    # 補齊年份/獎項
    df["年份"] = df["年份"].ffill()
    df["獎項"] = df["獎項"].ffill()
    df = df[df["專輯名稱"].notna()]

    # 清理資料
    df["專輯名稱"] = df["專輯名稱"].apply(clean_text)
    df["作者"] = df["作者"].apply(clean_text)

    total = len(df)

    # === 2) 啟動 Selenium (headless) ===
    options = webdriver.ChromeOptions()
    # options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.implicitly_wait(5)

    base_url = "https://isrc.ncl.edu.tw/C200/C200"
    driver.get(base_url)
    time.sleep(2)

    # 進階查詢
    driver.find_element(By.ID, "v-pills-profile-tab").click()
    time.sleep(1)

    results = []

    # === 3) 逐筆查詢 ===
    for idx, row in df.iterrows():
        year, award, album, author = row["年份"], row["獎項"], row["專輯名稱"], row["作者"]
        percent = (idx + 1) / total * 100
        print(f"[{idx+1}/{total}] ({percent:.1f}%) 查詢：{year} {award} | {album} / {author}")

        # 專輯名稱
        Select(driver.find_element(By.ID, "albumField1")).select_by_value("NAME")
        kw1 = driver.find_element(By.ID, "albumKeyword1")
        kw1.clear(); kw1.send_keys(album)

        # 作者
        Select(driver.find_element(By.ID, "albumField2")).select_by_value("ACTION")
        kw2 = driver.find_element(By.ID, "albumKeyword2")
        kw2.clear(); kw2.send_keys(author)

        # --- 正確的查詢流程 ---
        try:
            # 確認按鈕存在
            btn = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "button[data-action='C20003']"))
            )
            # 用 JS click 確保不被擋住
            driver.execute_script("arguments[0].click();", btn)

            # ✅ 查詢之後，等 loading 遮罩消失
            WebDriverWait(driver, 15).until_not(
                EC.presence_of_element_located((By.CLASS_NAME, "swal2-container"))
            )

        except Exception as e:
            print(f"⚠️ 查詢按鈕點擊失敗：{e}")
            results.append({
                "年份": year, "獎項": award, "專輯名稱": album, "作者": author, "網址": "no result"
            })
            continue

        time.sleep(2)

        album_url = "no result"

        # 嘗試從結果表找「與 album 完全相同」的連結
        try:
            links = driver.find_elements(By.CSS_SELECTOR, "tbody tr td:nth-child(3) a")
            for link in links:
                if link.text.strip() == album:
                    before = set(driver.window_handles)
                    link.click()
                    time.sleep(2)

                    after = list(set(driver.window_handles) - before)
                    if after:
                        driver.switch_to.window(after[0])
                        album_url = driver.current_url
                        driver.close()
                        driver.switch_to.window(list(before)[0])
                    break
        except Exception as e:
            print(f"⚠️ 結果解析失敗：{e}")

        results.append({
            "年份": year,
            "獎項": award,
            "專輯名稱": album,
            "作者": author,
            "網址": album_url
        })

        # 清空輸入框
        driver.find_element(By.ID, "albumKeyword1").clear()
        driver.find_element(By.ID, "albumKeyword2").clear()
        time.sleep(1)

    driver.quit()

    # === 4) 輸出結果 ===
    pd.DataFrame(results).to_excel("20250930album_urls_final.xlsx", index=False)
    print("🎉 正式版完成 → 20250930album_urls_final.xlsx")

if __name__ == "__main__":
    main()
