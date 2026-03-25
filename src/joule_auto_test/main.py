"""Joule Auto Test - 主程式入口"""

import argparse
import sys
import time
import threading
from datetime import datetime
from pathlib import Path


def _input_with_timeout(prompt: str, timeout: float, default: str) -> str:
    """帶逾時的 input()，逾時後回傳 default"""
    result = [default]

    def _read():
        try:
            result[0] = input(prompt)
        except EOFError:
            pass

    t = threading.Thread(target=_read, daemon=True)
    t.start()
    t.join(timeout)
    return result[0]

from .actions import ActionExecutor
from .config_loader import load_config
from .csv_reader import read_prompts
from .report_generator import generate_report
from .web_driver import create_driver


def parse_args() -> argparse.Namespace:
    """解析命令列參數"""
    parser = argparse.ArgumentParser(
        description="Joule 網頁自動化測試工具 - 自動登入、輸入 Prompt、截圖並產生 Excel 報告",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例用法:
  # 使用預設設定檔
  uv run python -m joule_auto_test.main --csv data/prompts.csv

  # 指定設定檔
  uv run python -m joule_auto_test.main --config config/actions.yaml --csv data/prompts.csv

  # 指定輸出目錄
  uv run python -m joule_auto_test.main --csv data/prompts.csv --output output/
        """,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/actions.yaml",
        help="YAML 設定檔路徑（預設: config/actions.yaml）",
    )
    parser.add_argument(
        "--csv",
        type=str,
        required=True,
        help="Prompt CSV 檔案路徑",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output",
        help="輸出目錄路徑（預設: output/）",
    )
    parser.add_argument(
        "--image-height",
        type=int,
        default=400,
        help="Excel 中截圖顯示高度 (px)（預設: 400）",
    )
    return parser.parse_args()


def main() -> None:
    """主程式流程"""
    args = parse_args()

    # 輸出目錄
    output_dir = Path(args.output)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_dir = output_dir / "screenshots" / timestamp
    report_dir = output_dir / "reports"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("🤖 Joule Auto Test - 網頁自動化測試工具")
    print("=" * 60)

    # 1. 載入設定
    print(f"\n📄 載入設定檔: {args.config}")
    try:
        config = load_config(args.config)
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ 設定檔錯誤: {e}")
        sys.exit(1)

    # 2. 讀取 prompt CSV
    print(f"\n📋 讀取 Prompt CSV: {args.csv}")
    try:
        prompts = read_prompts(args.csv)
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ CSV 錯誤: {e}")
        sys.exit(1)

    # 3. 啟動瀏覽器
    print(f"\n🌐 啟動瀏覽器...")
    driver = create_driver(config["browser"])
    executor = ActionExecutor(driver)

    screenshot_paths: list[Path] = []

    try:
        # 4. 開啟登入頁面
        login_url = config["login"]["url"]
        print(f"\n🔗 開啟登入頁面: {login_url}")
        driver.get(login_url)
        time.sleep(3)

        # 4.5 語言選擇
        if config.get("erp_login", True):
            language_select_id = config.get("login", {}).get(
                "language_select_id", "LANGUAGE_SELECT"
            )
            try:
                options = executor.get_select_options(language_select_id)
                if options:
                    print(f"\n🌐 偵測到語言選單，可用語言：")
                    value_map: dict[str, str] = {}
                    for idx, (val, text) in enumerate(options, 1):
                        print(f"  {idx}. {text}")
                        value_map[str(idx)] = val
                        value_map[val] = val  # 也接受直接輸入語言代碼

                    default_lang = "EN"
                    choice = _input_with_timeout(
                        f"\n請選擇語言（輸入編號或代碼，10 秒後預設 {default_lang}）: ",
                        timeout=10,
                        default=default_lang,
                    )

                    selected = value_map.get(choice.strip().upper(), default_lang)
                    print(f"\n🌐 選擇語言: {selected}")
                    executor.select_option(language_select_id, selected)
                    time.sleep(1)
            except Exception as e:
                print(f"\n⚠️  語言選單處理失敗（{e}），繼續執行...")

        # 5. 根據開關過濾動作序列
        target_env = config.get("target_env", "PCE")
        actions_data = config.get("actions", [])
        if isinstance(actions_data, dict):
            actions = actions_data.get(target_env, [])
            if not actions:
                print(f"\n⚠️  找不到環境 '{target_env}' 的動作序列設定！")
        else:
            actions = actions_data
        if not config.get("erp_login", True):
            skipped_erp = [a for a in actions if a.get("group") == "erp_login"]
            if skipped_erp:
                print(f"\n⏭️  跳過自動主頁面登入（共 {len(skipped_erp)} 個動作）")
                input("\n⏸️  已跳過自動登入。請確認瀏覽器畫面已完全進入 ERP 首頁，確認無誤後請在終端機按 [Enter] 繼續...")
            actions = [a for a in actions if a.get("group") != "erp_login"]

        if not config.get("joule_iframe_login", True):
            skipped_joule = [a for a in actions if a.get("group") == "joule_iframe_login"]
            if skipped_joule:
                print(f"\n⏭️  跳過 Joule iframe 登入（共 {len(skipped_joule)} 個動作）")
            actions = [a for a in actions if a.get("group") != "joule_iframe_login"]

        # 6. 執行動作序列（登入 → 開 Joule → iframe 內登入 → 開啟新對話）
        executor.execute_sequence(actions)

        # 6. 等待聊天視窗就緒
        print(f"\n🔍 確認 Joule 聊天視窗就緒...")
        executor.wait_for_chat_ready(config["prompt_interaction"])

        # 7. 逐一輸入 prompt 並截圖
        print(f"\n💬 開始輸入 Prompt（共 {len(prompts)} 個）")
        print("-" * 40)

        for i, prompt in enumerate(prompts, 1):
            print(f"\n[Prompt {i}/{len(prompts)}] {prompt[:50]}{'...' if len(prompt) > 50 else ''}")

            screenshot_path = screenshot_dir / f"prompt_{i:03d}.png"

            executor.input_prompt_and_screenshot(
                prompt=prompt,
                prompt_config=config["prompt_interaction"],
                screenshot_path=screenshot_path,
            )

            screenshot_paths.append(screenshot_path)

        # 7. 產生 Excel 報告
        report_path = report_dir / f"joule_test_report_{timestamp}.xlsx"
        print(f"\n📊 產生 Excel 報告...")
        generate_report(
            prompts=prompts,
            screenshot_paths=screenshot_paths,
            output_path=report_path,
            image_height_px=args.image_height,
        )

        print("\n" + "=" * 60)
        print(f"🎉 測試完成！")
        print(f"   📸 截圖目錄: {screenshot_dir}")
        print(f"   📁 Excel 報告: {report_path}")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 執行過程發生錯誤: {e}")
        # 如果出錯但已有截圖，仍嘗試產生報告
        if screenshot_paths:
            print("⚠️  嘗試用已取得的截圖產生部分報告...")
            try:
                report_path = report_dir / f"joule_test_report_{timestamp}_partial.xlsx"
                generate_report(
                    prompts=prompts[: len(screenshot_paths)],
                    screenshot_paths=screenshot_paths,
                    output_path=report_path,
                    image_height_px=args.image_height,
                )
            except Exception as report_err:
                print(f"❌ 報告產生也失敗: {report_err}")
        raise
    finally:
        print("\n🔒 關閉瀏覽器...")
        driver.quit()


if __name__ == "__main__":
    main()
