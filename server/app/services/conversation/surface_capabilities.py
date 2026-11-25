"""Adapter readiness, not authorization or a second tool-grant registry.

The domain adapters still own ACL, configured grants, consent, model support,
budgets and publication. A connected adapter is never permission to execute it.
"""
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal


CAPABILITY_VERSION = "surface-capabilities:v1"
Readiness = Literal["connected", "bounded", "separate_workflow", "not_connected"]
Surface = Literal["chat", "agent", "group", "notebook"]


@dataclass(frozen=True)
class SurfaceCapabilities:
    text: Readiness = "connected"
    safety: Readiness = "connected"
    context: Readiness = "bounded"
    memory: Readiness = "not_connected"
    retrieval: Readiness = "not_connected"
    vision: Readiness = "not_connected"
    web_research: Readiness = "not_connected"
    deep_research: Readiness = "not_connected"
    tools: Readiness = "not_connected"
    skills: Readiness = "not_connected"
    delegation: Readiness = "not_connected"
    image_generation: Readiness = "not_connected"
    files: Readiness = "not_connected"
    study: Readiness = "separate_workflow"
    citation_verification: Readiness = "not_connected"
    autonomous_steps: Readiness = "not_connected"

    def payload(self) -> dict[str, str]:
        from dataclasses import asdict
        return asdict(self)


_ACTOR = SurfaceCapabilities(
    memory="bounded", retrieval="connected", vision="connected", web_research="bounded",
    tools="connected", skills="connected", delegation="bounded",
    files="bounded", image_generation="connected", citation_verification="bounded", autonomous_steps="bounded",
)
SURFACES = MappingProxyType({
    "chat": SurfaceCapabilities(
        memory="bounded", retrieval="connected", vision="connected",
        web_research="bounded", deep_research="bounded", tools="connected",
        image_generation="connected", files="bounded",
        citation_verification="bounded", autonomous_steps="bounded",
    ),
    "agent": _ACTOR,
    "group": _ACTOR,
    "notebook": SurfaceCapabilities(files="bounded", vision="connected", retrieval="bounded", citation_verification="bounded"),
})


def supports_input_media(surface: Surface) -> bool:
    return SURFACES[surface].vision == "connected"


def capability_catalog() -> dict:
    from app.services.study.document_files import FORMATS
    return {
        "version": CAPABILITY_VERSION,
        "scope": "adapter_readiness",
        "authorization_evaluated": False,
        "file_formats": list(FORMATS),
        "surfaces": {name: profile.payload() for name, profile in SURFACES.items()},
    }
