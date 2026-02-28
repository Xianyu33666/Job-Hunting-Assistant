"""
集成使用示例
展示如何使用各个第三方工具集成
"""
import asyncio


async def example_markitdown():
    """MarkItDown使用示例"""
    from app.integrations import markitdown_integration
    
    # 初始化
    markitdown_integration.initialize()
    
    # 转换PDF为Markdown
    result = markitdown_integration.convert_document(
        file_path="/path/to/company_report.pdf",
        output_format="markdown"
    )
    
    if result["success"]:
        print(f"转换成功: {result['content'][:200]}...")
    else:
        print(f"转换失败: {result['error']}")
    
    # 生成PDF报告
    markdown_content = "# 企业调研报告\n\n## 字节跳动"
    pdf_result = markitdown_integration.convert_to_pdf(
        markdown_content=markdown_content,
        output_path="/path/to/output.pdf"
    )


async def example_gpt_researcher():
    """GPT-Researcher使用示例"""
    from app.integrations import gpt_researcher_integration
    
    # 初始化
    gpt_researcher_integration.initialize()
    
    # 深度调研企业
    result = await gpt_researcher_integration.research_company(
        company_name="字节跳动",
        report_type="research_report",
        focus_areas=["薪资", "工作环境", "发展前景"]
    )
    
    if result["success"]:
        print(f"调研完成，使用了 {len(result['sources'])} 个来源")
        print(f"报告长度: {len(result['report'])} 字符")
    else:
        print(f"调研失败: {result['error']}")
    
    # 深度研究模式
    deep_result = await gpt_researcher_integration.deep_research(
        topic="字节跳动 vs 腾讯 企业对比",
        breadth=3,
        depth=2
    )


async def example_browser_use():
    """Browser-Use使用示例"""
    from app.integrations import browser_use_integration
    
    # 初始化（异步）
    await browser_use_integration.initialize()
    
    # 抓取招聘平台
    result = await browser_use_integration.scrape_job_platform(
        company_name="字节跳动",
        platform="boss"
    )
    
    if result["success"]:
        print(f"抓取成功: {result['data']}")
    else:
        print(f"抓取失败: {result['error']}")
    
    # 抓取企业官网
    website_result = await browser_use_integration.scrape_company_website(
        website_url="https://www.bytedance.com"
    )
    
    # 执行自定义任务
    custom_result = await browser_use_integration.execute_custom_task(
        task="搜索字节跳动最近的新闻"
    )
    
    # 关闭浏览器
    await browser_use_integration.close()


async def example_docling():
    """Docling使用示例"""
    from app.integrations import docling_integration
    
    # 初始化
    docling_integration.initialize()
    
    # 解析文档
    result = docling_integration.parse_document(
        file_path="/path/to/job_description.pdf",
        extract_tables=True,
        extract_images=False
    )
    
    if result["success"]:
        print(f"解析成功，共 {result['metadata']['page_count']} 页")
        print(f"内容: {result['content'][:200]}...")
    else:
        print(f"解析失败: {result['error']}")
    
    # 解析职位描述
    jd_result = docling_integration.parse_job_description(
        file_path="/path/to/jd.pdf"
    )
    
    # 批量解析
    batch_results = docling_integration.batch_parse([
        "/path/to/file1.pdf",
        "/path/to/file2.docx"
    ])


async def example_mcp():
    """MCP使用示例"""
    from app.integrations.mcp_servers import (
        mcp_manager,
        mcp_job_tools,
        get_preset_server,
    )
    
    # 初始化MCP管理器
    await mcp_manager.initialize()
    
    # 获取预设配置并连接
    fetch_config = get_preset_server("fetch")
    connect_result = await mcp_manager.connect_server(
        server_name="fetch",
        command=fetch_config["command"],
        args=fetch_config["args"]
    )
    
    if connect_result["success"]:
        print(f"已连接，可用工具: {connect_result['tools']}")
        
        # 调用工具
        result = await mcp_manager.call_tool(
            server_name="fetch",
            tool_name="fetch_url",
            arguments={"url": "https://www.bytedance.com"}
        )
        print(f"获取结果: {result}")
    
    # 使用求职工具集
    search_result = await mcp_job_tools.search_company_with_mcp(
        company_name="字节跳动",
        search_engines=["brave-search"]
    )
    
    # 断开所有连接
    await mcp_manager.disconnect_all()


async def example_integration_manager():
    """集成管理器使用示例"""
    from app.integrations import integration_manager
    
    # 初始化所有集成
    results = await integration_manager.initialize_all()
    print(f"初始化结果: {results}")
    
    # 获取状态
    status = integration_manager.get_status()
    print(f"集成状态: {status}")
    
    # 使用各个集成
    if integration_manager.markitdown and integration_manager.markitdown.is_available:
        print("MarkItDown可用")
    
    if integration_manager.gpt_researcher and integration_manager.gpt_researcher.is_available:
        print("GPT-Researcher可用")
        result = await integration_manager.gpt_researcher.research_company(
            company_name="字节跳动"
        )
    
    if integration_manager.browser_use and integration_manager.browser_use.is_available:
        print("Browser-Use可用")
        result = await integration_manager.browser_use.scrape_job_platform(
            company_name="字节跳动",
            platform="boss"
        )
    
    if integration_manager.docling and integration_manager.docling.is_available:
        print("Docling可用")
        result = integration_manager.docling.parse_document("/path/to/file.pdf")
    
    if integration_manager.mcp and integration_manager.mcp.is_available:
        print("MCP可用")
    
    # 关闭所有集成
    await integration_manager.close_all()


# 运行示例
if __name__ == "__main__":
    print("=" * 50)
    print("集成使用示例")
    print("=" * 50)
    
    # 选择要运行的示例
    # asyncio.run(example_markitdown())
    # asyncio.run(example_gpt_researcher())
    # asyncio.run(example_browser_use())
    # asyncio.run(example_docling())
    # asyncio.run(example_mcp())
    # asyncio.run(example_integration_manager())
    
    print("\n请取消注释想要运行的示例函数")
