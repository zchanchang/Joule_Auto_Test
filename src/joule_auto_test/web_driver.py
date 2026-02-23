"""WebDriver 管理 - 初始化 Chrome 瀏覽器（含 SSL 略過）"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def create_driver(browser_config: dict) -> webdriver.Chrome:
    """
    建立並回傳 Chrome WebDriver

    Args:
        browser_config: 瀏覽器設定，包含：
            - headless: bool — 是否使用無頭模式
            - ssl_ignore: bool — 是否略過 SSL 憑證錯誤
            - window_size: [width, height] — 視窗大小

    Returns:
        已設定好的 Chrome WebDriver 實例
    """
    options = Options()

    # SSL 不信任問題 — 直接跳過
    if browser_config.get("ssl_ignore", True):
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--ignore-ssl-errors")
        options.set_capability("acceptInsecureCerts", True)

    # 無頭模式
    if browser_config.get("headless", False):
        options.add_argument("--headless=new")

    # 視窗大小
    window_size = browser_config.get("window_size", "max")
    
    if window_size == "max":
        options.add_argument("--start-maximized")
    elif isinstance(window_size, list) and len(window_size) == 2:
        options.add_argument(f"--window-size={window_size[0]},{window_size[1]}")

    # 其他有用的設定
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    # 避免被偵測為自動化
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    # 使用 webdriver-manager 自動下載對應版本 ChromeDriver
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    # 設定隱式等待
    driver.implicitly_wait(browser_config.get("implicit_wait", 10))

    return driver
