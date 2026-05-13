"""DataPilot Agent 2.0 数据处理智能体。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from pandas.errors import EmptyDataError

from config import AppConfig


class DataAgent:
    """负责读取多格式数据文件并生成数据摘要。"""

    def __init__(self, config: AppConfig) -> None:
        """初始化数据处理智能体。"""
        self.config = config

    def process(self, file_path: Path) -> dict:
        """读取数据文件并返回摘要结果。"""
        return self.load_file(file_path)

    def load_file(self, file_path: Path | str) -> dict:
        """按文件类型分发读取逻辑。"""
        path = Path(file_path)
        if not path.exists():
            return {
                "status": "error",
                "message": "文件不存在",
                "file_path": str(path),
            }

        if path.suffix.lower() not in self.config.supported_file_extensions:
            return {
                "status": "error",
                "message": "不支持的文件类型",
                "file_path": str(path),
                "file_type": path.suffix.lower(),
            }

        if path.suffix.lower() == ".csv":
            return self._load_csv_file(path)

        return self._load_excel_file(path)

    def _load_csv_file(self, file_path: Path) -> dict:
        """按候选编码顺序读取 CSV 文件。"""
        last_error = "未知错误"
        for encoding in self.config.csv_encoding_candidates:
            try:
                dataframe = pd.read_csv(file_path, encoding=encoding)
                return self._build_success_result(file_path, dataframe, encoding)
            except UnicodeDecodeError as error:
                last_error = str(error)
            except EmptyDataError:
                return self._build_error_result(file_path, "CSV 文件为空")
            except Exception as error:  # noqa: BLE001
                last_error = str(error)
                continue

        return {
            "status": "error",
            "message": "无法识别 CSV 文件编码或内容无效",
            "file_path": str(file_path),
            "details": last_error,
        }

    def _load_excel_file(self, file_path: Path) -> dict:
        """读取 Excel 文件。"""
        try:
            dataframe = pd.read_excel(file_path)
        except Exception as error:  # noqa: BLE001
            return self._build_error_result(file_path, f"Excel 文件读取失败: {error}")
        return self._build_success_result(file_path, dataframe, None)

    def _build_success_result(self, file_path: Path, dataframe: pd.DataFrame, encoding: str | None) -> dict:
        """构建统一的成功返回结构。"""
        return {
            "status": "success",
            "file_path": str(file_path),
            "file_type": file_path.suffix.lower().lstrip("."),
            "encoding": encoding,
            "dataframe": dataframe,
            "summary": self._build_summary(dataframe),
        }

    def _build_error_result(self, file_path: Path, message: str, **extra_fields: object) -> dict:
        """构建统一的失败返回结构。"""
        result = {
            "status": "error",
            "message": message,
            "file_path": str(file_path),
        }
        result.update(extra_fields)
        return result

    def _build_summary(self, dataframe: pd.DataFrame) -> dict:
        """生成基础数据摘要。"""
        numeric_summary = dataframe.describe(include=["number"]).to_dict() if not dataframe.empty else {}
        return {
            "rows": int(dataframe.shape[0]),
            "columns": int(dataframe.shape[1]),
            "column_names": list(dataframe.columns),
            "dtypes": {column: str(dtype) for column, dtype in dataframe.dtypes.items()},
            "missing_values": {column: int(value) for column, value in dataframe.isna().sum().items()},
            "numeric_summary": numeric_summary,
        }
