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

# --- 參數設定 ---
INPUT_XLSX_NAME = '金曲獎提名歌曲名單 - 20251007未找到的網址.xlsx' 
OUTPUT_CSV_NAME = 'gma_scraped_songs__final_output.csv'

# 【根本性修正】將 '專輯名稱' 加入到 CSV_HEADERS 的第一位
CSV_HEADERS = [
    '年份', '專輯名稱', 'ISRC編號', '曲目名稱', '曲目介紹', '表演者', '作詞者', '作曲者', 
    '編曲者', '製作人', '製作公司', '錄製日期', '錄製長度', 
    '曲目類別', '所屬專輯'
]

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

def get_songs_info_from_album(driver, album_url):
    """從專輯頁面提取 ISRC, 曲目名稱, 和歌曲連結 URL"""
    print(f"正在前往專輯頁面: {album_url}")
    driver.get(album_url)
    songs_to_scrape = []
    try:
        print("  正在等待歌曲列表內容載入 (最長 15 秒)...")
        wait = WebDriverWait(driver, 15)
        wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "#songsTable tr a")))
        print("  歌曲列表內容已成功載入！")
        song_table = driver.find_element(By.ID, "songsTable")
        link_elements = song_table.find_elements(By.CSS_SELECTOR, "tr > td > a")
        base_url = driver.execute_script("return window.location.origin")
        for link in link_elements:
            href = link.get_attribute('href')
            full_text = link.text
            match = re.search(r'\[(.*?)\]\s*\d+\.(.*)', full_text)
            if match:
                isrc = match.group(1).strip()
                song_name = match.group(2).strip()
                if href:
                    song_url = base_url + href if href.startswith('/') else href
                    songs_to_scrape.append({'url': song_url, 'isrc': isrc, 'song_name': song_name})
    except TimeoutException:
        print(f"  錯誤：在專輯頁面 {album_url} 等待歌曲內容載入超時。")
    except Exception as e:
        print(f"  在獲取歌曲連結時發生未知錯誤: {e}")
    return songs_to_scrape

def scrape_song_details(driver, song_info, album_name_to_add, year_to_add):
    """
    【最終正確版】將年份和專輯名稱分別填入各自獨立的欄位
    """
    song_url = song_info['url']
    print(f"  正在抓取歌曲頁面: {song_url}")
    driver.get(song_url)
    
    # 初始化字典
    song_data = {header: "N/A" for header in CSV_HEADERS}
    
    # 【核心修正】將資料分別賦值給對應的獨立欄位
    song_data['年份'] = year_to_add
    song_data['專輯名稱'] = album_name_to_add  # <-- 不再與年份合併
    
    song_data['ISRC編號'] = song_info['isrc']
    song_data['曲目名稱'] = song_info['song_name']

    # --- 「CSV欄位」到「網頁標籤」的精準對照表 ---
    label_mapping = {
        '表演者：': '表演者',
        '作詞者：': '作詞者',
        '作曲者：': '作曲者',
        '編曲者：': '編曲者',
        '製作人：': '製作人',
        '製作公司：': '製作公司',
        '錄製日期：': '錄製日期',
        '錄製長度：': '錄製長度',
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
        print(f"  錯誤：在歌曲頁面 {song_url} 等待 .table 超時。")
    except Exception as e:
        print(f"  抓取歌曲 {song_url} 時發生未知錯誤: {e}")
    return song_data

def main():
    """主執行函數 (【最終正式版】: 遍歷所有資料並處理無效網址)"""
    if not os.path.exists(INPUT_XLSX_NAME):
        print(f"錯誤：找不到來源檔案 '{INPUT_XLSX_NAME}'")
        return

    print(f"正在讀取來源檔案: {INPUT_XLSX_NAME}")
    try:
        df_input = pd.read_excel(
            INPUT_XLSX_NAME, 
            engine='openpyxl'
        )
    except Exception as e:
        print(f"錯誤：讀取 XLSX 檔案時發生問題: {e}")
        return
    
    # 在爬取開始前，先建立一個帶有標頭的空白CSV
    pd.DataFrame(columns=CSV_HEADERS).to_csv(OUTPUT_CSV_NAME, index=False, encoding='utf-8-sig')

    # 整個過程只啟動一次瀏覽器，更高效
    driver = setup_driver()
    if not driver:
        return

    all_songs_data = []
    
    try:
        # 【核心修改】使用 iterrows() 遍歷 Excel 中的每一行資料
        for index, row in df_input.iterrows():
            excel_row_number = index + 2 # index從0開始，+2可以對應Excel的行號
            
            # 從當前行中獲取所有需要的資料
            year = row['年份']
            album_name = row['專輯名稱']
            album_url = row['網址']

            print(f"\n===== PROCESSING row {excel_row_number}: [{year}] {album_name} =====")

            # 檢查網址是否有效，無效則跳過
            if pd.isna(album_url) or not str(album_url).strip().startswith('http'):
                print(f">>>>> SKIPPING: Invalid URL ('{album_url}')")
                continue # continue 會立即結束本次迴圈，跳至下一行資料

            # 如果網址有效，則開始執行爬取任務
            songs_to_scrape = get_songs_info_from_album(driver, album_url)
            print(f"在專輯頁找到 {len(songs_to_scrape)} 首歌曲，準備深入抓取...")

            for song in songs_to_scrape:
                details = scrape_song_details(driver, song, album_name, year)
                if details:
                    all_songs_data.append(details)
                time.sleep(0.5) # 禮貌性等待

    finally:
        # 無論成功或失敗，最後都確保關閉瀏覽器
        print("\n爬取任務結束，關閉瀏覽器...")
        driver.quit()

    # 所有迴圈結束後，將收集到的全部資料一次性寫入檔案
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