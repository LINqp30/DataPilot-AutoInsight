"""DataPilot Agent 洞察智能体测试。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from config import AppConfig
from insight_agent import InsightAgent


@pytest.fixture
def app_config(tmp_path: Path) -> AppConfig:
    """创建测试用配置。"""
    return AppConfig(
        project_root=tmp_path,
        output_dir=tmp_path / "outputs",
        chart_dir=tmp_path / "outputs" / "charts",
        report_dir=tmp_path / "outputs" / "reports",
        log_dir=tmp_path / "logs",
        sqlite_path=tmp_path / "memory.db",
        chroma_dir=tmp_path / "chroma_store",
        enable_claude=False,
    )


def test_process_builds_rule_based_plan(app_config: AppConfig) -> None:
    """未配置 Claude 时应当生成规则兜底建议。"""
    agent = InsightAgent(app_config)
    data_result = {
        "status": "success",
        "dataframe": pd.DataFrame({"年份": [1995, 1996], "人均食物年支出 (元)": [2160, 2290]}),
        "summary": {
            "rows": 2,
            "columns": 2,
            "column_names": ["年份", "人均食物年支出 (元)"],
            "dtypes": {"年份": "int64", "人均食物年支出 (元)": "int64"},
        },
    }

    result = agent.process(data_result, "分析人均食物年支出趋势", ["line", "bar"])

    assert result["status"] == "success"
    assert result["mode"] == "rules"
    assert result["target_columns"] == ["人均食物年支出 (元)"]
    assert result["chart_types"] == ["line", "bar"]
    assert result["insights"]
