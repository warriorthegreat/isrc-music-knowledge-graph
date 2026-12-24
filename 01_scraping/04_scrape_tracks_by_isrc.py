import pandas as pd
import time
import os
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

# --- 參數設定 ---
INPUT_XLSX_NAME = '20251020_final_金曲獎年度最佳歌曲_album_results.xlsx'
OUTPUT_CSV_NAME = '20251022gma_scraped_songs_from_isrc_search2.csv'

CSV_HEADERS = [
    '年份', '專輯名稱', 'ISRC編號', '曲目名稱', '曲目介紹', '表演者', '作詞者', '作曲者',
    '編曲者', '製作人', '製作公司', '錄製日期', '錄製長度',
    '曲目類別', '所屬專輯'
]

SEARCH_URL = 'https://isrc.ncl.edu.tw/C200/C200'

def setup_driver():
    """設定並初始化 Selenium WebDriver"""
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36")
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver
    except Exception as e:
        print(f"錯誤：無法啟動 WebDriver。詳細錯誤訊息: {e}")
        return None

def scrape_song_details(driver, song_info, album_name_to_add, year_to_add):
    """抓取歌曲詳情頁的函式"""
    song_url = driver.current_url
    print(f"  正在抓取歌曲頁面: {song_url}")

    song_data = {header: "N/A" for header in CSV_HEADERS}
    song_data['年份'] = year_to_add
    song_data['專輯名稱'] = album_name_to_add
    song_data['ISRC編號'] = song_info['isrc']
    song_data['曲目名稱'] = song_info['song_name']

    label_mapping = {
        '曲目名稱：': '曲目名稱', '表演者：': '表演者', '作詞者：': '作詞者',
        '作曲者：': '作曲者', '編曲者：': '編曲者', '製作人：': '製作人',
        '製作公司：': '製作公司', '錄製日期：': '錄製日期', '錄製長度：': '錄製長度',
        '曲目類別：': '曲目類別'
    }
    try:
        wait = WebDriverWait(driver, 10)
        main_table = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table.table")))
        rows = main_table.find_elements(By.TAG_NAME, "tr")
        for row in rows:
            try:
                label = row.find_element(By.TAG_NAME, "th").text.strip()
                value = row.find_element(By.TAG_NAME, "td").text.strip()
                if label in label_mapping:
                    csv_column = label_mapping[label]
                    if value:
                        song_data[csv_column] = value
            except NoSuchElementException:
                continue
        try:
            album_table = driver.find_element(By.ID, "albumTable")
            td_elements = album_table.find_elements(By.TAG_NAME, 'td')
            album_info_text = " / ".join([td.text.replace('\n', ' | ') for td in td_elements])
            song_data['所屬專輯'] = album_info_text if album_info_text else "N/A"
        except NoSuchElementException:
            song_data['所屬專輯'] = "N/A"
    except TimeoutException:
        print(f"  錯誤：在歌曲頁面等待 .table 超時。")
    except Exception as e:
        print(f"  抓取歌曲 {song_url} 時發生未知錯誤: {e}")
    return song_data

def main():
    """主執行函數（ISRC 直查邏輯）"""
    if not os.path.exists(INPUT_XLSX_NAME):
        print(f"錯誤：找不到來源檔案 '{INPUT_XLSX_NAME}'")
        return

    print(f"正在讀取來源檔案: {INPUT_XLSX_NAME}")
    try:
        df_input = pd.read_excel(INPUT_XLSX_NAME, usecols=['年份', '專輯名稱', 'ISRC'], engine='openpyxl')
    except Exception as e:
        print(f"錯誤：讀取 XLSX 檔案時發生問題: {e}")
        return

    pd.DataFrame(columns=CSV_HEADERS).to_csv(OUTPUT_CSV_NAME, index=False, encoding='utf-8-sig')

    driver = setup_driver()
    if not driver:
        return

    all_songs_data = []

    try:
        for index, row in df_input.iterrows():
            excel_row_number = index + 2
            year = row['年份']
            album_name = row['專輯名稱']
            isrc = row['ISRC']

            print(f"\n===== PROCESSING row {excel_row_number}: [{year}] {album_name} with ISRC [{isrc}] =====")

            if pd.isna(isrc) or not str(isrc).strip():
                print(">>>>> SKIPPING: Invalid or empty ISRC")
                continue

            try:
                driver.get(SEARCH_URL)
                wait = WebDriverWait(driver, 15)
                search_box = wait.until(EC.presence_of_element_located((By.NAME, "keyword")))
                search_box.clear()
                search_box.send_keys(isrc)
                driver.find_element(By.ID, "keywordSearch").click()

                target_link_selector = "tbody > tr:first-child > td:nth-child(8) > a"
                song_link = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, target_link_selector)))
                song_link.click()

                song_info_dict = {'isrc': isrc, 'song_name': 'N/A'}
                details = scrape_song_details(driver, song_info_dict, album_name, year)
                if details:
                    all_songs_data.append(details)

            except TimeoutException:
                print(f"  >>>>> FAILED: 搜尋 ISRC '{isrc}' 超時或未找到結果頁面的指定連結。")
                continue
            except Exception as e:
                print(f"  >>>>> FAILED: 處理 ISRC '{isrc}' 時發生未知錯誤: {e}")
                continue

            time.sleep(1)

    finally:
        print("\n爬取任務結束，關閉瀏覽器...")
        driver.quit()

    if all_songs_data:
        print(f"\n任務完成！總共成功抓取 {len(all_songs_data)} 首歌曲的資料。")
        df_output = pd.DataFrame(all_songs_data)
        df_output = df_output[CSV_HEADERS]
        df_output.to_csv(OUTPUT_CSV_NAME, mode='a', header=False, index=False, encoding='utf-8-sig')
        print(f"結果已成功寫入檔案: {OUTPUT_CSV_NAME}")
    else:
        print("\n--- 本次運行沒有抓取到任何歌曲資料 ---")

if __name__ == "__main__":
    main()
