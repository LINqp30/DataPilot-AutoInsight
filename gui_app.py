"""DataPilot Agent 2.0 图形界面入口。"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from tkinter import BooleanVar, StringVar, Text, Tk, filedialog, messagebox
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from orchestrator_agent import OrchestratorAgent

CHART_OPTIONS = {
    "趋势图": ("line", "观察长期变化和阶段性拐点"),
    "对比图": ("bar", "比较不同年份或样本的高低"),
    "关系图": ("scatter", "查看两个指标是否同步变化"),
    "分布图": ("hist", "了解数值集中区间和离散程度"),
    "异常值图": ("box", "识别异常波动和极端值"),
    "相关性图": ("heatmap", "查看多个指标之间的相关性"),
}
DEMO_QUERY = "分析1995到2024年人均食物年支出趋势，并说明收入、价格指数与食物支出的关系"
DEMO_FILE = Path(r"E:\数据分析项目\1995—2024 共 30 年人均食物年支出数据.csv")


class DataPilotGUI:
    """负责提供文件选择和一键分析界面。"""

    def __init__(self) -> None:
        """初始化图形界面。"""
        self.root = Tk()
        self.root.title("DataPilot AutoInsight 中文数据分析智能体")
        self.root.geometry("1080x760")
        self.root.minsize(960, 680)
        self.root.configure(bg="#EEF2F7")

        self.file_path = StringVar(value=str(DEMO_FILE) if DEMO_FILE.exists() else "")
        self.status_text = StringVar(value="准备就绪：选择数据文件后点击开始分析")
        self.chart_vars = {label: BooleanVar(value=True) for label in CHART_OPTIONS}
        self.output_text: ScrolledText | None = None
        self.query_text: Text | None = None
        self.progress: ttk.Progressbar | None = None
        self.run_button: ttk.Button | None = None
        self.open_report_button: ttk.Button | None = None
        self.open_output_button: ttk.Button | None = None
        self.copy_activity_button: ttk.Button | None = None
        self.latest_result: dict | None = None

        self._configure_style()
        self._build_layout()

    def run(self) -> None:
        """启动图形界面。"""
        self.root.mainloop()

    def _configure_style(self) -> None:
        """配置界面主题。"""
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Root.TFrame", background="#EEF2F7")
        style.configure("Card.TFrame", background="#FFFFFF", relief="flat")
        style.configure("Title.TLabel", background="#EEF2F7", foreground="#0F172A", font=("Microsoft YaHei UI", 22, "bold"))
        style.configure("Subtitle.TLabel", background="#EEF2F7", foreground="#475569", font=("Microsoft YaHei UI", 10))
        style.configure("CardTitle.TLabel", background="#FFFFFF", foreground="#0F172A", font=("Microsoft YaHei UI", 12, "bold"))
        style.configure("Body.TLabel", background="#FFFFFF", foreground="#475569", font=("Microsoft YaHei UI", 9))
        style.configure("Status.TLabel", background="#E0F2FE", foreground="#075985", font=("Microsoft YaHei UI", 9))
        style.configure("Primary.TButton", font=("Microsoft YaHei UI", 10, "bold"), padding=(16, 8))
        style.configure("Secondary.TButton", font=("Microsoft YaHei UI", 9), padding=(12, 6))
        style.configure("TCheckbutton", background="#FFFFFF", foreground="#334155", font=("Microsoft YaHei UI", 9))
        style.map("Primary.TButton", background=[("active", "#1D4ED8")])

    def _build_layout(self) -> None:
        """构建界面布局。"""
        container = ttk.Frame(self.root, style="Root.TFrame", padding=24)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(3, weight=1)

        ttk.Label(container, text="DataPilot AutoInsight", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            container,
            text="多 Agent 自动完成读表、选指标、画图、写中文报告，并自动整理 Xiaomi MiMo 100T 活动所需项目描述和证明材料。",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 18))

        self._build_file_card(container).grid(row=2, column=0, sticky="ew", pady=(0, 14))
        self._build_result_card(container).grid(row=3, column=0, sticky="nsew")
        self._build_status_bar(container).grid(row=4, column=0, sticky="ew", pady=(12, 0))

    def _build_file_card(self, parent: ttk.Frame) -> ttk.Frame:
        card = ttk.Frame(parent, style="Card.TFrame", padding=18)
        card.columnconfigure(1, weight=1)
        card.columnconfigure(2, weight=0)

        ttk.Label(card, text="1. 选择数据文件", style="CardTitle.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(card, text="支持 CSV / Excel。默认演示数据为 1995—2024 年人均食物支出。", style="Body.TLabel").grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(2, 10),
        )
        ttk.Entry(card, textvariable=self.file_path).grid(row=2, column=0, columnspan=2, sticky="ew", padx=(0, 10))
        ttk.Button(card, text="浏览文件", style="Secondary.TButton", command=self._select_file).grid(row=2, column=2)

        ttk.Label(card, text="2. 描述分析目标", style="CardTitle.TLabel").grid(row=3, column=0, columnspan=3, sticky="w", pady=(16, 6))
        self.query_text = Text(card, height=4, wrap="word", relief="solid", borderwidth=1, font=("Microsoft YaHei UI", 10))
        self.query_text.insert("1.0", DEMO_QUERY)
        self.query_text.grid(row=4, column=0, columnspan=3, sticky="ew")
        ttk.Button(card, text="填入活动示例需求", style="Secondary.TButton", command=self._fill_demo_query).grid(row=5, column=0, sticky="w", pady=(10, 0))

        ttk.Label(card, text="3. 选择图表视角", style="CardTitle.TLabel").grid(row=6, column=0, columnspan=3, sticky="w", pady=(16, 6))
        chart_frame = ttk.Frame(card, style="Card.TFrame")
        chart_frame.grid(row=7, column=0, columnspan=3, sticky="ew")
        chart_frame.columnconfigure((0, 1, 2), weight=1)
        for index, (label, (_, description)) in enumerate(CHART_OPTIONS.items()):
            item = ttk.Frame(chart_frame, style="Card.TFrame")
            item.grid(row=index // 3, column=index % 3, sticky="ew", padx=(0, 14), pady=4)
            ttk.Checkbutton(item, text=label, variable=self.chart_vars[label]).pack(anchor="w")
            ttk.Label(item, text=description, style="Body.TLabel").pack(anchor="w", padx=(22, 0))

        action_frame = ttk.Frame(card, style="Card.TFrame")
        action_frame.grid(row=8, column=0, columnspan=3, sticky="ew", pady=(18, 0))
        self.run_button = ttk.Button(action_frame, text="开始一键分析", style="Primary.TButton", command=self._run_analysis)
        self.run_button.pack(side="left")
        self.open_report_button = ttk.Button(action_frame, text="打开报告", style="Secondary.TButton", command=self._open_report, state="disabled")
        self.open_report_button.pack(side="left", padx=(10, 0))
        self.open_output_button = ttk.Button(action_frame, text="打开输出目录", style="Secondary.TButton", command=self._open_output_dir, state="disabled")
        self.open_output_button.pack(side="left", padx=(10, 0))
        self.copy_activity_button = ttk.Button(action_frame, text="复制活动申请文案", style="Secondary.TButton", command=self._copy_activity_copy, state="disabled")
        self.copy_activity_button.pack(side="left", padx=(10, 0))
        self.progress = ttk.Progressbar(action_frame, mode="indeterminate", length=180)
        self.progress.pack(side="right", padx=(10, 0))
        return card

    def _build_result_card(self, parent: ttk.Frame) -> ttk.Frame:
        card = ttk.Frame(parent, style="Card.TFrame", padding=18)
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)
        ttk.Label(card, text="4. 分析结果", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w")
        self.output_text = ScrolledText(card, height=16, wrap="word", relief="solid", borderwidth=1, font=("Microsoft YaHei UI", 10))
        self.output_text.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        self.output_text.insert(
            "end",
            "等待开始分析。\n\n完成后这里会展示数据规模、分析模式、图表数量、PDF 报告路径、核心结论，以及可直接粘贴到 Xiaomi MiMo 100T 表单的项目描述。",
        )
        return card

    def _build_status_bar(self, parent: ttk.Frame) -> ttk.Frame:
        bar = ttk.Frame(parent, style="Root.TFrame")
        bar.columnconfigure(0, weight=1)
        ttk.Label(bar, textvariable=self.status_text, style="Status.TLabel", padding=(12, 8)).grid(row=0, column=0, sticky="ew")
        return bar

    def _select_file(self) -> None:
        """弹窗选择数据文件。"""
        selected = filedialog.askopenfilename(
            title="选择需要分析的数据文件",
            filetypes=[("数据文件", "*.csv *.xlsx *.xls"), ("所有文件", "*.*")],
        )
        if selected:
            self.file_path.set(selected)

    def _fill_demo_query(self) -> None:
        if self.query_text is None:
            return
        self.query_text.delete("1.0", "end")
        self.query_text.insert("1.0", DEMO_QUERY)

    def _run_analysis(self) -> None:
        """执行一键分析。"""
        query = self._get_query()
        file_path = self.file_path.get()
        chart_types = self._selected_chart_types()
        self._set_running(True)
        self._render_message("正在分析数据，请稍候。系统会自动读取表格、生成图表并写入 PDF 报告……")
        threading.Thread(target=self._run_analysis_worker, args=(file_path, query, chart_types), daemon=True).start()

    def _run_analysis_worker(self, file_path: str, query: str, chart_types: list[str]) -> None:
        try:
            result = run_analysis_from_gui(file_path, query, chart_types)
        except Exception as error:  # noqa: BLE001
            result = {"status": "error", "message": f"分析过程异常：{error}"}
        self.root.after(0, self._finish_analysis, result)

    def _finish_analysis(self, result: dict) -> None:
        self.latest_result = result
        self._set_running(False)
        self._render_result(result)
        if result.get("status") == "success":
            self.status_text.set("分析完成：报告和图表已生成，可打开报告或输出目录查看")
            self._set_output_buttons_enabled(True)
            messagebox.showinfo("分析完成", f"报告已生成：{result.get('report', {}).get('report_path', '-')}")
            return
        self.status_text.set("分析失败：请根据错误提示调整文件或分析需求")
        self._set_output_buttons_enabled(False)
        messagebox.showerror("分析失败", result.get("message", "未知错误"))

    def _set_running(self, is_running: bool) -> None:
        if self.run_button is not None:
            self.run_button.configure(state="disabled" if is_running else "normal")
        if self.progress is not None:
            if is_running:
                self.progress.start(12)
                self.status_text.set("分析中：多 Agent 正在协同处理，请不要关闭窗口")
            else:
                self.progress.stop()

    def _set_output_buttons_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        if self.open_report_button is not None:
            self.open_report_button.configure(state=state)
        if self.open_output_button is not None:
            self.open_output_button.configure(state=state)
        if self.copy_activity_button is not None:
            self.copy_activity_button.configure(state=state)

    def _selected_chart_types(self) -> list[str]:
        """返回用户选择的图表类型。"""
        return [CHART_OPTIONS[label][0] for label, var in self.chart_vars.items() if var.get()]

    def _get_query(self) -> str:
        if self.query_text is None:
            return ""
        return self.query_text.get("1.0", "end").strip()

    def _render_message(self, message: str) -> None:
        if self.output_text is None:
            return
        self.output_text.delete("1.0", "end")
        self.output_text.insert("end", message)

    def _render_result(self, result: dict) -> None:
        """在界面中展示分析结果。"""
        self._render_message(format_gui_result(result))

    def _open_report(self) -> None:
        report_path = self._current_report_path()
        if not report_path:
            messagebox.showwarning("暂无报告", "请先完成一次成功分析。")
            return
        os.startfile(report_path)  # type: ignore[attr-defined]

    def _open_output_dir(self) -> None:
        report_path = self._current_report_path()
        if report_path:
            os.startfile(str(Path(report_path).parent))  # type: ignore[attr-defined]
            return
        os.startfile(str(Path(r"E:\数据分析项目\outputs")))  # type: ignore[attr-defined]

    def _copy_activity_copy(self) -> None:
        if not self.latest_result or self.latest_result.get("status") != "success":
            messagebox.showwarning("暂无申请文案", "请先完成一次成功分析。")
            return
        copy_text = build_activity_application_copy(self.latest_result)
        self.root.clipboard_clear()
        self.root.clipboard_append(copy_text)
        self.status_text.set("活动申请文案已复制：可粘贴到 Xiaomi MiMo 100T 表单第 04 题")
        messagebox.showinfo("已复制", "活动申请文案已复制到剪贴板。")

    def _current_report_path(self) -> str:
        if not self.latest_result:
            return ""
        return self.latest_result.get("report", {}).get("report_path", "")


def run_analysis_from_gui(file_path: str, query: str, chart_types: list[str] | None = None) -> dict:
    """从 GUI 参数运行分析流程。"""
    if not file_path:
        return {"status": "error", "message": "请先选择 CSV 或 Excel 数据文件"}
    if not query.strip():
        return {"status": "error", "message": "请输入想分析的问题，例如：分析人均食物年支出趋势"}
    orchestrator = OrchestratorAgent()
    return orchestrator.process(Path(file_path), query.strip(), chart_types or None)


def format_gui_result(result: dict) -> str:
    """格式化 GUI 结果文本。"""
    if result.get("status") == "error":
        return _format_gui_error(result)

    data = result.get("data", {})
    summary = data.get("summary", {})
    insight = result.get("insight", {})
    analysis = result.get("analysis", {})
    report = result.get("report", {})
    chart_paths = analysis.get("chart_paths", [])
    insights = analysis.get("insights", []) or insight.get("insights", [])
    sections = report.get("sections", [])

    lines = [
        "运行状态：success",
        f"分析模式：{insight.get('mode', '-')}",
        f"数据规模：{summary.get('rows', 0)} 行 × {summary.get('columns', 0)} 列",
        f"图表数量：{len(chart_paths)} 张",
        f"报告路径：{report.get('report_path', '-')}",
        f"报告章节：{', '.join(sections) if sections else '-'}",
        "",
        "图表路径：",
    ]
    lines.extend(f"- {path}" for path in chart_paths) if chart_paths else lines.append("- 暂无图表")
    lines.extend(["", "核心结论："])
    lines.extend(f"{index}. {item}" for index, item in enumerate(insights, start=1)) if insights else lines.append("1. 暂无分析结论")
    lines.extend(
        [
            "",
            "Xiaomi MiMo 100T 表单要点：",
            "- AI 工具：Claude Code / Cursor 类编码工具；底层模型：Claude 系列，可扩展接入 MiMo API。",
            "- 项目证明：GUI 运行截图、PDF 报告、outputs/charts 图表、pytest 通过截图、GitHub 项目链接。",
            "- 点击“复制活动申请文案”可复制第 04 题可粘贴版本。",
            "",
            "下一步建议：",
            "- 打开 PDF 报告，截图报告封面、图表页和结论页作为活动证明。",
            "- 若要体现 Token Plan / 赠金额度价值，可配置 MiMo API 或 ANTHROPIC_API_KEY 增强图表推荐和业务洞察。",
        ]
    )
    return "\n".join(lines)


def build_activity_application_copy(result: dict) -> str:
    """生成 Xiaomi MiMo 100T 活动表单可粘贴文案。"""
    data = result.get("data", {})
    summary = data.get("summary", {})
    insight = result.get("insight", {})
    analysis = result.get("analysis", {})
    report = result.get("report", {})
    chart_paths = analysis.get("chart_paths", [])
    insights = analysis.get("insights", []) or insight.get("insights", [])
    insight_text = "；".join(insights[:3]) if insights else "系统已完成数据摘要、图表生成和中文报告输出。"
    return (
        "我构建了 DataPilot AutoInsight，一个面向非专业用户的中文数据分析智能体。"
        "项目解决的核心痛点是：普通用户拥有 CSV/Excel 数据，却不知道如何选指标、选图表、解释趋势和异常，也难以快速产出结构化报告。"
        "系统采用多 Agent 协作：Orchestrator Agent 负责串联流程，Data Agent 自动读取表格并识别字段、缺失值和数值统计，"
        "Insight Agent 根据自然语言需求生成分析计划并可扩展接入 MiMo API/Claude API，Code Agent 自动生成中文图表，Report Agent 输出中文 PDF 报告。"
        f"本次演示数据规模为 {summary.get('rows', 0)} 行、{summary.get('columns', 0)} 列，分析模式为 {insight.get('mode', '-')}，"
        f"已生成 {len(chart_paths)} 张图表和 PDF 报告：{report.get('report_path', '-')}。"
        f"核心结果包括：{insight_text}"
        "该项目非常适合 Token Plan / 赠金额度使用场景：本地规则负责确定性读取、统计和绘图，模型额度用于增强图表推荐、分析假设、中文业务洞察和报告表达，"
        "既能展示真实 Agent 工作流，也能在没有 API Key 时保持可演示。证明材料包括 GUI 运行截图、outputs/charts 图表、outputs/reports PDF 报告、pytest 全量通过截图和项目代码链接。"
    )


def _format_gui_error(result: dict) -> str:
    message = result.get("message", "未知错误")
    suggestions = {
        "文件不存在": "请重新选择本机存在的 CSV 或 Excel 文件。",
        "不支持的文件类型": "请使用 .csv、.xlsx 或 .xls 文件。",
        "数据为空，无法生成图表": "请换用包含数据行的表格。",
        "缺少可用于绘图的数值列": "请确认表格中至少有一列数值型指标。",
    }
    suggestion = suggestions.get(message, "请检查文件、分析需求和数据格式后重试。")
    lines = [
        "运行状态：error",
        f"错误信息：{message}",
        f"处理建议：{suggestion}",
    ]
    if result.get("file_path"):
        lines.append(f"相关文件：{result['file_path']}")
    return "\n".join(lines)


def main() -> None:
    """运行 DataPilot 图形界面。"""
    DataPilotGUI().run()


if __name__ == "__main__":
    main()
