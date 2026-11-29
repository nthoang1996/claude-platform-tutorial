from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic()
model = "claude-sonnet-4-5"

# Helper functions
from anthropic.types import Message


def add_user_message(messages, message):
    user_message = {
        "role": "user",
        "content": message.content if isinstance(message, Message) else message,
    }
    messages.append(user_message)


def add_assistant_message(messages, message):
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
    tool_choice=None,
):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
    }

    # SDK 1.0.0's create() has no temperature argument, so send it in the body
    if temperature is not None:
        params["extra_body"] = {"temperature": temperature}

    if stop_sequences:
        params["stop_sequences"] = stop_sequences

    if tools:
        params["tools"] = tools

    if tool_choice:
        params["tool_choice"] = tool_choice

    if system:
        params["system"] = system

    message = client.messages.create(**params)
    return message


def text_from_message(message):
    return "\n".join([block.text for block in message.content if block.type == "text"])


web_search_schema = {
    "type": "web_search_20250305",
    "name": "web_search",
    "max_uses": 5,
    "allowed_domains": ["nih.gov"],
}


messages = []
add_user_message(
    messages,
    """
    What's the best exercise for gaining leg muscle?
    """,
)
response = chat(
    messages,
    tools=[web_search_schema],
    tool_choice={"type": "tool", "name": "web_search"},
)

for block in response.content:
    if block.type == "server_tool_use":
        print("Query:", block.input["query"])
    elif block.type == "web_search_tool_result":
        if isinstance(block.content, list):
            for result in block.content:
                print("-", result.title, result.url)
        else:
            print("Search lỗi:", block.content.error_code)

print()
print(text_from_message(response))
print()
print("stop_reason:", response.stop_reason)
print("usage:", response.usage)
