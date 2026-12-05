from __future__ import annotations

from dataclasses import dataclass, field

from runtime.registry import ModelRegistry


@dataclass
class HybridConfig:
    local_only: bool = True
    cloud_endpoint: str = ""
    cloud_auth_token: str = ""
    allow_cloud_upload: bool = False
    fallback_to_local: bool = True
    request_timeout_seconds: float = 60.0
    max_retries: int = 1


@dataclass(frozen=True)
class RouteDecision:
    route: str  # "local" | "cloud"
    reason: str
    warnings: list[str] = field(default_factory=list)


def select_execution_route(
    requested_route: str,
    model_slug: str,
    has_private_audio: bool,
    config: HybridConfig,
    registry: ModelRegistry,
) -> RouteDecision:
    req = (requested_route or "local").lower().strip()
    local_state = registry.get_state(model_slug)
    local_loaded = local_state.runtime_status == "loaded"

    if config.local_only:
        if req == "cloud":
            raise PermissionError("Local-Only privacy mode is enabled; cloud execution is blocked.")
        if not local_loaded:
            raise RuntimeError(
                f"Model '{model_slug}' is not loaded locally "
                f"(status: {local_state.runtime_status}). "
                "Install and load the model in AI Engine Manager."
            )
        return RouteDecision(
            route="local",
            reason="Local-Only privacy mode active; executing on local hardware.",
        )

    if req == "local":
        if not local_loaded:
            raise RuntimeError(
                f"Local execution requested, but '{model_slug}' is not loaded locally."
            )
        return RouteDecision(
            route="local",
            reason="Explicitly routed to local inference runtime.",
        )

    if req in ("cloud", "auto"):
        if req == "auto" and local_loaded:
            return RouteDecision(
                route="local",
                reason="Auto-routed to local runtime because the model is already loaded.",
            )

        if not config.cloud_endpoint.strip():
            if local_loaded and config.fallback_to_local:
                return RouteDecision(
                    route="local",
                    reason="Cloud endpoint not configured; fell back to loaded local model.",
                    warnings=["Cloud endpoint is empty."],
                )
            raise RuntimeError("Cloud execution requested, but no cloud endpoint is configured.")

        if not config.cloud_endpoint.strip().lower().startswith("https://"):
            raise PermissionError(
                "Cloud endpoint must use HTTPS to protect synthesis payloads and credentials."
            )

        if has_private_audio and not config.allow_cloud_upload:
            raise PermissionError(
                "Uploading private voice reference audio to cloud is blocked without explicit "
                "authorization (allow_cloud_upload=true)."
            )

        return RouteDecision(
            route="cloud",
            reason=f"Routed to configured cloud GPU endpoint ({config.cloud_endpoint}).",
        )

    raise ValueError(f"Unsupported execution route '{requested_route}'.")


def get_runtime_routing_summary(config: HybridConfig, registry: ModelRegistry) -> dict[str, object]:
    loaded_models = [
        slug
        for slug, state in registry._states.items()  # noqa: SLF001
        if state.runtime_status == "loaded"
    ]
    return {
        "mode": "local_only" if config.local_only else "hybrid",
        "local_only": config.local_only,
        "cloud_configured": bool(config.cloud_endpoint.strip()),
        "cloud_endpoint": config.cloud_endpoint,
        "allow_cloud_upload": config.allow_cloud_upload,
        "fallback_to_local": config.fallback_to_local,
        "loaded_local_models": loaded_models,
        "privacy_posture": (
            "strict_local"
            if config.local_only
            else (
                "cloud_no_voice_upload" if not config.allow_cloud_upload else "cloud_upload_opt_in"
            )
        ),
    }
