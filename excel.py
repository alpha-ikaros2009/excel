import time
import logging
import re
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ========== 日志配置 ==========
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

def scrape_skillbuilder(levels, pages=7, wait_time=3):
    driver = webdriver.Chrome()
    # 先打开一次，等待用户登录
    driver.get("https://skillbuilder.aws/search?page=1&typeId=aws_builder_lab")
    input("请在浏览器中完成登录后，回到终端按回车继续...")

    all_data = []
    seen_links = set()  # 用于去重

    for level_param in levels:
        for page in range(1, pages + 1):
            url = f"https://skillbuilder.aws/search?page={page}&sort=item_relevancy&typeId=aws_builder_lab&courseLevel={level_param}"
            logging.info("打开页面: %s", url)
            driver.get(url)

            # 等待卡片加载
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.sbux2-base-card"))
                )
            except:
                logging.warning("第 %d 页未检测到课程卡片 (%s)", page, level_param)
                continue

            # 滚动到底部，触发懒加载
            last_height = driver.execute_script("return document.body.scrollHeight")
            while True:
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(wait_time)
                new_height = driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height

            # 抓取卡片
            cards = driver.find_elements(By.CSS_SELECTOR, "div.sbux2-base-card")
            logging.info("[%s] 第 %d 页检测到 %d 个卡片", level_param, page, len(cards))

            for card in cards:
                def safe_find(selector, attr=None):
                    try:
                        el = card.find_element(By.CSS_SELECTOR, selector)
                        return el.get_attribute(attr) if attr else el.text
                    except:
                        return ""

                title = safe_find("h2 a")
                link = safe_find("h2 a", "href")
                if not link or link in seen_links:
                    continue
                seen_links.add(link)

                domain = safe_find(".sbux2-product-card__domain-value")

                # Service 提取（完整）
                services = []
                for el in card.find_elements(By.CSS_SELECTOR, ".sbux2-product-card__domain-and-services div, .sbux2-product-card__domain-and-services span"):
                    txt = el.text.strip()
                    if txt and txt not in ["Domain", "Services"]:
                        services.append(txt)
                service = ", ".join(sorted(set(services)))

                reviews = safe_find("[data-testid^='rating-'] span[aria-hidden='true']")

                # 提取 Level
                course_level = ""
                for span in card.find_elements(By.CSS_SELECTOR, ".sbux2-product-card__meta-data span"):
                    txt = span.text.strip()
                    if txt in ["Fundamental", "Intermediate", "Advanced"]:
                        course_level = txt
                        break

                # Duration 提取（宽松正则）
                duration = ""
                for span in card.find_elements(By.CSS_SELECTOR, ".sbux2-product-card__meta-data span"):
                    txt = span.text.strip()
                    if re.match(r"^(\d+h)?(\s*\d+m)?$", txt):
                        duration = txt
                        break

                all_data.append({
                    "Title": title,
                    "Domain": domain,
                    "Service": service,
                    "Level": course_level,
                    "Reviews": reviews,
                    "Duration": duration,
                    "Link": link,
                    "CourseLevelParam": level_param
                })

    driver.quit()
    return pd.DataFrame(all_data)

if __name__ == "__main__":
    levels = ["advanced", "intermediate", "fundamental"]
    df = scrape_skillbuilder(levels, pages=7)
    df.to_excel("aws_labs_by_level.xlsx", index=False)
    logging.info("已保存为 aws_labs_by_level.xlsx")
