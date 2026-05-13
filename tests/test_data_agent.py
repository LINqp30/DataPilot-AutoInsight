"""DataPilot Agent 数据文件解析测试。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from config import AppConfig
from data_agent import DataAgent


@pytest.fixture
def data_agent() -> DataAgent:
    """创建数据智能体实例。"""
    return DataAgent(AppConfig())


def test_load_utf8_csv_success(data_agent: DataAgent, tmp_path: Path) -> None:
    """应当成功读取 UTF-8 编码的 CSV 文件。"""
    file_path = tmp_path / "utf8_sales.csv"
    file_path.write_text("name,value\nA,1\nB,2\n", encoding="utf-8")

    result = data_agent.load_file(file_path)

    assert result["status"] == "success"
    assert result["file_type"] == "csv"
    assert result["encoding"] in {"utf-8", "utf-8-sig"}
    assert result["summary"]["rows"] == 2
    assert result["summary"]["columns"] == 2


def test_load_gbk_csv_success(data_agent: DataAgent, tmp_path: Path) -> None:
    """应当成功读取 GBK 编码的 CSV 文件。"""
    file_path = tmp_path / "gbk_sales.csv"
    file_path.write_bytes("城市,销量\n北京,10\n上海,20\n".encode("gbk"))

    result = data_agent.load_file(file_path)

    assert result["status"] == "success"
    assert result["encoding"] == "gbk"
    assert result["summary"]["rows"] == 2
    assert "城市" in result["summary"]["column_names"]


def test_load_xlsx_success(data_agent: DataAgent, tmp_path: Path) -> None:
    """应当成功读取 XLSX 文件。"""
    file_path = tmp_path / "sales.xlsx"
    dataframe = pd.DataFrame({"month": ["Jan", "Feb"], "sales": [100, 120]})
    dataframe.to_excel(file_path, index=False)

    result = data_agent.load_file(file_path)

    assert result["status"] == "success"
    assert result["file_type"] == "xlsx"
    assert result["encoding"] is None
    assert result["summary"]["rows"] == 2


def test_load_missing_file_returns_error(data_agent: DataAgent, tmp_path: Path) -> None:
    """文件不存在时应当返回错误结构。"""
    file_path = tmp_path / "missing.csv"

    result = data_agent.load_file(file_path)

    assert result == {
        "status": "error",
        "message": "文件不存在",
        "file_path": str(file_path),
    }


def test_load_unsupported_file_returns_error(data_agent: DataAgent, tmp_path: Path) -> None:
    """不支持的文件类型应当返回错误结构。"""
    file_path = tmp_path / "notes.txt"
    file_path.write_text("not supported", encoding="utf-8")

    result = data_agent.load_file(file_path)

    assert result["status"] == "error"
    assert result["message"] == "不支持的文件类型"
    assert result["file_type"] == ".txt"


def test_load_invalid_csv_returns_error(data_agent: DataAgent, tmp_path: Path) -> None:
    """无法识别编码的 CSV 文件应当返回错误结构。"""
    file_path = tmp_path / "invalid.csv"
    file_path.write_bytes(b"\xff\xfe\x00\x81\x82")

    result = data_agent.load_file(file_path)

    assert result["status"] == "error"
    assert result["file_path"] == str(file_path)


def test_summary_contains_missing_values(data_agent: DataAgent, tmp_path: Path) -> None:
    """成功结果中应当包含缺失值摘要。"""
    file_path = tmp_path / "missing_values.csv"
    file_path.write_text("name,value\nA,1\nB,\n", encoding="utf-8")

    result = data_agent.load_file(file_path)

    assert result["status"] == "success"
    assert result["summary"]["missing_values"]["value"] == 1
    assert "numeric_summary" in result["summary"]
