"""Deterministic PDF rendering (pure; no Django). See ADR-005."""
from .composers import DrawCommand, OverlayComposer, ReportLabComposer
from .paragraph_formatter import ParagraphFormatter
from .renderer_registry import RendererRegistry
from .rendering_service import RenderingService

__all__ = [
    "DrawCommand",
    "OverlayComposer",
    "ParagraphFormatter",
    "RendererRegistry",
    "RenderingService",
    "ReportLabComposer",
]
