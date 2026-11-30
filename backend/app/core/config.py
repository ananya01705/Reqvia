"""Application configuration."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    """Typed environment configuration for Reqvia backend."""
    app_name: str="Reqvia API"
    app_env: str="local"
    app_version: str="0.1.0"
    cors_origins: str="http://localhost:5173,http://127.0.0.1:5173"
    speech_provider: str="mock"
    supabase_url: str=""
    supabase_service_role_key: str=""
    supabase_anon_key: str=""
    database_url: str=""
    openai_api_key: str=""
    bhashini_api_key: str=""
    ai4bharat_endpoint: str=""
    wisprflow_mcp_url: str="https://api.wisprflow.ai/connect/mcp"
    wisprflow_access_token: str=""
    wisprflow_enabled: bool=False
    wisprflow_oauth_client_metadata_url: str=""
    wisprflow_oauth_redirect_uri: str=""
    wisprflow_oauth_authorization_endpoint: str="https://mcp-auth.wisprflow.com/oauth2/authorize"
    wisprflow_oauth_token_endpoint: str="https://mcp-auth.wisprflow.com/oauth2/token"
    wisprflow_oauth_scopes: str="openid offline_access"
    model_config=SettingsConfigDict(env_file=".env",env_file_encoding="utf-8",extra="ignore")
    @property
    def cors_origin_list(self)->list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
    @property
    def supabase_configured(self)->bool:
        return bool(self.supabase_url and self.supabase_service_role_key)
@lru_cache
def get_settings()->Settings:return Settings()
