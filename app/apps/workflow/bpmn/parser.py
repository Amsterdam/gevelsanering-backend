import re
from functools import cache

from django.conf import settings
from SpiffWorkflow.bpmn.specs.bpmn_process_spec import BpmnProcessSpec
from SpiffWorkflow.camunda.parser.CamundaParser import CamundaParser


class BpmnNotFound(Exception):
    pass


def list_models() -> list[str]:
    return sorted(p.name for p in settings.BPMN_ROOT.iterdir() if p.is_dir())


def list_versions(model: str) -> list[str]:
    """Versions of a model, oldest first."""
    if model not in list_models():
        raise BpmnNotFound(f"BPMN model '{model}' not found")
    versions = [
        p.name
        for p in (settings.BPMN_ROOT / model).iterdir()
        if re.fullmatch(r"\d+\.\d+\.\d+", p.name)
    ]
    return sorted(versions, key=lambda v: [int(part) for part in v.split(".")])


@cache
def load_spec(model: str, version: str) -> BpmnProcessSpec:
    """Parse ``<model>/<version>/*.bpmn``. The process id must equal the model name."""
    if version not in list_versions(model):
        raise BpmnNotFound(f"Version '{version}' of BPMN model '{model}' not found")
    parser = CamundaParser()
    parser.add_bpmn_files_by_glob(str(settings.BPMN_ROOT / model / version / "*.bpmn"))
    return parser.get_spec(model)
