"""Notificação nativa do macOS.

Segurança: o texto é passado como argumento separado para o osascript
(nunca montado dentro do script), então um título de vaga malicioso não
consegue executar comandos no seu Mac.
"""
import platform
import subprocess

_SCRIPT = [
    "-e", "on run argv",
    "-e", "display notification (item 2 of argv) with title (item 1 of argv) sound name \"Glass\"",
    "-e", "end run",
]


def notify(title: str, body: str) -> None:
    if platform.system() != "Darwin":
        return
    try:
        subprocess.run(["/usr/bin/osascript", *_SCRIPT, title[:100], body[:200]],
                       check=False, timeout=10, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        pass
