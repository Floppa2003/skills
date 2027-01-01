"""Convert reviewed Codex text rollouts to a private AutoFA steps JSONL. No network."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile


def text_parts(value, line):
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and value and all(
        part.get("type") in ("input_text", "output_text", "text")
        and isinstance(part.get("text"), str) for part in value
    ):
        return [part["text"] for part in value]
    raise ValueError(f"expected only text at line {line}")


def plain_text(value, line):
    return "\n".join(text_parts(value, line))


INTERNAL_CONTEXT = re.compile(
    r"""<codex_internal_context(?:\s+[\w.-]+=(?:"[^"<>]*"|'[^'<>]*'))*\s*>"""
    r".*</codex_internal_context>", re.DOTALL,
)


def user_text(content, line, steps):
    visible = []
    for part in text_parts(content, line):
        stripped = part.strip()
        if stripped.startswith("# AGENTS.md instructions") or re.search(r"</?INSTRUCTIONS\b", stripped):
            body, end, suffix = stripped.partition("</INSTRUCTIONS>")
            if not end or not re.fullmatch(
                r"# AGENTS\.md instructions(?: for [^\n]+)?\s+<INSTRUCTIONS>.*", body, re.DOTALL
            ) or stripped.count("<INSTRUCTIONS>") != 1 or stripped.count("</INSTRUCTIONS>") != 1:
                raise ValueError(f"ambiguous instructions at line {line}")
            if not suffix.strip():
                continue
            stripped = suffix.strip()
            if not stripped.startswith("<environment_context>"):
                raise ValueError(f"ambiguous instructions at line {line}")
        if (stripped.startswith("<environment_context>") and stripped.endswith("</environment_context>")
                and stripped.count("<environment_context>") == stripped.count("</environment_context>") == 1):
            continue
        if not re.search(r"</?(?:codex_internal_context|environment_context)\b", part):
            visible.append(part)
        elif INTERNAL_CONTEXT.fullmatch(stripped) and part.count("codex_internal_context") == 2:
            steps.append(dict(source="environment", line=line, message="[Codex internal context]"))
        else:
            raise ValueError(f"ambiguous internal context at line {line}")
    return "\n".join(visible)


def convert(path):
    steps, calls = [], {}
    question = sid = None
    with path.open(encoding="utf-8") as file:
        for line, raw in enumerate(file, 1):
            event = json.loads(raw)
            kind, p = event["type"], event["payload"]
            item = p.get("type")
            if line == 1:
                if kind != "session_meta" or not p.get("id"):
                    raise ValueError("expected session_meta with id")
                if "subagent" in p.get("source", {}):
                    raise ValueError("select parent sessions only")
                sid = hashlib.sha256(p["id"].encode()).hexdigest()
                continue
            if kind == "event_msg":
                if item in ("thread_rolled_back", "turn_aborted"):
                    raise ValueError(f"reverted or aborted history at line {line}")
                continue  # UI events mirror response items.
            if kind in ("turn_context", "token_usage_record"):
                continue
            if kind == "compacted":
                steps.append(dict(source="environment", line=line, message="[context compacted]"))
                continue
            if kind != "response_item":
                raise ValueError(f"unsupported event at line {line}")
            if item == "reasoning":
                continue
            if item == "message":
                role = p["role"]
                if role in ("system", "developer"):
                    continue
                if role not in ("user", "assistant") or not p["content"]:
                    raise ValueError(f"unsupported message at line {line}")
                if role == "user":
                    text = user_text(p["content"], line, steps)
                    if not text.strip():
                        continue
                    if question is None:
                        question = text
                        continue
                else:
                    text = plain_text(p["content"], line)
                steps.append(dict(source="agent" if role == "assistant" else "user",
                                  message=text, line=line, phase=p.get("phase")))
            elif item in ("function_call", "custom_tool_call"):
                key = p["call_id"]
                if not key or key in calls or not p["name"]:
                    raise ValueError(f"missing or repeated call identity at line {line}")
                args = plain_text(p["input" if item == "custom_tool_call" else "arguments"], line)
                call = dict(name=p["name"], arguments=args, call_id=key, type=item)
                calls[key] = dict(source="agent", tool_calls=[call], line=line)
                steps.append(calls[key])
            elif item in ("function_call_output", "custom_tool_call_output"):
                step = calls.get(p["call_id"])
                if (not step or "observation" in step or p["output"] is None
                        or step["tool_calls"][0]["type"] + "_output" != item):
                    raise ValueError(f"unmatched or repeated tool output at line {line}")
                step.update(observation=plain_text(p["output"], line), output_line=line)
            else:
                raise ValueError(f"unsupported response item at line {line}")
    if (not question or not steps or steps[-1]["source"] != "agent"
            or not steps[-1].get("message", "").strip()
            or steps[-1].get("phase") not in (None, "final_answer")):
        raise ValueError("expected a user request and a concluding agent message")
    if any("observation" not in step for step in calls.values()):
        raise ValueError("incomplete tool calls")
    return dict(problem_id=sid, question=question, steps=steps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewed", action="store_true", required=True,
                        help="Inputs were reviewed and redacted. This tool copies text and tool data.")
    parser.add_argument("-o", "--output", type=Path, required=True, help="New .jsonl file")
    parser.add_argument("inputs", type=Path, nargs="+")
    args = parser.parse_args()
    if args.output.suffix != ".jsonl":
        parser.error("output must end in .jsonl")
    seen = set()
    # Publish only a complete batch; never overwrite another export or follow a target link.
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp) / "rows"
        with stage.open("x", encoding="utf-8") as out:
            for i, path in enumerate(args.inputs, 1):
                try:
                    if not path.is_file():
                        parser.error(f"input {i}: expected a regular file")
                    row = convert(path)
                except (KeyError, TypeError, AttributeError, UnicodeError, json.JSONDecodeError):
                    parser.error(f"input {i}: invalid JSONL or unsupported text schema")
                except ValueError as exc:
                    parser.error(f"input {i}: {exc}")
                if row["problem_id"] in seen:
                    parser.error(f"input {i}: duplicate session")
                seen.add(row["problem_id"])
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
        stage.chmod(0o600)
        try:
            os.link(stage, args.output)
        except FileExistsError:
            parser.error("output already exists")
    print(f"Exported {len(seen)} sessions locally. Outcomes unknown; content is not anonymized.")


if __name__ == "__main__":
    main()
