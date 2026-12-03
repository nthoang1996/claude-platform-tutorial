from anthropic import Anthropic
from anthropic.types import Message
from dotenv import load_dotenv

load_dotenv()

client = Anthropic()
model = "claude-sonnet-5-5"


# Helper functions
def add_user_message(messages, message):
    user_message = {
        "role": "user",
        "content": message.content if isinstance(message, Message) else message,
    }
    messages.append(user_message)


def add_assistant_message(messages, message):
    # Pass the full message.content (thinking blocks included) so the thinking
    # blocks are sent back unchanged on the next turn
    assistant_message = {
        "role": "assistant",
        "content": message.content if isinstance(message, Message) else message,
    }
    messages.append(assistant_message)


def chat(
    messages,
    system=None,
    temperature=None,
    stop_sequences=None,
    tools=None,
    thinking=False,
    thinking_effort="medium",
):
    params = {
        "model": model,
        "max_tokens": 4000,
        "messages": messages,
    }

    if thinking:
        # Sonnet 5.5 rejects budget_tokens (400); thinking depth is controlled
        # by effort instead: low | medium | high | xhigh | max.
        # display="summarized" returns a readable summary of the reasoning
        # (the default leaves the thinking text empty).
        params["thinking"] = {"type": "adaptive", "display": "summarized"}
        params["output_config"] = {"effort": thinking_effort}
    else:
        # Sonnet 5.5 thinks by default and rejects {"type": "disabled"};
        # "between_tools" is how thinking is turned off on this model
        params["thinking"] = {"type": "between_tools"}

    # SDK 1.0.0's create() has no temperature argument, so send it in the body
    if temperature is not None:
        params["extra_body"] = {"temperature": temperature}

    if tools:
        params["tools"] = tools

    if system:
        params["system"] = system

    if stop_sequences:
        params["stop_sequences"] = stop_sequences

    return client.messages.create(**params)


def text_from_message(message):
    return "\n".join([block.text for block in message.content if block.type == "text"])


def print_message(message):
    for block in message.content:
        if block.type == "thinking":
            print("=== THINKING ===")
            print(block.thinking or "(no thinking summary returned)")
        elif block.type == "redacted_thinking":
            print("=== REDACTED THINKING ===")
        elif block.type == "text":
            print("=== ANSWER ===")
            print(block.text)
    print()
    print("stop_reason:", message.stop_reason)
    print("usage:", message.usage)


messages = []
add_user_message(
    messages,
    """
    Five people (A, B, C, D, E) sit in a row of 5 seats.
    A is not at either end. B sits immediately right of C.
    D is not adjacent to A. E is in seat 2 or 4. C is not in seat 1.
    List every valid arrangement.
    """,
)
response = chat(messages, thinking=True, thinking_effort="high")
print_message(response)
