from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./campusbite.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    campus_lat: float = 12.9716
    campus_lng: float = 77.5946
    campus_name: str = "Example Campus"
    swiggy_mcp_mode: str = "simulated"
    swiggy_mcp_food_url: str = "https://mcp.swiggy.com/food"
    swiggy_mcp_auth_base: str = "https://mcp.swiggy.com"
    swiggy_mcp_access_token: str = ""
    swiggy_mcp_refresh_token: str = ""
    swiggy_mcp_client_id: str = ""
    swiggy_mcp_redirect_uri: str = "http://localhost:8000/api/mcp/oauth/callback"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def mcp_live_enabled(self) -> bool:
        return self.swiggy_mcp_mode.lower() == "live" and bool(self.swiggy_mcp_access_token)


settings = Settings()
