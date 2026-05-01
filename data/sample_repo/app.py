from dataclasses import dataclass


@dataclass
class UserContext:
    user_id: str
    client_version: str
    permissions: list[str]


class ConfigService:
    def load_flags(self, user_id: str) -> dict:
        return {"newHome": True, "legacyMode": False}


class PermissionService:
    def can_view_sensitive_config(self, ctx: UserContext) -> bool:
        return "sensitive_config:read" in ctx.permissions
