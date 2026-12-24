import time
import pandas as pd
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import Select
from webdriver_manager.chrome import ChromeDriverManager

def clean_album_name(name: str) -> str:
    """
    去掉專輯名稱中的《》，並清除頭尾的全形/半形空格
    """
    name = str(name).replace("《", "").replace("》", "")
    # 去掉頭尾的全形/半形空格
    name = re.sub(r"^[\s\u3000]+|[\s\u3000]+$", "", name)
    return name

def main():
    # === 1. 讀取 Excel 指定分頁 ===
    df = pd.read_excel("金曲獎提名歌曲名單.xlsx", sheet_name="最佳專輯", header=1)
    df = df.fillna(method="ffill")  # 填補 NaN（年份/獎項用）
    df = df[df["專輯名稱"].notna()]  # 只取有專輯名稱的列

    # === 2. 啟動瀏覽器 (headless) ===
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")        # 背景執行，不開視窗
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    base_url = "https://isrc.ncl.edu.tw/C200/C200"

    # 儲存所有結果
    all_rows = []

    # === 3. 逐列讀取 Excel，抓取資料 ===
    for _, row in df.iterrows():
        year = row["年份"]
        award = row["獎項"]

        # 專輯名稱清理
        album_name = clean_album_name(row["專輯名稱"])
        sent_com = str(row["發行單位"]).strip()

        print(f"正在處理：{year} - {award} - {album_name} / {sent_com}")

        driver.get(base_url)
        time.sleep(2)

        # === 進階查詢 Tab ===
        adv_tab = driver.find_element(By.ID, "v-pills-profile-tab")
        adv_tab.click()
        time.sleep(1)

        # 第一個下拉選單選「專輯名稱」
        select1 = Select(driver.find_element(By.ID, "albumField1"))
        select1.select_by_value("NAME")

        # 第二個下拉選單選「專輯發行公司」
        select2 = Select(driver.find_element(By.ID, "albumField2"))
        select2.select_by_value("SENT_COM")

        # 輸入專輯名稱 + 發行單位
        keyword1 = driver.find_element(By.ID, "albumKeyword1")
        keyword1.clear()
        keyword1.send_keys(album_name)

        keyword2 = driver.find_element(By.ID, "albumKeyword2")
        keyword2.clear()
        keyword2.send_keys(sent_com)

        # 按下查詢按鈕
        search_btn = driver.find_element(By.CSS_SELECTOR, "button[data-action='C20003']")
        search_btn.click()
        time.sleep(3)

        # === 4. 處理查詢結果 ===
        has_result = False  # 標記是否有資料

        while True:
            time.sleep(2)
            rows = driver.find_elements(By.CSS_SELECTOR, "tbody tr")

            if rows:
                has_result = True

            for r in rows:
                cols = r.find_elements(By.TAG_NAME, "td")
                if len(cols) >= 9:
                    all_rows.append({
                        "年份": year,
                        "獎項": award,
                        "專輯序號": cols[1].text.strip(),
                        "專輯名稱(頁面)": cols[2].text.strip(),
                        "作者資訊": cols[3].get_attribute("innerHTML").replace("<br>", " | "),
                        "出版者": cols[4].text.strip(),
                        "出版日期": cols[5].text.strip(),
                        "ISRC": cols[6].text.strip(),
                        "歌曲名稱": cols[7].text.strip(),
                        "曲風": cols[8].text.strip(),
                        "搜尋狀態": "找到"
                    })

            # 檢查「下一頁」是否能點擊
            try:
                next_btn = driver.find_element(By.ID, "dataTable1_next")
                if "disabled" in next_btn.get_attribute("class"):
                    break
                else:
                    next_btn.click()
            except:
                break

        # === 如果完全沒有找到資料，輸出一列空資料 ===
        if not has_result:
            all_rows.append({
                "年份": year,
                "獎項": award,
                "專輯序號": "",
                "專輯名稱(頁面)": album_name,
                "作者資訊": "",
                "出版者": sent_com,
                "出版日期": "",
                "ISRC": "",
                "歌曲名稱": "",
                "曲風": "",
                "搜尋狀態": "未找到"
            })

    # === 5. 輸出 Excel ===
    df_result = pd.DataFrame(all_rows)
    df_result.to_excel("album_results_0928.xlsx", index=False)

    driver.quit()
    print("✅ 正式版本完成，結果已存成album_results_0928.xlsx！")

if __name__ == "__main__":
    main()
