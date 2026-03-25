"""設定檔載入器 - 讀取 YAML 設定並支援環境變數替換"""

import os
import re
from pathlib import Path
from typing import Any

import yaml


def _resolve_vars(value: str, context: dict) -> str:
    """
    將 ${VAR_NAME} 替換為 context 中的值或環境變數

    優先順序：
    1. context (secrets.yaml)
    2. os.environ
    """
    pattern = r"\$\{([^}]+)\}"

    def replacer(match: re.Match) -> str:
        var_name = match.group(1)
        # 先查 context (secrets)，再查環境變數
        val = context.get(var_name)
        if val is None:
            val = os.environ.get(var_name, "")
        
        if not val:
            print(f"⚠️  變數 {var_name} 未設定 (secrets.yaml 或環境變數)，使用空字串")
        return str(val)

    return re.sub(pattern, replacer, value)


def _process_values(obj: Any, context: dict) -> Any:
    """遞迴處理所有字串值，替換變數"""
    if isinstance(obj, str):
        return _resolve_vars(obj, context)
    elif isinstance(obj, dict):
        return {k: _process_values(v, context) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_process_values(item, context) for item in obj]
    return obj


def load_config(config_path: str | Path) -> dict:
    """
    載入 YAML 設定檔，並讀取 secrets.yaml 進行變數替換

    Args:
        config_path: 主設定檔路徑

    Returns:
        解析後的設定字典
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"設定檔不存在: {config_path}")

    # 嘗試讀取同目錄下的 secrets.yaml
    secrets_path = config_path.parent / "secrets.yaml"
    secrets = {}
    if secrets_path.exists():
        try:
            with open(secrets_path, "r", encoding="utf-8") as f:
                secrets = yaml.safe_load(f) or {}
            print(f"🔑 已載入機密設定檔: {secrets_path}")
        except Exception as e:
            print(f"⚠️  讀取 secrets.yaml 失敗: {e}")

    # 載入主設定檔
    with open(config_path, "r", encoding="utf-8") as f:
        raw_config = yaml.safe_load(f)

    if raw_config is None:
        raise ValueError(f"設定檔為空: {config_path}")

    # 進行變數替換
    config = _process_values(raw_config, secrets)

    # 驗證必要欄位
    _validate_config(config)

    return config


def _validate_config(config: dict) -> None:
    """驗證設定檔必要欄位"""
    required_sections = ["browser", "login", "actions", "prompt_interaction"]
    for section in required_sections:
        if section not in config:
            raise ValueError(f"設定檔缺少必要區段: {section}")

    # 驗證每個環境的動作的必要欄位
    actions_dict = config["actions"]
    if isinstance(actions_dict, dict):
        for env_name, env_actions in actions_dict.items():
            if not isinstance(env_actions, list):
                continue
            for i, action in enumerate(env_actions):
                if "name" not in action:
                    raise ValueError(f"環境 {env_name} 動作 #{i+1} 缺少 'name' 欄位")
                if "action" not in action:
                    raise ValueError(f"環境 {env_name} 動作 '{action.get('name', i+1)}' 缺少 'action' 欄位")
    else:
        for i, action in enumerate(actions_dict):
            if "name" not in action:
                raise ValueError(f"動作 #{i+1} 缺少 'name' 欄位")
            if "action" not in action:
                raise ValueError(f"動作 '{action.get('name', i+1)}' 缺少 'action' 欄位")

    # 驗證 prompt_interaction
    pi = config["prompt_interaction"]
    if "input_element_id" not in pi:
        raise ValueError("prompt_interaction 缺少 'input_element_id' 欄位")
