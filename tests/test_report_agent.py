"""DataPilot Agent 报告智能体测试。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from config import AppConfig
from report_agent import ReportAgent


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
def report_agent(app_config: AppConfig) -> ReportAgent:
    """创建报告智能体实例。"""
    return ReportAgent(app_config)


def test_process_generates_pdf_report(report_agent: ReportAgent, tmp_path: Path) -> None:
    """报告智能体应当生成包含分析内容的 PDF 文件。"""
    chart_path = tmp_path / "sales_chart.png"
    chart_path.write_bytes(b"fake-chart")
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
    code_result = {
        "status": "success",
        "chart_paths": [str(chart_path)],
        "insights": ["销量整体呈上升趋势", "共分析 3 行数据"],
    }

    result = report_agent.process(data_result, code_result, "分析销售趋势")

    assert result["status"] == "success"
    report_path = Path(result["report_path"])
    assert report_path.exists()
    assert report_path.suffix == ".pdf"
    assert report_path.stat().st_size > 0
    assert result["summary"]["rows"] == 3
    assert result["insights"] == ["销量整体呈上升趋势", "共分析 3 行数据"]


def test_process_returns_report_sections(report_agent: ReportAgent, tmp_path: Path) -> None:
    """报告结果应当返回中文章节信息。"""
    chart_paths = []
    for index in range(3):
        chart_path = tmp_path / f"chart_{index}.png"
        chart_path.write_bytes(b"fake-chart")
        chart_paths.append(str(chart_path))
    data_result = {
        "status": "success",
        "dataframe": pd.DataFrame(
            {
                "年份": [1995, 1996, 1997],
                "人均食物年支出 (元)": [2160, 2290, 2410],
            }
        ),
        "summary": {
            "rows": 3,
            "columns": 2,
            "column_names": ["年份", "人均食物年支出 (元)"],
            "dtypes": {"年份": "int64", "人均食物年支出 (元)": "int64"},
            "missing_values": {"年份": 0, "人均食物年支出 (元)": 0},
            "numeric_summary": {
                "年份": {"mean": 1996.0},
                "人均食物年支出 (元)": {"mean": 2286.67},
            },
        },
    }
    code_result = {
        "status": "success",
        "chart_paths": chart_paths,
        "insights": ["人均食物年支出持续上升"],
    }

    result = report_agent.process(data_result, code_result, "分析人均食物年支出趋势")

    assert result["status"] == "success"
    assert result["sections"] == ["报告封面", "数据概况", "字段信息", "数据预览", "数值统计", "图表结果", "分析结论"]
    assert result["chart_count"] == 3


def test_process_returns_error_when_chart_is_missing(report_agent: ReportAgent, tmp_path: Path) -> None:
    """图表文件不存在时应当返回明确错误。"""
    missing_chart = tmp_path / "missing.png"
    data_result = {
        "status": "success",
        "dataframe": pd.DataFrame({"sales": [100, 120]}),
        "summary": {
            "rows": 2,
            "columns": 1,
            "column_names": ["sales"],
            "dtypes": {"sales": "int64"},
        },
    }
    code_result = {
        "status": "success",
        "chart_paths": [str(missing_chart)],
        "insights": ["销量上升"],
    }

    result = report_agent.process(data_result, code_result, "分析销售趋势")

    assert result["status"] == "error"
    assert result["message"] == "图表文件不存在，无法生成报告"
    assert result["chart_path"] == str(missing_chart)
