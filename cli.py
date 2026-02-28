#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Job Hunting Assistant - 统一版交互式 CLI
功能最完善的版本，支持：
- 实时思考过程展示
- 结构化日志查看
- 多种格式导出
- 简洁的交互界面
"""

import json
import sys
import time
from pathlib import Path
from typing import Optional

try:
    import httpx
    from rich.console import Console
    from rich.live import Live
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich.prompt import Prompt
    from rich.progress import Spinner, TextColumn
    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    print("请安装依赖: pip install httpx rich")
    sys.exit(1)

console = Console()

BASE_URL = "http://localhost:8000"
API_TIMEOUT = 300.0


class ResearchCLI:
    """企业调研 CLI - 统一版"""
    
    def __init__(self):
        self.console = Console()
        self.session = httpx.Client(timeout=API_TIMEOUT)
        self.current_report = None
        self.current_company = None
        self.current_task_id = None
        self.cached_candidates = []  # 缓存候选企业列表
        self.cached_company_name = None  # 缓存查询的企业名称
    
    def print_header(self):
        """打印欢迎界面"""
        self.console.print("\n")
        self.console.print(
            Panel.fit(
                Text("Job Hunting Assistant", style="bold blue", justify="center") +
                Text("\nAI 驱动的企业调研助手", style="dim", justify="center") +
                Text("\n支持: 实时进度 | 结构化报告 | 多格式导出", style="green", justify="center"),
                title="🚀",
                border_style="blue"
            )
        )
        self.console.print("\n")
    
    def check_service(self) -> bool:
        """检查服务是否运行"""
        try:
            response = self.session.get(f"{BASE_URL}/api/v1/health")
            if response.status_code == 200:
                self.console.print("[green]✓[/green] 服务连接正常")
                return True
            return False
        except Exception as e:
            self.console.print(f"[red]✗[/red] 无法连接到服务: {e}")
            return False
    
    def stream_research_process(self, task_id: str):
        """使用 SSE 接收流式日志 - 改进版，显示所有思考过程"""
        logs = []
        displayed_log_ids = set()  # 跟踪已显示的日志ID

        self.console.print("\n[bold cyan]🤖 AI 思考过程[/bold cyan]")
        self.console.print("-" * 60)

        try:
            with self.session.stream(
                "GET",
                f"{BASE_URL}/api/v1/company/search/{task_id}/stream",
                timeout=300.0
            ) as response:

                if response.status_code != 200:
                    self.console.print(f"[red]SSE 连接失败: {response.status_code}[/red]")
                    return []

                thinking_output = []

                for line in response.iter_lines():
                    if not line or not line.startswith("data: "):
                        continue

                    try:
                        data = json.loads(line[6:])
                        event_type = data.get("event", "unknown")

                        if event_type == "completed":
                            self.console.print("[green]✅ 调研完成！[/green]")
                            break

                        elif event_type == "error":
                            self.console.print(f"[red]❌ 错误: {data.get('error', '未知错误')}[/red]")
                            break

                        elif event_type == "timeout":
                            self.console.print("[yellow]⏱️ 等待超时[/yellow]")
                            break

                        elif event_type == "step_execution":
                            step = data.get("step", "")
                            status = data.get("status", "")
                            details = data.get("details", "")
                            timestamp = data.get("timestamp", "")

                            # 使用timestamp+step+status作为唯一标识，确保每个状态变化都显示
                            log_id = f"{timestamp}_{step}_{status}"
                            if log_id in displayed_log_ids:
                                continue
                            displayed_log_ids.add(log_id)

                            if status == "error":
                                color = "red"
                                icon = "❌"
                            elif status == "completed":
                                color = "green"
                                icon = "✅"
                            elif status == "processing":
                                color = "blue"
                                icon = "🔄"
                            elif status == "skipped":
                                color = "dim"
                                icon = "⏭️"
                            else:
                                color = "white"
                                icon = "ℹ️"

                            log_msg = f"{icon} [bold {color}]{step}[/bold {color}]"
                            if details:
                                log_msg += f": {details}"

                            self.console.print(log_msg)
                            logs.append(data)

                        else:
                            msg = data.get("message", "")
                            if msg:
                                self.console.print(f"[dim]ℹ️ {msg}[/dim]")

                    except json.JSONDecodeError:
                        continue
                    except Exception as e:
                        continue

                return logs

        except Exception as e:
            self.console.print(f"[red]SSE 连接错误: {e}[/red]")
            return []
                
    def display_report(self, report_data: dict):
        """展示调研报告"""
        # 优先使用 company_name，如果不存在则从 company_info 获取
        company_name = report_data.get("company_name")
        if not company_name and report_data.get("company_info"):
            company_info = report_data["company_info"]
            if isinstance(company_info, dict):
                company_name = company_info.get("name")
            elif hasattr(company_info, 'name'):
                company_name = company_info.name
        
        if not company_name:
            company_name = "未知企业"
        
        report = report_data.get("report", {})
        
        if not report:
            self.console.print("[red]✗ 报告数据为空[/red]")
            return
        
        self.current_report = report
        self.current_company = company_name
        
        self.console.print("\n")
        
        # 报告标题
        generated_at = report.get('generated_at', 'N/A')
        if isinstance(generated_at, str) and len(generated_at) > 19:
            generated_at = generated_at[:19]
        
        self.console.print(
            Panel(
                f"[bold blue]{company_name}[/bold blue] 企业调研报告\n"
                f"[dim]生成时间: {generated_at}[/dim]",
                border_style="green",
                title="📊"
            )
        )
        
        # 综合评分
        overall_score = report.get("overall_score", 0)
        score_color = "green" if overall_score >= 80 else "yellow" if overall_score >= 60 else "red"
        
        score_panel = Panel(
            f"[bold {score_color}]综合评分: {overall_score}/100[/bold {score_color}]",
            title="⭐ 评分",
            border_style=score_color
        )
        self.console.print(score_panel)
        
        # 数据摘要
        data_summary = report.get("data_summary", {})
        summary_table = Table(title="📈 数据摘要", show_header=True)
        summary_table.add_column("数据类型", style="cyan")
        summary_table.add_column("数量", style="green", justify="right")
        
        summary_table.add_row("薪资数据", str(data_summary.get("salary_count", 0)))
        summary_table.add_row("员工评价", str(data_summary.get("review_count", 0)))
        summary_table.add_row("新闻舆情", str(data_summary.get("news_count", 0)))
        summary_table.add_row("风险信息", str(data_summary.get("risk_count", 0)))
        
        self.console.print(summary_table)
        
        # 报告内容
        content = report.get("content", "")
        if content:
            self.console.print("\n[bold cyan]📝 调研报告内容[/bold cyan]")
            self.console.print("-" * 60)
            md = Markdown(content)
            self.console.print(md)
            self.console.print("-" * 60)
    
    def show_menu(self) -> str:
        """显示交互式菜单"""
        self.console.print("\n[bold cyan]📋 请选择操作:[/bold cyan]\n")
        
        menu_table = Table(show_header=False, border_style="blue")
        menu_table.add_column("选项", style="green", justify="center")
        menu_table.add_column("操作", style="white")
        
        menu_table.add_row("1", "💾 下载调研报告")
        menu_table.add_row("2", "🔍 调研其他企业")
        menu_table.add_row("3", "📂 查看日志文件")
        menu_table.add_row("4", "👋 退出程序")
        
        self.console.print(menu_table)
        self.console.print()
        
        choice = Prompt.ask("请输入选项", choices=["1", "2", "3", "4"], default="1")
        return choice
    
    def download_report(self):
        """下载报告"""
        if not self.current_report:
            self.console.print("[red]✗ 没有可下载的报告[/red]")
            return
        
        self.console.print("\n[bold cyan]💾 选择导出格式:[/bold cyan]\n")
        
        format_table = Table(show_header=False, border_style="blue")
        format_table.add_column("选项", style="green", justify="center")
        format_table.add_column("格式", style="white")
        
        format_table.add_row("1", "📄 Markdown (.md) - 推荐，可保留格式")
        format_table.add_row("2", "📝 Word (.docx)")
        format_table.add_row("3", "📑 PDF (.pdf) - 可能因环境限制失败")
        format_table.add_row("4", "📋 JSON (.json)")
        format_table.add_row("5", "↩️ 返回")
        
        self.console.print(format_table)
        self.console.print()
        
        choice = Prompt.ask("请输入选项", choices=["1", "2", "3", "4", "5"], default="1")
        
        if choice == "5":
            return
        
        format_map = {"1": "markdown", "2": "word", "3": "pdf", "4": "json"}
        fmt = format_map.get(choice, "markdown")
        
        try:
            response = self.session.get(
                f"{BASE_URL}/api/v1/report/download/{self.current_task_id}?format={fmt}"
            )
            
            if response.status_code == 200:
                downloads_dir = Path.home() / "Downloads"
                downloads_dir.mkdir(exist_ok=True)
                
                # 从响应头获取实际企业名称，如果没有则使用当前企业名称
                company_name = response.headers.get('X-Company-Name', self.current_company)
                # 清理文件名中的非法字符
                import re
                company_name = re.sub(r'[<>:"/\\|?*]', '', company_name).strip()
                if not company_name:
                    company_name = self.current_company or "未知企业"
                
                ext = {"markdown": "md", "word": "docx", "pdf": "pdf", "json": "json"}
                filename = f"{company_name}_调研报告.{ext.get(fmt, fmt)}"
                filepath = downloads_dir / filename
                
                with open(filepath, "wb") as f:
                    f.write(response.content)
                
                self.console.print(f"[green]✓ 报告已保存到:[/green] {filepath}")
            elif response.status_code == 400 and "PDF" in response.text:
                self.console.print("[yellow]⚠️ PDF导出失败，可能是环境缺少依赖[/yellow]")
                self.console.print("[cyan]💡 建议选择 Markdown 或 Word 格式[/cyan]")
            else:
                try:
                    error_data = response.json()
                    error_msg = error_data.get("detail", response.text)
                except:
                    error_msg = response.text
                self.console.print(f"[red]✗ 下载失败: {error_msg}[/red]")
        
        except Exception as e:
            self.console.print(f"[red]✗ 下载错误: {e}[/red]")
    
    def view_log_files(self):
        """查看日志文件列表"""
        logs_dir = Path("logs")
        
        if not logs_dir.exists():
            self.console.print("[yellow]⚠️ 日志目录不存在[/yellow]")
            return
        
        self.console.print("\n[bold cyan]📂 日志文件列表:[/bold cyan]\n")
        
        for subdir in ["agent", "api", "system"]:
            subdir_path = logs_dir / subdir
            if subdir_path.exists():
                self.console.print(f"\n[bold]{subdir}/[/bold]")
                files = sorted(subdir_path.glob("*.jsonl*"))
                for f in files[:5]:  # 只显示最近5个
                    size = f.stat().st_size / 1024  # KB
                    self.console.print(f"  - {f.name} ({size:.1f} KB)")
    
    def validate_company_name(self, company_name: str) -> tuple[bool, str]:
        """
        验证企业名称是否合法并确认企业存在
        返回: (是否有效, 确认后的企业名称)
        """
        # 1. 检查非法字符
        import re
        illegal_chars = re.findall(r'[<>:"/\\|?*\x00-\x1f]', company_name)
        if illegal_chars:
            self.console.print(f"[red]✗ 企业名称包含非法字符: {set(illegal_chars)}[/red]")
            return False, ""
        
        # 2. 检查长度
        if len(company_name) < 2:
            self.console.print("[red]✗ 企业名称太短，请至少输入2个字符[/red]")
            return False, ""
        
        if len(company_name) > 50:
            self.console.print("[red]✗ 企业名称太长，请控制在50个字符以内[/red]")
            return False, ""
        
        # 3. 调用模糊匹配API确认企业存在
        self.console.print(f"[cyan]🔍 正在搜索 '{company_name}'...[/cyan]")
        
        try:
            response = self.session.get(
                f"{BASE_URL}/api/v1/company/fuzzy-match",
                params={"company_name": company_name}
            )
            
            if response.status_code != 200:
                self.console.print("[red]✗ 企业名称验证失败，请稍后重试[/red]")
                return False, ""
            
            result = response.json()
            
            if not result.get("success"):
                # 未找到匹配的企业
                self.console.print(f"[yellow]⚠️ {result.get('message', '未找到相关企业')}[/yellow]")
                if result.get("suggestions"):
                    self.console.print("\n[dim]建议：[/dim]")
                    for suggestion in result.get("suggestions", []):
                        self.console.print(f"  • {suggestion}")
                return False, ""
            
            candidates = result.get("candidates", [])
            
            # 缓存候选企业列表
            self.cached_candidates = candidates
            self.cached_company_name = company_name
            
            if len(candidates) == 1:
                # 只有一个匹配项，直接确认
                confirmed_name = candidates[0]["name"]
                if confirmed_name != company_name:
                    self.console.print(f"[green]✓ 自动匹配到: {confirmed_name}[/green]")
                return True, confirmed_name
            
            # 多个匹配项，让用户选择
            self.console.print(f"\n[yellow]⚠️ {result.get('message')}[/yellow]\n")
            
            # 显示数据来源
            data_sources = result.get("data_sources", [])
            if data_sources:
                self.console.print(f"[dim]数据来源: {', '.join(data_sources)}[/dim]\n")
            
            # 显示候选列表（带详细信息）
            candidate_table = Table(title="🔍 匹配到的企业", show_header=True, border_style="blue")
            candidate_table.add_column("序号", style="cyan", justify="center")
            candidate_table.add_column("企业名称", style="white", min_width=20)
            candidate_table.add_column("来源", style="green")
            candidate_table.add_column("额外信息", style="dim")
            
            for idx, candidate in enumerate(candidates, 1):
                # 构建额外信息
                extra_info_parts = []
                extra_info = candidate.get("extra_info", {})
                if extra_info:
                    if extra_info.get("成立日期"):
                        extra_info_parts.append(f"成立: {extra_info['成立日期']}")
                    if extra_info.get("注册资本"):
                        extra_info_parts.append(f"资本: {extra_info['注册资本']}")
                    if extra_info.get("法定代表人"):
                        extra_info_parts.append(f"法人: {extra_info['法定代表人']}")
                
                # 标记推断结果
                if candidate.get("is_inferred"):
                    extra_info_parts.append("[推断]")
                
                extra_str = " | ".join(extra_info_parts) if extra_info_parts else "-"
                
                # 企业名称样式
                name = candidate.get("name", "未知")
                if candidate.get("is_inferred"):
                    name = f"{name} [推测]"
                
                candidate_table.add_row(
                    str(idx),
                    name,
                    candidate.get("source", "企业信息平台"),
                    extra_str
                )
            
            self.console.print(candidate_table)
            self.console.print()
            
            # 让用户选择
            choices = [str(i) for i in range(1, len(candidates) + 1)] + ["0"]
            choice = Prompt.ask(
                "请选择要调研的企业 (输入序号，输入0重新输入企业名称)",
                choices=choices,
                default="1"
            )
            
            if choice == "0":
                return False, ""
            
            selected_company = candidates[int(choice) - 1]["name"]
            self.console.print(f"[green]✓ 已选择: {selected_company}[/green]\n")
            return True, selected_company
            
        except Exception as e:
            self.console.print(f"[yellow]⚠️ 企业名称验证出错: {e}，将继续使用输入的名称[/yellow]")
            # 验证出错时，仍然允许继续（降级处理）
            return True, company_name
    
    def show_cached_candidates(self) -> Optional[str]:
        """显示缓存的候选企业列表，让用户重新选择"""
        if not self.cached_candidates:
            self.console.print("[red]✗ 没有缓存的企业列表，请重新搜索[/red]\n")
            return None
        
        self.console.print(f"\n[yellow]🔄 重新选择企业 (搜索词: {self.cached_company_name})[/yellow]\n")
        
        # 显示候选列表
        candidate_table = Table(title="🔍 匹配到的企业", show_header=True, border_style="blue")
        candidate_table.add_column("序号", style="cyan", justify="center")
        candidate_table.add_column("企业名称", style="white", min_width=20)
        candidate_table.add_column("来源", style="green")
        candidate_table.add_column("额外信息", style="dim")
        
        for idx, candidate in enumerate(self.cached_candidates, 1):
            extra_info_parts = []
            extra_info = candidate.get("extra_info", {})
            if extra_info:
                if extra_info.get("成立日期"):
                    extra_info_parts.append(f"成立: {extra_info['成立日期']}")
                if extra_info.get("注册资本"):
                    extra_info_parts.append(f"资本: {extra_info['注册资本']}")
                if extra_info.get("法定代表人"):
                    extra_info_parts.append(f"法人: {extra_info['法定代表人']}")
            
            if candidate.get("is_inferred"):
                extra_info_parts.append("[推断]")
            
            extra_str = " | ".join(extra_info_parts) if extra_info_parts else "-"
            
            name = candidate.get("name", "未知")
            if candidate.get("is_inferred"):
                name = f"{name} [推测]"
            
            candidate_table.add_row(
                str(idx),
                name,
                candidate.get("source", "企业信息平台"),
                extra_str
            )
        
        self.console.print(candidate_table)
        self.console.print()
        
        # 让用户选择
        choices = [str(i) for i in range(1, len(self.cached_candidates) + 1)] + ["0"]
        choice = Prompt.ask(
            "请选择要调研的企业 (输入序号，输入0返回重新输入企业名称)",
            choices=choices,
            default="1"
        )
        
        if choice == "0":
            return None
        
        selected_company = self.cached_candidates[int(choice) - 1]["name"]
        self.console.print(f"[green]✓ 已选择: {selected_company}[/green]\n")
        return selected_company
    
    def research_company(self, company_name: str, depth: str = "detailed") -> Optional[dict]:
        """执行企业调研"""
        self.current_company = company_name
        
        self.console.print(f"\n[bold blue]🔍 开始调研: {company_name}[/bold blue]\n")
        
        try:
            # 创建调研任务
            depth_map = {
                "basic": ["general"],
                "detailed": ["general", "reviews", "salary"],
                "comprehensive": ["general", "reviews", "salary", "news", "risks"]
            }
            search_types = depth_map.get(depth, ["general", "reviews", "salary"])
            
            response = self.session.post(
                f"{BASE_URL}/api/v1/company/search",
                json={
                    "company_name": company_name,
                    "search_types": search_types,
                    "include_reviews": "reviews" in search_types,
                    "include_salary": "salary" in search_types,
                    "deep_research_enabled": depth == "comprehensive"
                }
            )
            
            if response.status_code != 200:
                self.console.print(f"[red]✗ 创建任务失败: {response.text}[/red]")
                return None
            
            result = response.json()
            self.current_task_id = result.get("task_id")
            
            self.console.print(f"[green]✓ 任务已创建: {self.current_task_id}[/green]\n")
            
            # 使用 SSE 接收流式日志
            self.stream_research_process(self.current_task_id)
            
            # 获取最终结果
            response = self.session.get(
                f"{BASE_URL}/api/v1/company/search/{self.current_task_id}"
            )
            
            if response.status_code == 200:
                final_result = response.json()
                self.display_report(final_result)
                return final_result
            
        except Exception as e:
            self.console.print(f"[red]✗ 调研过程出错: {e}[/red]")
        
        return None
    
    def run(self):
        """主运行循环"""
        self.print_header()
        
        if not self.check_service():
            return
        
        self.console.print("[green]✓[/green] 准备就绪！\n")
        
        while True:
            try:
                company_name = Prompt.ask(
                    "[bold blue]请输入企业名称[/bold blue] (或输入 'exit' 退出)",
                    default=""
                ).strip()
                
                if not company_name:
                    continue
                
                if company_name.lower() in ["quit", "exit", "q"]:
                    self.console.print("\n[green]感谢使用，再见！[/green]\n")
                    break
                
                # 验证企业名称
                is_valid, confirmed_name = self.validate_company_name(company_name)
                if not is_valid:
                    continue
                
                company_name = confirmed_name
                
                # 选择调研深度
                while True:
                    self.console.print("\n[cyan]请选择调研深度:[/cyan]")
                    self.console.print("  [green]1.[/green] 基础调研")
                    self.console.print("  [green]2.[/green] 详细调研 [yellow]★推荐[/yellow]")
                    self.console.print("  [green]3.[/green] 全面调研")
                    self.console.print("  [yellow]4.[/yellow] 重新选择企业")
                    
                    depth_input = Prompt.ask("输入序号", choices=["1", "2", "3", "4"], default="2").strip()
                    
                    if depth_input == "4":
                        # 重新选择企业
                        new_company = self.show_cached_candidates()
                        if new_company:
                            company_name = new_company
                            continue  # 重新显示调研深度选择
                        else:
                            # 用户选择返回，跳出外层循环重新输入企业名称
                            break
                    
                    depth_map = {"1": "basic", "2": "detailed", "3": "comprehensive"}
                    depth = depth_map.get(depth_input, "detailed")
                    break
                else:
                    # 用户选择返回重新输入企业名称
                    continue
                
                # 执行调研
                result = self.research_company(company_name, depth)
                
                if result:
                    # 显示交互式菜单
                    while True:
                        choice = self.show_menu()
                        
                        if choice == "1":
                            self.download_report()
                        elif choice == "2":
                            break
                        elif choice == "3":
                            self.view_log_files()
                        elif choice == "4":
                            self.console.print("\n[green]感谢使用，再见！[/green]\n")
                            return
                        
                        # 询问是否继续
                        if choice == "1":
                            cont = Prompt.ask("\n是否继续其他操作?", choices=["y", "n"], default="y")
                            if cont.lower() == "n":
                                break
                else:
                    self.console.print("[red]✗ 调研失败[/red]\n")
            
            except KeyboardInterrupt:
                self.console.print("\n\n[yellow]用户取消[/yellow]\n")
                break
            except Exception as e:
                self.console.print(f"\n[red]错误: {e}[/red]\n")


def main():
    """主入口"""
    try:
        cli = ResearchCLI()
        cli.run()
    except ImportError as e:
        console = Console()
        console.print(f"[red]缺少依赖: {e}[/red]")
        console.print("[yellow]请安装: pip install httpx rich[/yellow]")
        sys.exit(1)
    except Exception as e:
        console = Console()
        console.print(f"[red]程序错误: {e}[/red]")
        import traceback
        console.print(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()
