import sys
from pathlib import Path

# Chainlit loads this file directly without adding the project root to sys.path.
# This line ensures `app` is importable regardless of where the command is run from.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import chainlit as cl
from langchain_core.messages import HumanMessage, AIMessageChunk

from app.agent import build_agent
from app.schemas import UserContext

# Streaming-capable agent: ToolStrategy disabled so the model emits plain text
# tokens instead of tool-call payloads, which cannot be streamed to the UI.
_agent = build_agent(use_structured_output=False)


@cl.set_starters
async def set_starters() -> list[cl.Starter]:
    return [
        cl.Starter(
            label="Weekend visit planning",
            message="I want to visit Strasbourg this weekend — which day looks better?",
        ),
        cl.Starter(
            label="Afternoon activity",
            message="Can I go running this afternoon?",
        ),
        cl.Starter(
            label="Quick umbrella check",
            message="Should I take an umbrella today?",
        ),
        cl.Starter(
            label="Travel packing",
            message="I'll be in Yaoundé for 3 days next month — what should I pack?",
        ),
    ]


@cl.on_chat_start
async def on_chat_start() -> None:
    cl.user_session.set("location", None)

    res = await cl.AskUserMessage(
        content=(
            "**Welcome to WeatherWiz** 🌤️\n\n"
            "Where are you based? Type your city for faster responses, "
            "or press **Enter** to let me detect your location automatically."
        ),
        timeout=30,
    ).send()

    location: str | None = None
    if res and res.get("output", "").strip():
        location = res["output"].strip()

    cl.user_session.set("location", location)

    content = (
        f"Got it — I'll use **{location}** as your location. What would you like to know?"
        if location
        else "I'll detect your location automatically when needed. What would you like to know?"
    )
    await cl.Message(
        content=content,
        actions=[
            cl.Action(
                name="update_location",
                label="📍 Update my location",
                payload={},
            )
        ],
    ).send()


@cl.action_callback("update_location")
async def on_update_location(action: cl.Action) -> None:
    res = await cl.AskUserMessage(
        content="Enter your new location (e.g. *Tokyo, Japan*):",
        timeout=30,
    ).send()

    if res and res.get("output", "").strip():
        location = res["output"].strip()
        cl.user_session.set("location", location)
        await cl.Message(content=f"Location updated to **{location}**.").send()

    await action.remove()


@cl.on_message
async def on_message(message: cl.Message) -> None:
    location: str | None = cl.user_session.get("location")
    session_id: str = cl.context.session.id

    context = UserContext(user_id=session_id, location=location)
    config = {
        "configurable": {"thread_id": session_id},
        "run_name": "weather-query",
        "metadata": {"user_id": session_id},
        "callbacks": [cl.LangchainCallbackHandler()],
    }

    response_msg = cl.Message(content="", author="WeatherWiz")

    try:
        async for chunk, _ in _agent.astream(
            {"messages": [HumanMessage(content=message.content)]},
            config=config,
            context=context,
            stream_mode="messages",
        ):
            if (
                isinstance(chunk, AIMessageChunk)
                and chunk.content
                and not chunk.tool_call_chunks
            ):
                await response_msg.stream_token(chunk.content)
    except Exception as e:
        await cl.ErrorMessage(content=f"Something went wrong: {e}").send()
        return

    await response_msg.send()
