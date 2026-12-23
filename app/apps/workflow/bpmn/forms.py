import re

from SpiffWorkflow.camunda.specs.user_task import Form, FormField

# Camunda form field type -> frontend field type
FIELD_TYPES = {
    "enum": "select",
    "boolean": "checkbox",
    "string": "text",  # multi line text area in the form builder
    "shorttext": "shorttext",  # single line text input
    "long": "number",
    "expression": "expression",
    "file": "file",
    "date": "date",
}


def render_label(label: str, context: dict) -> str:
    return re.sub(
        r"\{\{\s*([\w.]+)\s*\}\}",
        lambda match: str(context.get(match[1], match[0])),
        label or "",
    )


def parse_field(field: FormField, context: dict) -> dict:
    constraints = {v.name for v in field.validation}
    return {
        "label": render_label(field.label, context),
        "options": [
            {"value": o.id, "label": o.name} for o in getattr(field, "options", [])
        ],
        "name": field.id,
        "type": (
            "multiselect"
            if "multiple" in constraints
            else FIELD_TYPES.get(field.type, "text")
        ),
        "required": "optional" not in constraints,
        "tooltip": field.get_property("tooltip"),
    }


def parse_form(form: Form, context: dict) -> list[dict]:
    return [parse_field(field, context) for field in form.fields]
