from django.contrib import admin
from django.utils.html import format_html
from products.models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "required_attrs_summary", "image_preview"]
    readonly_fields = ["image_preview", "required_attrs_display"]
    search_fields = ["name", "slug"]

    fieldsets = [
        (None, {"fields": ["name", "slug", "icon", "image_preview"]}),
        (
            "Required Attributes",
            {
                "fields": ["required_attributes", "required_attrs_display"],
                "description": (
                    "Define the attribute keys that every product in this category <b>must</b> "
                    "provide in its <i>attributes</i> JSON field. "
                    'Format: <code>{"key": "human-readable description"}</code> — '
                    'e.g. <code>{"connectivity": "How the device connects (wireless/wired)", '
                    '"tier": "Price tier (budget/mid/premium)"}</code>'
                ),
            },
        ),
    ]

    # ── list column ───────────────────────────────────────────────

    def required_attrs_summary(self, obj):
        print(obj)
        print(obj.required_attributes)
        if not obj.required_attributes:
            return format_html('<span style="color:#9ca3af">none</span>')
        keys = list((obj.required_attributes.keys() or []))
        if not keys:
            return format_html('<span style="color:#9ca3af">none</span>')
        pills = "".join(
            f'<code style="background:#0000cc;border:1px solid #e5e7eb;border-radius:4px;'
            f'padding:1px 6px;font-size:11px;margin-right:4px;">{k}</code>'
            for k in keys
        )
        return format_html(pills)

    required_attrs_summary.short_description = "Required attribute keys"

    def image_preview(self, obj):
        if obj.icon:
            return format_html(
                '<img src="{}" style="height:50px;width:50px;object-fit:contain;border-radius:8px;" />',
                obj.icon.url,
            )
        return format_html('<span style="color:#9ca3af">No icon</span>')

    image_preview.short_description = "Icon preview"

    # ── form field: pretty-print the required_attributes dict ─────

    def required_attrs_display(self, obj):
        req = obj.required_attributes or {}
        if not req:
            return format_html(
                '<span style="color:#9ca3af;font-style:italic">No required attributes defined.</span>'
            )
        rows = "".join(
            f"<tr>"
            f'<td style="padding:5px 16px 5px 0;font-family:monospace;font-weight:600;color:#1a3bc1">{k}</td>'
            f'<td style="padding:5px 0;color:#374151">{v}</td>'
            f"</tr>"
            for k, v in req.items()
        )
        return format_html(
            '<table style="border-collapse:collapse;font-size:13px;margin-top:6px">'
            "<thead><tr>"
            '<th style="text-align:left;padding:0 16px 4px 0;color:#6b7280;font-size:11px;'
            'text-transform:uppercase">Key</th>'
            '<th style="text-align:left;padding:0 0 4px 0;color:#6b7280;font-size:11px;'
            'text-transform:uppercase">Description</th>'
            "</tr></thead><tbody>{}</tbody></table>",
            format_html(rows),
        )

    required_attrs_display.short_description = (
        "Current required attributes (read-only view)"
    )
