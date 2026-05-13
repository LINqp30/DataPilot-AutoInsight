"""DataPilot Agent 主程序输出测试。"""

from __future__ import annotations

import argparse
from types import SimpleNamespace

from main import _configure_console_output, format_result_output


def test_format_success_analysis_output() -> None:
    """成功分析结果应当输出关键摘要信息。"""
    result = {
        "status": "success",
        "data": {
            "file_path": r"E:\数据分析项目\demo.csv",
            "file_type": "csv",
            "encoding": "gbk",
            "summary": {
                "rows": 10,
                "columns": 3,
                "column_names": ["城市", "销量", "日期"],
            },
        },
        "analysis": {
            "insights": ["销量整体上升", "华北地区贡献最高"],
            "chart_paths": [
                r"E:\数据分析项目\outputs\charts\chart_1.png",
                r"E:\数据分析项目\outputs\charts\chart_2.png",
            ],
        },
        "report": {
            "report_path": r"E:\数据分析项目\outputs\reports\demo.pdf",
        },
    }
    args = argparse.Namespace(config=False, stats=False, file="demo.csv", query="分析销售趋势")

    output = format_result_output(result, args)

    assert "运行状态: success" in output
    assert "文件路径: E:\\数据分析项目\\demo.csv" in output
    assert "文件类型: csv" in output
    assert "文件编码: gbk" in output
    assert "数据行数: 10" in output
    assert "数据列数: 3" in output
    assert "列名: 城市, 销量, 日期" in output
    assert "报告路径: E:\\数据分析项目\\outputs\\reports\\demo.pdf" in output
    assert "图表路径:" in output
    assert "- E:\\数据分析项目\\outputs\\charts\\chart_1.png" in output
    assert "- E:\\数据分析项目\\outputs\\charts\\chart_2.png" in output
    assert "1. 销量整体上升" in output
    assert "2. 华北地区贡献最高" in output


def test_format_error_output() -> None:
    """错误结果应当输出明确错误信息。"""
    result = {
        "status": "error",
        "message": "文件不存在",
        "file_path": r"E:\数据分析项目\missing.csv",
    }
    args = argparse.Namespace(config=False, stats=False, file="missing.csv", query="分析销售趋势")

    output = format_result_output(result, args)

    assert "运行状态: error" in output
    assert "错误信息: 文件不存在" in output
    assert "相关文件: E:\\数据分析项目\\missing.csv" in output


def test_format_config_output() -> None:
    """配置结果应当逐行展示配置项。"""
    result = {
        "status": "success",
        "config": {
            "project_root": r"E:\数据分析项目",
            "report_dir": r"E:\数据分析项目\outputs\reports",
        },
    }
    args = argparse.Namespace(config=True, stats=False, file=None, query=None)

    output = format_result_output(result, args)

    assert "当前配置" in output
    assert "project_root: E:\\数据分析项目" in output
    assert "report_dir: E:\\数据分析项目\\outputs\\reports" in output


def test_format_stats_output() -> None:
    """统计结果应当逐行展示统计项。"""
    result = {
        "status": "success",
        "stats": {
            "run_count": 5,
            "success_count": 4,
        },
    }
    args = argparse.Namespace(config=False, stats=True, file=None, query=None)

    output = format_result_output(result, args)

    assert "运行统计" in output
    assert "run_count: 5" in output
    assert "success_count: 4" in output


def test_configure_console_output_sets_utf8() -> None:
    """终端输出应当优先切换为 UTF-8。"""
    stdout = SimpleNamespace(calls=[])

    def reconfigure(**kwargs: str) -> None:
        stdout.calls.append(kwargs)

    stdout.reconfigure = reconfigure

    _configure_console_output(stdout)

    assert stdout.calls == [{"encoding": "utf-8"}]
