"""
GPT-Researcher 集成模块初始化
"""
from app.integrations.gpt_researcher.researcher import (
    GPTResearcherIntegration,
    gpt_researcher_integration,
)

__all__ = ["GPTResearcherIntegration", "gpt_researcher_integration"]
