from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SafeSQL-Agent"
    app_env: str = "development"

    dashscope_api_key: str = Field(default="", alias="DASHSCOPE_API_KEY")
    dashscope_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        alias="DASHSCOPE_BASE_URL",
    )
    dashscope_model: str = Field(default="qwen-plus", alias="DASHSCOPE_MODEL")

    mysql_host: str = Field(default="localhost", alias="MYSQL_HOST")
    mysql_port: int = Field(default=3306, alias="MYSQL_PORT")
    mysql_user: str = Field(default="root", alias="MYSQL_USER")
    mysql_password: str = Field(default="123456", alias="MYSQL_PASSWORD")
    mysql_database: str = Field(default="safesql_agent", alias="MYSQL_DATABASE")

    jwt_secret_key: str = Field(default="change_me", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=1440,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    database_mcp_url: str = Field(default="http://127.0.0.1:8101", alias="DATABASE_MCP_URL")
    audit_skill_mcp_url: str = Field(default="http://127.0.0.1:8102", alias="AUDIT_SKILL_MCP_URL")
    database_mcp_port: int = Field(default=8101, alias="DATABASE_MCP_PORT")
    audit_skill_mcp_port: int = Field(default=8102, alias="AUDIT_SKILL_MCP_PORT")
    mcp_timeout_seconds: int = Field(default=5, alias="MCP_TIMEOUT_SECONDS")

    @property
    def mysql_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            "?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
