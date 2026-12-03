"""RenderingService: build the intermediate PDF (without the QR).

`template_version` is a Django model instance passed by the caller (duck
typing). This module does NOT import Django and must never use
`isinstance(template_version, TemplateVersion)`.

`image_placements` is passed explicitly so the caller can filter/transform
them (e.g. `only_if_presigned_false`); it is intentionally NOT read from
`template_version.image_placements`.

The QR is injected later by `IssuanceService`, not here (RF-09, RN-09.5).
"""
from typing import Any

from .composers import DrawCommand, OverlayComposer, ReportLabComposer
from .renderer_registry import RendererRegistry


class RenderingService:
    def __init__(
        self,
        registry: RendererRegistry | None = None,
        composers: dict[str, Any] | None = None,
        asset_loader: Any | None = None,
    ) -> None:
        self._asset_loader = asset_loader
        self._registry = registry or RendererRegistry()
        if composers is None:
            self._reportlab = ReportLabComposer()
            self._overlay = OverlayComposer(pdf_loader=asset_loader)
        else:
            self._reportlab = composers["reportlab"]
            self._overlay = composers["overlay"]

    def render(
        self,
        template_version: Any,
        data_snapshot: dict,
        image_placements: list,
        *,
        with_background: bool = False,
        metadata=None,
    ) -> bytes:
        values = data_snapshot.get("values", {})
        commands: list[DrawCommand] = []

        for placement in self._ordered(self._field_placements(template_version)):
            commands.append(self._text_command(placement, values))

        for image in self._ordered(image_placements):
            command = self._image_command(template_version, image)
            if command is not None:
                commands.append(command)

        # `with_background` forces the overlay composer so the uploaded PDF is
        # kept as the background (used by the editor preview even for
        # non-presigned templates). Issuance keeps the ADR-005 rule.
        use_overlay = with_background or template_version.pdf_presigned
        composer = self._overlay if use_overlay else self._reportlab
        if metadata is None:
            return composer.compose(template_version, commands)
        return composer.compose(template_version, commands, metadata=metadata)

    @staticmethod
    def _field_placements(template_version: Any):
        placements = template_version.field_placements
        return placements.all() if hasattr(placements, "all") else placements

    @staticmethod
    def _ordered(placements) -> list:
        return sorted(placements, key=lambda p: (p.z_index, str(p.id)))

    def _text_command(self, placement: Any, values: dict) -> DrawCommand:
        field = placement.field_definition
        paragraph_format = placement.paragraph_format
        renderer = self._registry.get_for(field)
        result = renderer.render(values.get(field.key), paragraph_format)
        return DrawCommand(
            page=placement.page,
            x_ratio=placement.x_ratio,
            y_ratio=placement.y_ratio,
            w_ratio=placement.w_ratio,
            h_ratio=placement.h_ratio,
            z_index=placement.z_index,
            kind="text",
            text=result.text,
            font_family=result.font_family,
            font_size_pt=result.font_size_pt,
            color_hex=paragraph_format.color_hex,
            align=paragraph_format.align,
            valign=paragraph_format.valign,
            overflow=paragraph_format.overflow,
            line_height=paragraph_format.line_height,
            rotation=getattr(placement, "rotation", 0),
            bold=getattr(paragraph_format, "bold", False),
            italic=getattr(paragraph_format, "italic", False),
            underline=getattr(paragraph_format, "underline", False),
        )

    def _image_command(self, template_version: Any, image: Any) -> DrawCommand | None:
        if image.only_if_presigned_false and template_version.pdf_presigned:
            return None
        if self._asset_loader is None:
            return None
        data = self._asset_loader(image.asset.uri)
        if data is None:
            return None
        return DrawCommand(
            page=image.page,
            x_ratio=image.x_ratio,
            y_ratio=image.y_ratio,
            w_ratio=image.w_ratio,
            h_ratio=image.h_ratio,
            z_index=image.z_index,
            kind="image",
            data=data,
            mime=image.asset.mime,
            rotation=getattr(image, "rotation", 0),
        )
