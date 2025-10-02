import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from time import sleep
import requests
import psycopg2

# .env 読み込み
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

# 必須環境変数取得
LOGIN_ID = os.getenv("DRIVE_LOGIN_ID")
LOGIN_PW = os.getenv("DRIVE_LOGIN_PASSWORD")
LINE_NOTIFY_TOKEN_SUCCESS = os.getenv("LINE_NOTIFY_TOKEN_SUCCESS")
LINE_NOTIFY_TOKEN_ERROR = os.getenv("LINE_NOTIFY_TOKEN_ERROR")
POLL_INTERVAL = int(os.getenv("RESERVE_POLL_INTERVAL", "60"))
HEADLESS = os.getenv("SELENIUM_HEADLESS", "True").lower() in {"1", "true", "yes", "on"}

if not all([LOGIN_ID, LOGIN_PW, LINE_NOTIFY_TOKEN_SUCCESS, LINE_NOTIFY_TOKEN_ERROR]):
    raise RuntimeError(
        "環境変数未設定: DRIVE_LOGIN_ID / DRIVE_LOGIN_PASSWORD / LINE_NOTIFY_TOKEN_SUCCESS / LINE_NOTIFY_TOKEN_ERROR を確認してください"
    )

# DB 接続方式: DATABASE_URL 優先 / なければ個別指定
DATABASE_URL = os.getenv("DATABASE_URL")
DB_HOST = os.getenv("DB_HOST")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_PORT = os.getenv("DB_PORT", "5432")

if not DATABASE_URL and not all([DB_HOST, DB_NAME, DB_USER, DB_PASSWORD]):
    raise RuntimeError(
        "DB 接続情報不足: DATABASE_URL か DB_HOST/DB_NAME/DB_USER/DB_PASSWORD を設定してください"
    )


def get_connection():
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL)
    return psycopg2.connect(
        host=DB_HOST, user=DB_USER, password=DB_PASSWORD, dbname=DB_NAME, port=DB_PORT
    )


LINE_NOTIFY_API = "https://notify-api.line.me/api/notify"


def send_line_notify(token, notification_message):
    headers = {"Authorization": f"Bearer {token}"}
    data = {"message": f"message: {notification_message}"}
    try:
        requests.post(LINE_NOTIFY_API, headers=headers, data=data, timeout=10)
    except Exception:
        pass  # 通知失敗は致命的にしない


# 旧関数互換（呼び出し部を最小変更）
def send_line_notify_success(message):
    send_line_notify(LINE_NOTIFY_TOKEN_SUCCESS, message)


def send_line_notify_error(message):
    send_line_notify(LINE_NOTIFY_TOKEN_ERROR, message)


# Selenium オプション設定
options = webdriver.ChromeOptions()
if HEADLESS:
    options.add_argument("--headless")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

driver = webdriver.Chrome(options=options)

class_time = {
    1: "8:40",
    2: "9:40",
    3: "10:40",
    4: "11:40",
    5: "13:35",
    6: "14:35",
    7: "15:35",
    8: "16:35",
    9: "17:35",
    10: "18:35",
}

is_over = False
is_find = False
table_row = 0


def main_loop():
    global is_over, is_find, table_row
    # 予約ページへアクセスしログイン
    driver.get(
        "https://www.e-license.jp/el25/;jsessionid=AF399C357EE2881AFED1C7CE4D7FA1B8.tomcat-ap2?abc=fvEcYYWaM6M%2BbrGQYS%2B1OA%3D%3D"
    )
    login_id_el = driver.find_element(By.XPATH, '//*[@id="p01aForm_b_studentId"]')
    login_pw_el = driver.find_element(By.XPATH, '//*[@id="p01aForm_b_password"]')
    login_id_el.send_keys(LOGIN_ID)
    login_pw_el.send_keys(LOGIN_PW)
    driver.find_element(By.XPATH, '//*[@id="p01aForm_login"]').click()

    while True:
        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM reserve_date order by id")
                    for reserve in cur:
                        driver.find_element(
                            By.XPATH,
                            '//*[@id="formId"]/table/tbody/tr/td[1]/table[2]/tbody/tr[1]/td[2]/a',
                        ).click()
                        while not is_over:
                            for i in range(2, 9):
                                sleep(1)
                                date = driver.find_element(
                                    By.XPATH,
                                    f'//*[@id="formId"]/table/tbody/tr/td[2]/table[3]/tbody/tr[{i}]/td[1]',
                                ).text
                                sleep(1)
                                if f"{reserve[1]:02}月{reserve[2]:02}日" in date:
                                    is_find = True
                                    table_row = i
                                    break
                                if date[0:6] > f"{reserve[1]:02}月{reserve[2]:02}":
                                    is_over = True
                                    break
                            if is_find:
                                is_find = False
                                break
                            sleep(1)
                            driver.find_element(
                                By.XPATH,
                                '//*[@id="formId"]/table/tbody/tr/td[2]/table[4]/tbody/tr/td/a',
                            ).click()
                            sleep(1)
                        if is_over:
                            is_over = False
                            continue
                        sleep(1)
                        reserve_cell = driver.find_element(
                            By.XPATH,
                            f'//*[@id="formId"]/table/tbody/tr/td[2]/table[3]/tbody/tr[{table_row}]/td[{int(reserve[3]) + 1}]',
                        )
                        sleep(1)
                        if reserve_cell.get_attribute("class") == "status1":
                            reserve_cell.click()
                            send_line_notify_success(
                                f"\n{reserve[1]:02}月{reserve[2]:02}日の{class_time[reserve[3]]}~の予約が取れたよ！"
                            )
                            cur.execute(
                                "DELETE FROM reserve_date WHERE month = %s AND day = %s",
                                (reserve[1], reserve[2]),
                            )
                            conn.commit()
                            break
            sleep(POLL_INTERVAL)
        except Exception as e:
            send_line_notify_error(f"Error: {e}\n")
            sleep(POLL_INTERVAL)


if __name__ == "__main__":
    try:
        main_loop()
    finally:
        try:
            driver.quit()
        except Exception:
            pass
