"""DataPilot Agent 代码智能体测试。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from code_agent import CodeAgent
from config import AppConfig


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
    )


@pytest.fixture
def code_agent(app_config: AppConfig) -> CodeAgent:
    """创建代码智能体实例。"""
    return CodeAgent(app_config)


def test_process_generates_chart_for_numeric_data(code_agent: CodeAgent) -> None:
    """数值数据应当生成图表文件。"""
    data_result = {
        "status": "success",
        "dataframe": pd.DataFrame(
            {
                "month": ["Jan", "Feb", "Mar"],
                "sales": [100, 120, 140],
            }
        ),
        "summary": {
            "rows": 3,
            "columns": 2,
            "column_names": ["month", "sales"],
            "dtypes": {"month": "object", "sales": "int64"},
        },
    }

    result = code_agent.process(data_result, "分析销售趋势")

    assert result["status"] == "success"
    assert result["chart_paths"]
    chart_path = Path(result["chart_paths"][0])
    assert chart_path.exists()
    assert chart_path.suffix == ".png"
    assert result["insights"]


def test_process_generates_multiple_chart_types(code_agent: CodeAgent) -> None:
    """真实业务数据应当生成多种图表。"""
    data_result = {
        "status": "success",
        "dataframe": pd.DataFrame(
            {
                "年份": [1995, 1996, 1997, 1998],
                "人均生活费年收入 (元)": [4280, 4650, 4980, 5240],
                "生活费价格指数 (1995=100)": [100.0, 103.2, 105.7, 107.1],
                "人均食物年支出 (元)": [2160, 2290, 2410, 2485],
            }
        ),
        "summary": {
            "rows": 4,
            "columns": 4,
            "column_names": ["年份", "人均生活费年收入 (元)", "生活费价格指数 (1995=100)", "人均食物年支出 (元)"],
            "dtypes": {
                "年份": "int64",
                "人均生活费年收入 (元)": "int64",
                "生活费价格指数 (1995=100)": "float64",
                "人均食物年支出 (元)": "int64",
            },
        },
    }

    result = code_agent.process(data_result, "分析1995到2024年人均食物年支出趋势")

    assert result["status"] == "success"
    assert len(result["chart_paths"]) >= 3
    assert any("line" in path for path in result["chart_paths"])
    assert any("bar" in path for path in result["chart_paths"])
    assert any("scatter" in path or "heatmap" in path for path in result["chart_paths"])
    assert "人均食物年支出 (元)" in result["generated_code"]
    assert result["insights"][0].startswith("已自动生成")


def test_process_uses_query_related_metric_column(code_agent: CodeAgent) -> None:
    """查询命中的指标列应当优先用于绘图。"""
    data_result = {
        "status": "success",
        "dataframe": pd.DataFrame(
            {
                "年份": [1995, 1996, 1997],
                "人均生活费年收入 (元)": [4280, 4650, 4980],
                "生活费价格指数 (1995=100)": [100.0, 103.2, 105.7],
                "人均食物年支出 (元)": [2160, 2290, 2410],
            }
        ),
        "summary": {
            "rows": 3,
            "columns": 4,
            "column_names": ["年份", "人均生活费年收入 (元)", "生活费价格指数 (1995=100)", "人均食物年支出 (元)"],
            "dtypes": {
                "年份": "int64",
                "人均生活费年收入 (元)": "int64",
                "生活费价格指数 (1995=100)": "float64",
                "人均食物年支出 (元)": "int64",
            },
        },
    }

    result = code_agent.process(data_result, "分析1995到2024年人均食物年支出趋势")

    assert result["status"] == "success"
    assert "人均食物年支出 (元)" in result["generated_code"]
    assert result["insights"][0] == "已自动生成 5 张图表，涵盖：line, bar, scatter, hist, box。"


def test_process_returns_error_when_no_numeric_columns(code_agent: CodeAgent) -> None:
    """没有数值列时应当返回错误。"""
    data_result = {
        "status": "success",
        "dataframe": pd.DataFrame(
            {
                "city": ["北京", "上海"],
                "category": ["A", "B"],
            }
        ),
        "summary": {
            "rows": 2,
            "columns": 2,
            "column_names": ["city", "category"],
            "dtypes": {"city": "object", "category": "object"},
        },
    }

    result = code_agent.process(data_result, "分析分类趋势")

    assert result["status"] == "error"
    assert result["message"] == "缺少可用于绘图的数值列"


def test_process_returns_error_when_data_is_empty(code_agent: CodeAgent) -> None:
    """空数据应当返回错误。"""
    data_result = {
        "status": "success",
        "dataframe": pd.DataFrame(columns=["month", "sales"]),
        "summary": {
            "rows": 0,
            "columns": 2,
            "column_names": ["month", "sales"],
            "dtypes": {"month": "object", "sales": "float64"},
        },
    }

    result = code_agent.process(data_result, "分析销售趋势")

    assert result["status"] == "error"
    assert result["message"] == "数据为空，无法生成图表"
