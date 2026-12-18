"""Run explicit live capability checks with synthetic data only."""

from typing import Literal

from groq import (
    APIConnectionError, APIStatusError, APITimeoutError, AuthenticationError,
    Groq, NotFoundError, RateLimitError,
)
from langchain_core.tools import tool
from pydantic import BaseModel, ConfigDict, ValidationError

from app.agent.llm import create_llm
from app.config import load_settings


class SampleOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str
    status: Literal["shipped", "delivered"]


@tool
def sample_order_status(order_id: str) -> str:
    """Look up the shipping status of a synthetic order by its order ID."""
    if order_id != "ORD001":
        raise ValueError("Unexpected order")
    return "shipped"


def check_generation(llm) -> None:
    reply = llm.invoke("Reply with only the word READY.")
    if not isinstance(reply.content, str) or not reply.content.strip():
        raise ValueError("Empty reply")
    print("PASS  Text generation")

    structured = llm.with_structured_output(SampleOrder, method="json_schema", strict=True)
    order = structured.invoke("Extract the order ID and status. ORD001 has shipped.")
    if order != SampleOrder(order_id="ORD001", status="shipped"):
        raise ValueError("Unexpected structured response")
    print("PASS  Strict structured output")

    # Separate request because native structured output cannot include tools.
    bound = llm.bind_tools([sample_order_status])
    reply = bound.invoke("Call sample_order_status once for ORD001. Do not guess its status.")
    if reply.invalid_tool_calls or len(reply.tool_calls) != 1:
        raise ValueError("Expected one tool call")
    call = reply.tool_calls[0]
    if call["name"] != sample_order_status.name or call["args"] != {"order_id": "ORD001"}:
        raise ValueError("Unexpected tool request")
    sample_order_status.invoke(call["args"])
    print("PASS  Model-selected tool call and local execution")


def main() -> int:
    try:
        settings = load_settings()
    except ValidationError as exc:
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors())
        print(f"Check .env settings ({fields}). Set GROQ_API_KEY and GROQ_MODEL.")
        return 1

    try:
        with Groq(
            api_key=settings.api_key.get_secret_value(),
            timeout=settings.timeout,
            max_retries=settings.retries,
        ) as client:
            models = client.models.list().data
            if not any(model.id == settings.model for model in models):
                print("Configured model is inactive or unavailable.")
                return 1
        print(f"PASS  Model available ({settings.model})")
        check_generation(create_llm(settings))
        return 0
    except AuthenticationError:
        print("Authentication failed. Check GROQ_API_KEY.")
    except NotFoundError:
        print("Model unavailable. Check GROQ_MODEL and account access.")
    except RateLimitError:
        print("Groq rate limit reached. Wait for the quota to reset before retrying.")
    except APITimeoutError:
        print("Groq timed out. Check your connection or increase LLM_TIMEOUT_SECONDS.")
    except APIConnectionError:
        print("Cannot reach Groq. Check network access.")
    except APIStatusError as exc:
        print(f"Groq returned HTTP {exc.status_code}. Check model access and capabilities.")
    except Exception as exc:
        # Never echo raw provider errors, which can include request data.
        print(f"Capability check failed ({type(exc).__name__}). See the last passing step.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
