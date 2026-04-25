import os

from langchain_core.language_models import BaseChatModel


def get_llm() -> BaseChatModel:
    provider = os.environ.get("LLM_PROVIDER", "anthropic").lower()
    model = os.environ.get("LLM_MODEL", "")

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=model or "claude-sonnet-4-6-20251001")
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=model or "gpt-4o")
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=model or "llama3.1")
    raise ValueError(
        f"Unknown LLM_PROVIDER '{provider}'. Supported: anthropic, openai, ollama"
    )
