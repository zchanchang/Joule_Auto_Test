"""網頁動作執行引擎 - 依設定檔序列化執行各種瀏覽器操作"""

import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import InvalidElementStateException, TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class ActionExecutor:
    """
    網頁動作執行器

    根據 YAML 設定檔中定義的動作序列，依序執行瀏覽器操作。
    支援的動作類型：input, click, switch_to_iframe, wait_visible, wait
    支援的定位方式：element_id, css_selector, xpath
    """

    def __init__(self, driver: webdriver.Chrome, timeout: int = 30):
        self.driver = driver
        self.timeout = timeout
        self.wait = WebDriverWait(driver, timeout)

    def _find_element(self, action: dict):
        """
        根據動作設定找到元素（含重試機制）

        支援三種定位方式（依優先序）：
        1. element_id — 用 ID 定位
        2. css_selector — 用 CSS 選擇器定位
        3. xpath — 用 XPath 定位

        若找不到元素，會重試 3 次，每次間隔 3 秒。
        """
        if "element_id" in action and action["element_id"]:
            by = By.ID
            locator = action["element_id"]
        elif "css_selector" in action and action["css_selector"]:
            by = By.CSS_SELECTOR
            locator = action["css_selector"]
        elif "xpath" in action and action["xpath"]:
            by = By.XPATH
            locator = action["xpath"]
        else:
            raise ValueError(
                f"動作 '{action.get('name', '未知')}' 缺少定位方式 "
                f"(element_id / css_selector / xpath)"
            )

        name = action.get("name", locator)
        max_retries = 3
        retry_interval = 3

        for attempt in range(max_retries + 1):
            try:
                return self.wait.until(EC.presence_of_element_located((by, locator)))
            except TimeoutException:
                if attempt < max_retries:
                    print(
                        f"    ⚠️  找不到元素 '{name}' ({locator})，"
                        f"{retry_interval} 秒後重試 ({attempt + 1}/{max_retries})..."
                    )
                    time.sleep(retry_interval)
                else:
                    print(f"    ❌ 找不到元素 '{name}' ({locator})，已達最大重試次數")
                    raise

    def execute_action(self, action: dict) -> None:
        """
        執行單一動作

        Args:
            action: 動作設定字典，包含 name, action, element_id 等
        """
        action_type = action["action"]
        name = action.get("name", "未命名動作")
        wait_after = action.get("wait_after", 0)

        print(f"  ▶ 執行動作: {name} ({action_type})")

        handler = {
            "input": self._action_input,
            "click": self._action_click,
            "switch_to_iframe": self._action_switch_to_iframe,
            "switch_to_default": self._action_switch_to_default,
            "wait_visible": self._action_wait_visible,
            "wait": self._action_wait,
        }.get(action_type)

        if handler is None:
            raise ValueError(f"不支援的動作類型: {action_type}")

        handler(action)

        if wait_after > 0:
            print(f"    ⏳ 等待 {wait_after} 秒...")
            time.sleep(wait_after)

    def _action_input(self, action: dict) -> None:
        """輸入文字到指定元素"""
        element = self._find_element(action)
        value = action.get("value", "")

        # 是否先清空
        if action.get("clear_first", True):
            try:
                element.clear()
            except InvalidElementStateException:
                # 某些元素（如 label）無法 clear，改用 JS 清空
                self.driver.execute_script("arguments[0].value = '';", element)

        try:
            element.send_keys(value)
        except InvalidElementStateException:
            # 如果 send_keys 也失敗，用 JS 設定值
            self.driver.execute_script(
                "arguments[0].value = arguments[1];", element, value
            )

        print(f"    ✅ 已輸入: {'*' * len(value) if 'password' in action.get('name', '').lower() else value}")

    def _action_click(self, action: dict) -> None:
        """點擊指定元素"""
        element = self._find_element(action)
        
        # 若設定強制 JS 點擊，直接按下去並返回
        if action.get("js_click", False):
            self.driver.execute_script("arguments[0].click();", element)
            print("    ✅ 已使用 JS 強制點擊")
            return

        # 一般點擊：確保元素可點擊
        try:
            self.wait.until(
                EC.element_to_be_clickable(
                    (self._get_by(action), self._get_locator_value(action))
                )
            )
            element.click()
            print("    ✅ 已點擊")
        except TimeoutException:
            print("    ⚠️  等待元素可點擊超時，嘗試安全降級為 JS 點擊...")
            self.driver.execute_script("arguments[0].click();", element)
            print("    ✅ 已使用 JS 強制點擊")

    def _action_switch_to_iframe(self, action: dict) -> None:
        """切換到指定的 iframe"""
        element = self._find_element(action)
        self.driver.switch_to.frame(element)
        print(f"    ✅ 已切換到 iframe")

    def _action_switch_to_default(self, action: dict) -> None:
        """切回主頁面"""
        self.driver.switch_to.default_content()
        print(f"    ✅ 已切回主頁面")

    def _action_wait_visible(self, action: dict) -> None:
        """等待元素出現並可見"""
        timeout = action.get("timeout", self.timeout)
        wait = WebDriverWait(self.driver, timeout)

        by = self._get_by(action)
        locator = self._get_locator_value(action)

        wait.until(EC.visibility_of_element_located((by, locator)))
        print(f"    ✅ 元素已出現")

    def _action_wait(self, action: dict) -> None:
        """單純等待指定秒數"""
        seconds = action.get("wait_after", 1)
        print(f"    ⏳ 等待 {seconds} 秒...")
        # wait_after 會在 execute_action 末尾統一處理

    def _get_by(self, action: dict) -> By:
        """取得定位方式的 By 類型"""
        if "element_id" in action and action["element_id"]:
            return By.ID
        elif "css_selector" in action and action["css_selector"]:
            return By.CSS_SELECTOR
        elif "xpath" in action and action["xpath"]:
            return By.XPATH
        raise ValueError(f"動作缺少定位方式")

    def _get_locator_value(self, action: dict) -> str:
        """取得定位值"""
        if "element_id" in action and action["element_id"]:
            return action["element_id"]
        elif "css_selector" in action and action["css_selector"]:
            return action["css_selector"]
        elif "xpath" in action and action["xpath"]:
            return action["xpath"]
        raise ValueError(f"動作缺少定位值")

    def get_select_options(self, element_id: str) -> list[tuple[str, str]]:
        """
        讀取 <select> 元素的所有選項

        Args:
            element_id: select 元素的 ID

        Returns:
            [(value, text), ...] 的清單，跳過空值選項
        """
        locator = {"element_id": element_id, "name": "語言下拉選單"}
        select_element = self._find_element(locator)
        options = select_element.find_elements(By.TAG_NAME, "option")
        return [
            (opt.get_attribute("value"), opt.text)
            for opt in options
            if opt.get_attribute("value")  # 跳過空 value
        ]

    def select_option(self, element_id: str, value: str) -> None:
        """
        在 <select> 元素中選取指定 value 的選項

        Args:
            element_id: select 元素的 ID
            value: 要選取的 option value
        """
        from selenium.webdriver.support.ui import Select as SeleniumSelect

        locator = {"element_id": element_id, "name": "語言下拉選單"}
        select_element = self._find_element(locator)
        sel = SeleniumSelect(select_element)
        sel.select_by_value(value)
        print(f"    ✅ 已選擇: {value}")

    def execute_sequence(self, actions: list[dict]) -> None:
        """
        依序執行一連串動作

        Args:
            actions: 動作設定清單
        """
        print(f"\n🚀 開始執行動作序列 ({len(actions)} 個動作)")
        for i, action in enumerate(actions, 1):
            print(f"\n[{i}/{len(actions)}]")
            self.execute_action(action)
        print(f"\n✅ 動作序列執行完成")

    def wait_for_chat_ready(self, prompt_config: dict, timeout: int = 60) -> None:
        """
        等待聊天視窗就緒（輸入框出現且可互動）

        Args:
            prompt_config: prompt_interaction 設定
            timeout: 最大等待秒數
        """
        input_id = prompt_config["input_element_id"]
        print(f"  ⏳ 等待聊天視窗就緒...")

        wait = WebDriverWait(self.driver, timeout)
        wait.until(EC.presence_of_element_located((By.ID, input_id)))
        print(f"  ✅ 聊天視窗已就緒")

    def _get_message_count(self) -> int:
        """取得目前對話中 Joule 回覆的訊息數量"""
        try:
            count = self.driver.execute_script(
                """
                return document.querySelectorAll('.mainAppMessageContainer.bot').length;
                """
            )
            return count or 0
        except Exception:
            return 0

    def _get_last_bot_message_html(self) -> str:
        """取得最後一則 bot 訊息的 innerHTML，用來比對內容是否仍在變化"""
        try:
            html = self.driver.execute_script(
                """
                const msgs = document.querySelectorAll('.mainAppMessageContainer.bot');
                if (msgs.length === 0) return '';
                return msgs[msgs.length - 1].innerHTML;
                """
            )
            return html or ""
        except Exception:
            return ""

    def _wait_for_response_stable(
        self,
        stability_interval: float = 2,
        stability_count: int = 2,
        max_wait: float = 60,
    ) -> None:
        """
        等待最後一則 bot 訊息的內容穩定（不再變化）

        Args:
            stability_interval: 每次比對間隔秒數
            stability_count: 連續幾次相同才算穩定
            max_wait: 最大等待秒數
        """
        elapsed = 0.0
        prev_html = self._get_last_bot_message_html()
        stable_hits = 0

        while elapsed < max_wait:
            time.sleep(stability_interval)
            elapsed += stability_interval
            current_html = self._get_last_bot_message_html()

            if current_html == prev_html and current_html != "":
                stable_hits += 1
                if stable_hits >= stability_count:
                    print(f"    ✅ 回覆內容已穩定（連續 {stability_count} 次未變化）")
                    return
            else:
                stable_hits = 0
                prev_html = current_html

        print(f"    ⚠️  等待 {max_wait} 秒後內容仍在變化，繼續截圖")

    def _clear_input(self, input_element) -> None:
        """清空輸入框（透過 JS 穿透 shadow DOM）"""
        self.driver.execute_script(
            """
            const outer = arguments[0];
            let inner = null;
            if (outer.shadowRoot) {
                inner = outer.shadowRoot.querySelector('textarea');
            }
            const target = inner || outer;
            target.value = '';
            target.dispatchEvent(new Event('input', { bubbles: true }));
            outer.setAttribute('value', '');
            """,
            input_element,
        )

    def input_prompt_and_screenshot(
        self,
        prompt: str,
        prompt_config: dict,
        screenshot_path: Path,
    ) -> None:
        """
        在聊天視窗輸入 prompt 並截圖

        流程：
        1. 確保輸入框為空
        2. 記錄送出前的訊息數
        3. 輸入 prompt 並送出
        4. 等待 Joule 回覆（先等 wait_after 秒，再輪詢訊息數變化）
        5. 確認回覆後截圖
        """
        input_id = prompt_config["input_element_id"]
        submit_action = prompt_config.get("submit_action", "enter_key")
        wait_after = prompt_config.get("wait_after_submit", 10)
        max_wait = prompt_config.get("max_wait_for_response", 60)
        screenshot_element_id = prompt_config.get("screenshot_element_id")
        wait_after_response = prompt_config.get("wait_after_response", 10)

        # 1. 定位輸入框
        locator = {"element_id": input_id, "name": "Prompt 輸入"}
        input_element = self._find_element(locator)

        # 2. 確保輸入框為空
        self._clear_input(input_element)
        time.sleep(0.3)
        print(f"    🧹 輸入框已清空")

        # 3. 記錄送出前的訊息數
        msg_count_before = self._get_message_count()

        # 4. 輸入 prompt（穿透 shadow DOM）
        self.driver.execute_script(
            """
            const outer = arguments[0];
            const prompt = arguments[1];
            let inner = null;
            if (outer.shadowRoot) {
                inner = outer.shadowRoot.querySelector('textarea');
            }
            const target = inner || outer;
            target.value = '';
            target.value = prompt;
            target.dispatchEvent(new Event('input', { bubbles: true }));
            target.dispatchEvent(new Event('change', { bubbles: true }));
            outer.setAttribute('value', prompt);
            """,
            input_element,
            prompt,
        )
        print(f"    ✍️  已輸入 prompt")
        time.sleep(0.5)

        # 5. 送出
        if submit_action == "enter_key":
            self.driver.execute_script(
                """
                const outer = arguments[0];
                let inner = null;
                if (outer.shadowRoot) {
                    inner = outer.shadowRoot.querySelector('textarea');
                }
                const target = inner || outer;
                target.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true}));
                target.dispatchEvent(new KeyboardEvent('keypress', {key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true}));
                target.dispatchEvent(new KeyboardEvent('keyup', {key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true}));
                """,
                input_element,
            )
            print(f"    ⏎ 按下 Enter 送出")
        elif submit_action == "click":
            submit_id = prompt_config.get("submit_element_id")
            if submit_id:
                submit_locator = {"element_id": submit_id, "name": "送出按鈕"}
                submit_element = self._find_element(submit_locator)
                self.driver.execute_script("arguments[0].click();", submit_element)
            print(f"    🖱️ 點擊送出按鈕")

        # 6. 送出後立刻清空輸入框，避免殘留文字重複送出
        time.sleep(0.5)
        self._clear_input(input_element)

        # 7. 等待 Joule 回覆
        print(f"    ⏳ 等待 Joule 回覆（最少 {wait_after} 秒，最多 {max_wait} 秒）...")

        # 先等最低秒數
        time.sleep(wait_after)

        # 輪詢檢查是否有新訊息
        elapsed = wait_after
        poll_interval = 2
        replied = False

        while elapsed < max_wait:
            msg_count_after = self._get_message_count()
            if msg_count_after > msg_count_before:
                print(f"    ✅ Joule 已回覆（訊息數：{msg_count_before} → {msg_count_after}）")
                replied = True
                # 等待回覆內容穩定（不再變化）才截圖
                print(f"    ⏳ 等待回覆內容穩定...")
                self._wait_for_response_stable(
                    stability_interval=2,
                    stability_count=2,
                    max_wait=max_wait - elapsed,
                )
                # 額外等待確保渲染（動畫等）
                if wait_after_response > 0:
                    print(f"    ⏳ 額外等待 {wait_after_response} 秒確保渲染完成...")
                    time.sleep(wait_after_response)
                break
            time.sleep(poll_interval)
            elapsed += poll_interval

        if not replied:
            print(f"    ⚠️  等待 {max_wait} 秒未偵測到新訊息，仍進行截圖")

        # 7. 截圖
        screenshot_path.parent.mkdir(parents=True, exist_ok=True)

        if screenshot_element_id:
            elem_locator = {
                "element_id": screenshot_element_id,
                "name": "截圖區域",
            }
            element = self._find_element(elem_locator)
            element.screenshot(str(screenshot_path))
        else:
            self.driver.save_screenshot(str(screenshot_path))

        print(f"    📸 截圖已儲存: {screenshot_path}")

        # 8. 截圖後清空輸入框
        self._clear_input(input_element)
        print(f"    🧹 已清空輸入框，等待下一個 prompt")

