import json
import os
import shutil
import time

from lesson_001_requests import (
    add_assistant_message,
    add_user_message,
    chat,
    text_from_message,
)

model = "claude-sonnet-5-5"


class TextEditorTool:
    # path do model gửi lên là dữ liệu không đáng tin,
    # không cho đụng vào secrets, lịch sử git và các bản backup
    BLOCKED_NAMES = (".env", ".git", ".backups")

    def __init__(self, base_dir: str = "", backup_dir: str = ""):
        self.base_dir = os.path.realpath(base_dir or os.getcwd())
        self.backup_dir = backup_dir or os.path.join(self.base_dir, ".backups")

    def _validate_path(self, file_path: str) -> str:
        abs_path = os.path.realpath(os.path.join(self.base_dir, file_path))
        base = os.path.normcase(self.base_dir)
        target = os.path.normcase(abs_path)

        if os.path.commonpath([base, target]) != base:
            raise ValueError(
                f"Access denied: Path '{file_path}' is outside the allowed directory"
            )

        parts = os.path.relpath(target, base).lower().split(os.sep)
        if any(
            part in self.BLOCKED_NAMES or part.startswith(".env.") for part in parts
        ):
            raise ValueError(f"Access denied: Path '{file_path}' is protected")

        return abs_path

    def _backup_prefix(self, file_path: str) -> str:
        # Dùng đường dẫn tương đối để 2 file trùng tên khác thư mục không lẫn nhau
        relative_path = os.path.relpath(file_path, self.base_dir)
        return relative_path.replace(os.sep, "__") + "."

    def _backup_file(self, file_path: str) -> str:
        if not os.path.exists(file_path):
            return ""
        os.makedirs(self.backup_dir, exist_ok=True)
        backup_path = os.path.join(
            self.backup_dir, f"{self._backup_prefix(file_path)}{time.time_ns()}"
        )
        shutil.copy2(file_path, backup_path)
        return backup_path

    def _restore_backup(self, file_path: str) -> str:
        prefix = self._backup_prefix(file_path)
        backups = []
        if os.path.isdir(self.backup_dir):
            backups = [
                f
                for f in os.listdir(self.backup_dir)
                if f.startswith(prefix) and f[len(prefix) :].isdigit()
            ]
        if not backups:
            raise FileNotFoundError(f"No backups found for {file_path}")

        latest_backup = max(backups, key=lambda f: int(f[len(prefix) :]))
        backup_path = os.path.join(self.backup_dir, latest_backup)

        # move để lần undo tiếp theo lùi về bản cũ hơn
        shutil.move(backup_path, file_path)
        return f"Successfully restored {file_path} from backup"

    def _count_matches(self, content: str, old_str: str) -> int:
        return content.count(old_str)

    def view(self, file_path: str, view_range: list[int] | None = None) -> str:
        try:
            abs_path = self._validate_path(file_path)

            if os.path.isdir(abs_path):
                try:
                    return "\n".join(
                        name
                        for name in sorted(os.listdir(abs_path))
                        if name not in self.BLOCKED_NAMES
                    )
                except PermissionError:
                    return "Error: Permission denied. Cannot list directory contents"

            if not os.path.exists(abs_path):
                return "Error: File not found"

            with open(abs_path, "r", encoding="utf-8") as f:
                content = f.read()

            lines = content.split("\n")
            start = 1

            if view_range:
                start, end = view_range

                if end == -1:
                    end = len(lines)

                if start < 1 or start > len(lines) or end < start:
                    return (
                        f"Error: Invalid view_range {view_range}. "
                        f"File has {len(lines)} lines."
                    )

                lines = lines[start - 1 : end]

            return "\n".join(f"{i}: {line}" for i, line in enumerate(lines, start))

        except UnicodeDecodeError:
            return "Error: File contains non-text content and cannot be displayed"
        except ValueError as e:
            return f"Error: {e!s}"
        except PermissionError:
            return "Error: Permission denied. Cannot access file."
        except Exception as e:  # noqa: BLE001
            return f"Error: {e!s}"

    def str_replace(self, file_path: str, old_str: str, new_str: str) -> str:
        try:
            abs_path = self._validate_path(file_path)

            if not os.path.exists(abs_path):
                return "Error: File not found"

            with open(abs_path, "r", encoding="utf-8") as f:
                content = f.read()

            match_count = self._count_matches(content, old_str)

            if match_count == 0:
                return (
                    "Error: No match found for replacement. "
                    "Please check your text and try again"
                )
            elif match_count > 1:
                return (
                    f"Error: Found {match_count} matches for replacement text. "
                    "Please provide more context to make a unique match."
                )

            self._backup_file(abs_path)
            new_content = content.replace(old_str, new_str)

            with open(abs_path, "w", encoding="utf-8") as f:
                f.write(new_content)

            return "Successfully replaced text at exactly one location."
        except ValueError as e:
            return f"Error: {e!s}"
        except PermissionError:
            return "Error: Permission denied. Cannot modify file."
        except Exception as e:  # noqa: BLE001
            return f"Error: {e!s}"

    def create(self, file_path: str, file_text: str) -> str:
        try:
            abs_path = self._validate_path(file_path)

            if os.path.exists(abs_path):
                return "Error: File already exists. Use str_replace to modify it."

            os.makedirs(os.path.dirname(abs_path), exist_ok=True)

            with open(abs_path, "w", encoding="utf-8") as f:
                f.write(file_text)

            return f"Successfully created {file_path}"
        except ValueError as e:
            return f"Error: {e!s}"
        except PermissionError:
            return "Error: Permission denied. Cannot create file."
        except Exception as e:  # noqa: BLE001
            return f"Error: {e!s}"

    def insert(self, file_path: str, insert_line: int, insert_text: str) -> str:
        try:
            abs_path = self._validate_path(file_path)

            if not os.path.exists(abs_path):
                return "Error: File not found"

            with open(abs_path, "r", encoding="utf-8") as f:
                lines = f.readlines()

            # insert_line = 0 là chèn vào đầu file, N là chèn sau dòng N
            if insert_line < 0 or insert_line > len(lines):
                return (
                    f"Error: Line number {insert_line} is out of range (0-{len(lines)})"
                )

            if not insert_text.endswith("\n"):
                insert_text += "\n"

            # Dòng cuối không có "\n" thì phải thêm, tránh dính vào text mới
            if insert_line > 0 and not lines[insert_line - 1].endswith("\n"):
                lines[insert_line - 1] += "\n"

            self._backup_file(abs_path)
            lines.insert(insert_line, insert_text)

            with open(abs_path, "w", encoding="utf-8") as f:
                f.writelines(lines)

            return f"Successfully inserted text after line {insert_line}"
        except ValueError as e:
            return f"Error: {e!s}"
        except PermissionError:
            return "Error: Permission denied. Cannot modify file."
        except Exception as e:  # noqa: BLE001
            return f"Error: {e!s}"

    def undo_edit(self, file_path: str) -> str:
        try:
            abs_path = self._validate_path(file_path)

            if not os.path.exists(abs_path):
                return "Error: File not found"

            return self._restore_backup(abs_path)
        except ValueError as e:
            return f"Error: {e!s}"
        except FileNotFoundError as e:
            return f"Error: {e!s}"
        except PermissionError:
            return "Error: Permission denied. Cannot restore file."
        except Exception as e:  # noqa: BLE001
            return f"Error: {e!s}"


