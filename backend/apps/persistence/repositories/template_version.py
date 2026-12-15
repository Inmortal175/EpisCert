from apps.persistence.locks import lock_row
from apps.persistence.models import (
    CertificateType,
    FieldPlacement,
    ImagePlacement,
    ParagraphFormat,
    TemplateVersion,
)


class DjangoTemplateVersionRepository:
    """TemplateVersion repository backed by the Django ORM."""

    def get_for_update(self, template_version_id):
        lock_row(TemplateVersion, template_version_id)
        return (
            TemplateVersion.objects.select_for_update()
            .select_related("template")
            .filter(id=template_version_id)
            .first()
        )

    def get(self, template_version_id):
        return (
            TemplateVersion.objects.select_related("template")
            .filter(id=template_version_id)
            .first()
        )

    def list_by_template(self, template_id) -> list[TemplateVersion]:
        return list(
            TemplateVersion.objects.filter(template_id=template_id).order_by("-version")
        )

    def last_version_number(self, template_id) -> int:
        latest = (
            TemplateVersion.objects.filter(template_id=template_id)
            .order_by("-version")
            .first()
        )
        return latest.version if latest else 0

    def delete(self, template_version) -> None:
        template_version.delete()

    def get_published(self, template_id):
        return (
            TemplateVersion.objects.filter(
                template_id=template_id,
                published_at__isnull=False,
            )
            .order_by("-version")
            .first()
        )

    def get_published_for_certificate_type(self, certificate_type_id):
        # La versión vigente explícita tiene prioridad (RF-08 RN-08.4/5);
        # si no hay, se mantiene el comportamiento previo (mayor número).
        active_id = (
            CertificateType.objects.filter(id=certificate_type_id)
            .values_list("active_version_id", flat=True)
            .first()
        )
        if active_id:
            active = TemplateVersion.objects.filter(
                id=active_id, published_at__isnull=False
            ).first()
            if active is not None:
                return active
        return (
            TemplateVersion.objects.filter(
                template__certificate_type_id=certificate_type_id,
                published_at__isnull=False,
            )
            .order_by("-version")
            .first()
        )

    def set_active_version(self, certificate_type_id, template_version_id) -> None:
        CertificateType.objects.filter(id=certificate_type_id).update(
            active_version_id=template_version_id
        )

    def exists_published_for_certificate_type(self, certificate_type_id) -> bool:
        return TemplateVersion.objects.filter(
            template__certificate_type_id=certificate_type_id,
            published_at__isnull=False,
        ).exists()

    def create(
        self,
        *,
        template_id,
        version: int,
        pdf_uri: str,
        pdf_sha256: str,
        page_count: int,
        width_pt,
        height_pt,
        pdf_presigned: bool,
    ) -> TemplateVersion:
        return TemplateVersion.objects.create(
            template_id=template_id,
            version=version,
            pdf_uri=pdf_uri,
            pdf_sha256=pdf_sha256,
            page_count=page_count,
            width_pt=width_pt,
            height_pt=height_pt,
            pdf_presigned=pdf_presigned,
        )

    def mark_published(self, template_version, when) -> None:
        template_version.published_at = when
        template_version.save(update_fields=["published_at"])

    def list_field_placements(self, template_version_id) -> list[FieldPlacement]:
        return list(
            FieldPlacement.objects.filter(template_version_id=template_version_id)
            .select_related("field_definition", "template_version__template")
            .order_by("z_index", "id")
        )

    def list_image_placements(self, template_version_id) -> list[ImagePlacement]:
        return list(
            ImagePlacement.objects.filter(template_version_id=template_version_id).order_by(
                "z_index", "id"
            )
        )

    def clone_placements(self, source_version_id, target_version) -> None:
        placements = FieldPlacement.objects.filter(
            template_version_id=source_version_id
        ).select_related("paragraph_format")
        for placement in placements:
            new_placement = FieldPlacement.objects.create(
                template_version=target_version,
                field_definition=placement.field_definition,
                page=placement.page,
                x_ratio=placement.x_ratio,
                y_ratio=placement.y_ratio,
                w_ratio=placement.w_ratio,
                h_ratio=placement.h_ratio,
                z_index=placement.z_index,
                rotation=placement.rotation,
            )
            paragraph_format = getattr(placement, "paragraph_format", None)
            if paragraph_format is not None:
                ParagraphFormat.objects.create(
                    field_placement=new_placement,
                    align=paragraph_format.align,
                    valign=paragraph_format.valign,
                    font_family=paragraph_format.font_family,
                    font_size_pt=paragraph_format.font_size_pt,
                    color_hex=paragraph_format.color_hex,
                    line_height=paragraph_format.line_height,
                    overflow=paragraph_format.overflow,
                    uppercase=paragraph_format.uppercase,
                    bold=paragraph_format.bold,
                    italic=paragraph_format.italic,
                    underline=paragraph_format.underline,
                    prefix=paragraph_format.prefix,
                    suffix=paragraph_format.suffix,
                    date_format=paragraph_format.date_format,
                )

        for image in ImagePlacement.objects.filter(template_version_id=source_version_id):
            ImagePlacement.objects.create(
                template_version=target_version,
                asset=image.asset,
                page=image.page,
                x_ratio=image.x_ratio,
                y_ratio=image.y_ratio,
                w_ratio=image.w_ratio,
                h_ratio=image.h_ratio,
                z_index=image.z_index,
                rotation=image.rotation,
                only_if_presigned_false=image.only_if_presigned_false,
            )
