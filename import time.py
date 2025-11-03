import time
import logging
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# ========== 日志配置 ==========
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

# ========== 爬取函数 ==========
def scrape_skillbuilder(pages=7, wait_time=5):
    driver = webdriver.Chrome()
    all_data = []

    for page in range(1, pages + 1):
        url = f"https://skillbuilder.aws/search?page={page}&typeId=aws_builder_lab"
        logging.info("打开页面: %s", url)
        driver.get(url)
        time.sleep(wait_time)

        # 每个 Lab 卡片
        cards = driver.find_elements(By.CSS_SELECTOR, "div.sb-card")

        for card in cards:
            try:
                title = card.find_element(By.CSS_SELECTOR, "h3").text
            except:
                title = ""

            try:
                domain = card.find_element(By.CSS_SELECTOR, ".sb-domain").text
            except:
                domain = ""

            try:
                service = card.find_element(By.CSS_SELECTOR, ".sb-service").text
            except:
                service = ""

            try:
                level = card.find_element(By.CSS_SELECTOR, ".sb-level").text
            except:
                level = ""

            try:
                reviews = card.find_element(By.CSS_SELECTOR, ".sb-rating-count").text
            except:
                reviews = ""

            try:
                duration = card.find_element(By.CSS_SELECTOR, ".sb-duration").text
            except:
                duration = ""

            try:
                link = card.find_element(By.CSS_SELECTOR, "a").get_attribute("href")
            except:
                link = ""

            all_data.append({
                "Title": title,
                "Domain": domain,
                "Service": service,
                "Level": level,
                "Reviews": reviews,
                "Duration": duration,
                "Link": link
            })

        logging.info("第 %d 页抓取完成，共 %d 条记录", page, len(all_data))

    driver.quit()
    return pd.DataFrame(all_data)

# ========== 写入 Google Spreadsheet ==========
def write_to_gsheet(df, spreadsheet_name, sheet_index=0, creds_file="service_account.json"):
    logging.info("连接 Google Spreadsheet...")
    scope = ["https://spreadsheets.google.com/feeds",
             "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(creds_file, scope)
    client = gspread.authorize(creds)

    sheet = client.open(spreadsheet_name).get_worksheet(sheet_index)
    logging.info("写入数据到表格: %s", spreadsheet_name)

    sheet.clear()
    sheet.update([df.columns.values.tolist()] + df.values.tolist())
    logging.info("写入完成，共 %d 行", len(df))

# ========== 主程序 ==========
if __name__ == "__main__":
    df = scrape_skillbuilder(pages=7)
    write_to_gsheet(df, spreadsheet_name="AWS Labs")
