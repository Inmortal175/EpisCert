"""Template, TemplateVersion and placement serializers."""
from rest_framework import serializers

from apps.persistence.models import (
    Asset,
    CertificateType,
    FieldDefinition,
    FieldPlacement,
    ImagePlacement,
    ParagraphFormat,
    Template,
    TemplateVersion,
)


class TemplateWriteSerializer(serializers.ModelSerializer):
    certificate_type_id = serializers.PrimaryKeyRelatedField(
        queryset=CertificateType.objects.all(), source="certificate_type"
    )

    class Meta:
        model = Template
        fields = ["certificate_type_id", "name", "active"]


class TemplateReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Template
        fields = ["id", "certificate_type_id", "name", "active"]


class TemplateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Template
        fields = ["name", "active"]


class TemplateVersionReadSerializer(serializers.ModelSerializer):
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = TemplateVersion
        fields = [
            "id",
            "template_id",
            "version",
            "pdf_uri",
            "pdf_sha256",
            "page_count",
            "width_pt",
            "height_pt",
            "pdf_presigned",
            "published_at",
            "is_active",
        ]

    def get_is_active(self, obj) -> bool:
        return obj.template.certificate_type.active_version_id == obj.id


class ParagraphFormatSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParagraphFormat
        fields = [
            "align",
            "valign",
            "font_family",
            "font_size_pt",
            "color_hex",
            "line_height",
            "overflow",
            "uppercase",
            "bold",
            "italic",
            "underline",
            "prefix",
            "suffix",
            "date_format",
        ]


class FieldPlacementWriteSerializer(serializers.Serializer):
    field_definition_id = serializers.PrimaryKeyRelatedField(
        queryset=FieldDefinition.objects.all(), source="field_definition"
    )
    page = serializers.IntegerField(min_value=1, default=1)
    x_ratio = serializers.DecimalField(max_digits=6, decimal_places=5)
    y_ratio = serializers.DecimalField(max_digits=6, decimal_places=5)
    w_ratio = serializers.DecimalField(max_digits=6, decimal_places=5)
    h_ratio = serializers.DecimalField(max_digits=6, decimal_places=5)
    z_index = serializers.IntegerField(default=0)
    rotation = serializers.DecimalField(
        max_digits=6, decimal_places=2, required=False, default=0
    )
    paragraph_format = ParagraphFormatSerializer(required=False)

    def create(self, validated_data):
        template_version = self.context["template_version"]
        paragraph_data = validated_data.pop("paragraph_format", {})
        placement = FieldPlacement.objects.create(
            template_version=template_version, **validated_data
        )
        ParagraphFormat.objects.create(field_placement=placement, **paragraph_data)
        return placement

    def update(self, instance, validated_data):
        validated_data.pop("paragraph_format", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class FieldPlacementReadSerializer(serializers.ModelSerializer):
    field_definition_id = serializers.UUIDField(read_only=True)
    paragraph_format = ParagraphFormatSerializer(read_only=True)

    class Meta:
        model = FieldPlacement
        fields = [
            "id",
            "field_definition_id",
            "page",
            "x_ratio",
            "y_ratio",
            "w_ratio",
            "h_ratio",
            "z_index",
            "rotation",
            "paragraph_format",
        ]


class ImagePlacementWriteSerializer(serializers.Serializer):
    asset_id = serializers.PrimaryKeyRelatedField(
        queryset=Asset.objects.all(), source="asset"
    )
    page = serializers.IntegerField(min_value=1, default=1)
    x_ratio = serializers.DecimalField(max_digits=6, decimal_places=5)
    y_ratio = serializers.DecimalField(max_digits=6, decimal_places=5)
    w_ratio = serializers.DecimalField(max_digits=6, decimal_places=5)
    h_ratio = serializers.DecimalField(max_digits=6, decimal_places=5)
    z_index = serializers.IntegerField(default=0)
    rotation = serializers.DecimalField(
        max_digits=6, decimal_places=2, required=False, default=0
    )
    only_if_presigned_false = serializers.BooleanField(default=False)

    def create(self, validated_data):
        return ImagePlacement.objects.create(
            template_version=self.context["template_version"], **validated_data
        )

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class ImagePlacementReadSerializer(serializers.ModelSerializer):
    asset_id = serializers.UUIDField(read_only=True)
    # RN-06.13: el editor distingue el QR (asset kind=qr) de una imagen normal.
    asset_kind = serializers.CharField(source="asset.kind", read_only=True)

    class Meta:
        model = ImagePlacement
        fields = [
            "id",
            "asset_id",
            "asset_kind",
            "page",
            "x_ratio",
            "y_ratio",
            "w_ratio",
            "h_ratio",
            "z_index",
            "rotation",
            "only_if_presigned_false",
        ]
