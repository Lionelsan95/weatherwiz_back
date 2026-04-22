import uuid
import click

from app.agent import agent, extract_response
from app.schemas import UserContext


@click.command()
@click.option("--user-id", default="1", show_default=True, help="User ID for location resolution")
@click.option("--location", default=None, help="Override location (e.g. 'Paris, FR'). Defaults to IP geolocation.")
def chat(user_id: str, location: str | None) -> None:
    """Start an interactive session with the funny weather agent."""
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    context = UserContext(user_id=user_id, location=location)

    click.echo(click.style("Funny Weather Agent", bold=True) + " — type 'quit' to exit\n")

    while True:
        user_input = click.prompt("You", prompt_suffix=": ").strip()
        if user_input.lower() in ("quit", "exit", "q"):
            click.echo("Bye! Stay weather-wise!")
            break
        if not user_input:
            continue

        try:
            response = agent.invoke(
                {"messages": [{"role": "user", "content": user_input}]},
                config={**config, "run_name": "weather-query", "metadata": {"user_id": user_id}},
                context=context,
            )
            result = extract_response(response)
            click.echo(f"\n{click.style('Agent', bold=True)}: {result.punny_response}")
            if result.weather_conditions:
                click.echo(f"{click.style('Conditions', dim=True)}: {result.weather_conditions}")
            click.echo()
        except Exception as e:
            click.echo(click.style(f"Error: {e}", fg="red"), err=True)


if __name__ == "__main__":
    chat()
