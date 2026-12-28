def select_history(
    history,
    max_messages,
    max_characters,
):
    """新しい履歴を上限内で選択する"""

    selected = []
    used_characters = 0

    for message in reversed(history or []):
        role = message.get("role")
        content = message.get("content")

        if role not in ("user", "assistant") or not isinstance(content, str):
            continue

        if not content:
            continue

        if len(selected) >= max_messages:
            break

        if used_characters + len(content) > max_characters:
            remaining = max_characters - used_characters

            if remaining <= 0:
                break

            content = content[-remaining:]

        selected.append({
            "role": role,
            "content": content,
        })
        used_characters += len(content)

    selected.reverse()

    return selected, used_characters


def get_history_usage(
    history,
    max_messages,
    max_characters,
):
    """履歴上限に対する選択件数と文字数を返す"""

    selected, used_characters = select_history(
        history,
        max_messages,
        max_characters,
    )

    return {
        "message_count": len(selected),
        "character_count": used_characters,
        "max_messages": max_messages,
        "max_characters": max_characters,
    }
