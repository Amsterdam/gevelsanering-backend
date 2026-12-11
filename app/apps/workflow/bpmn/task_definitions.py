from dataclasses import dataclass

from SpiffWorkflow.camunda.specs.user_task import UserTask

from .forms import parse_form
from .parser import load_spec


@dataclass
class UserTaskDefinition:
    task_name: str
    name: str
    form: list[dict]


def from_task_spec(
    task_spec: UserTask, context: dict | None = None
) -> UserTaskDefinition:
    return UserTaskDefinition(
        task_name=task_spec.name,
        name=task_spec.bpmn_name,
        form=parse_form(task_spec.form, context or {}),
    )


def get_user_task_definitions(
    model: str, version: str, context: dict | None = None
) -> list[UserTaskDefinition]:
    return [
        from_task_spec(task_spec, context)
        for task_spec in load_spec(model, version).task_specs.values()
        if isinstance(task_spec, UserTask)
    ]