text_editor_tool = TextEditorTool()


# Tool Running
def run_text_editor(tool_input):
    command = tool_input["command"]
    path = tool_input["path"]

    if command == "view":
        return text_editor_tool.view(path, tool_input.get("view_range"))
    elif command == "str_replace":
        return text_editor_tool.str_replace(
            path, tool_input["old_str"], tool_input.get("new_str", "")
        )
    elif command == "create":
        return text_editor_tool.create(path, tool_input["file_text"])
    elif command == "insert":
        # Các phiên bản schema đặt tên tham số khác nhau: insert_text / new_str
        insert_text = tool_input.get("insert_text", tool_input.get("new_str"))
        if insert_text is None:
            raise ValueError("Missing insert_text")
        return text_editor_tool.insert(path, tool_input["insert_line"], insert_text)
    elif command == "undo_edit":
        # Chỉ có ở schema cũ (Claude 3.5 / 3.7)
        return text_editor_tool.undo_edit(path)
    raise ValueError(f"Unknown text editor command: {command}")


def run_tool(tool_name, tool_input):
    if tool_name in ("str_replace_based_edit_tool", "str_replace_editor"):
        return run_text_editor(tool_input)
    raise ValueError(f"Unknown tool: {tool_name}")


def run_tools(message):
    tool_requests = [block for block in message.content if block.type == "tool_use"]
    tool_result_blocks = []

    for tool_request in tool_requests:
        print(
            f">>> Tool Call: {tool_request.input.get('command')} "
            f"{tool_request.input.get('path')}"
        )
        try:
            tool_output = run_tool(tool_request.name, tool_request.input)
            tool_result_block = {
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": json.dumps(tool_output),
                "is_error": tool_output.startswith("Error:"),
            }
        except Exception as e:  # noqa: BLE001
            tool_result_block = {
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": f"Error: {e}",
                "is_error": True,
            }

        tool_result_blocks.append(tool_result_block)

    return tool_result_blocks


# Tool definition
# Text editor là tool do Anthropic định nghĩa sẵn: chỉ cần type và name,
# không khai báo input_schema
def get_text_edit_schema(model):
    if model.startswith("claude-3-7-sonnet"):
        return {
            "type": "text_editor_20250124",
            "name": "str_replace_editor",
        }
    elif model.startswith("claude-3-5-sonnet"):
        return {
            "type": "text_editor_20241022",
            "name": "str_replace_editor",
        }
    elif model.startswith(
        ("claude-sonnet-", "claude-opus-", "claude-haiku-", "claude-fable-")
    ):
        # Claude 4 trở lên
        return {
            "type": "text_editor_20250728",
            "name": "str_replace_based_edit_tool",
        }
    else:
        raise ValueError(f"Editor schema version not known for model: {model}.")


# Run conversation
def run_conversation(messages):
    while True:
        response = chat(
            messages,
            model=model,
            tools=[get_text_edit_schema(model)],
            # create file cần nhiều token hơn mức mặc định 1000
            max_tokens=8000,
        )

        add_assistant_message(messages, response)
        print(text_from_message(response))

        if response.stop_reason != "tool_use":
            break

        tool_results = run_tools(response)
        add_user_message(messages, tool_results)

    return messages


messages = []

add_user_message(
    messages,
    """
    Open ./main.py file and write out a function to calculate pi to the 5th digit.
    
    Then create a ./test.py file to test your implementation.
    """,
)

run_conversation(messages)
