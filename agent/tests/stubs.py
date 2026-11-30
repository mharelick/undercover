"""A stub model and the tool calls it can be scripted to make."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatResult


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools: Any, **kwargs: Any) -> "StubModel":
        return self


class FailingModel(StubModel):
    """A chat model whose every call raises the error it is given."""

    error: BaseException

    def _generate(
        self, messages: list[BaseMessage], *args: Any, **kwargs: Any
    ) -> ChatResult:
        raise self.error


def failing(error: BaseException) -> FailingModel:
    return FailingModel(messages=iter([]), error=error)


def tool_call(name: str, **arguments: Any) -> AIMessage:
    call = {"name": name, "args": arguments, "id": name}
    return AIMessage(content="", tool_calls=[call])


def decision_call(outcome: str, payout: float) -> AIMessage:
    return tool_call(
        "record_decision",
        outcome=outcome,
        payout=payout,
        explanation="The wording covers this. The receipts support it.",
        policy_section=3,
    )


def stub(*replies: AIMessage) -> StubModel:
    return StubModel(messages=iter([*replies, AIMessage(content="Done.")]))


@dataclass
class CommandResult:
    """What the agent command printed and the code it exited with."""

    exit_code: int
    output: str


Command = Callable[[list[str], list[AIMessage]], CommandResult]
