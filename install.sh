#!/usr/bin/env bash
# DevOps / SRE. Установка только для текущего пользователя.
set -euo pipefail

install_devops() (
    set -euo pipefail
    if (( EUID == 0 )); then
        echo 'Запусти установку от обычного пользователя без sudo.' >&2
        exit 1
    fi
    for tool in curl python3 sha256sum mktemp; do
        if ! command -v "$tool" >/dev/null 2>&1; then
            echo "Не найдена программа $tool. Для Ubuntu нужны curl, python3 и coreutils." >&2
            exit 1
        fi
    done
    python3 -c 'import sys; sys.exit("Требуется Python 3.10 или новее") if sys.version_info < (3,10) else None'
    local revision='d65ad582bf56ac4efc5d50d1ba245ad3a35f5883'
    local digest='c70afb745c05930410b21a38c100823933145c39d19bab4fbe254bc878f3dbe5'
    local tmp
    tmp="$(mktemp -d)"
    trap 'rm -f -- "$tmp/DevOps.pyz"; rmdir -- "$tmp"' EXIT
    echo 'Загружаю DevOps / SRE для Ubuntu…'
    curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --connect-timeout 15 --max-time 120 \
        "https://raw.githubusercontent.com/pusherka999/devops/$revision/DevOps.pyz" \
        -o "$tmp/DevOps.pyz"
    if ! (cd "$tmp" && printf '%s  DevOps.pyz\n' "$digest" | sha256sum --check --status); then
        echo 'Контрольная сумма не совпала. Установка остановлена.' >&2
        exit 1
    fi
    python3 "$tmp/DevOps.pyz" install --bashrc
    "$HOME/.local/bin/devops" --help >/dev/null
    printf '\nГотово. В новом терминале Bash набери devops.\nДля запуска прямо сейчас: ~/.local/bin/devops\n'
)
install_devops

