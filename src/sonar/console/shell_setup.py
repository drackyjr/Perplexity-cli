"""The ``sonar shell-setup`` command — generate shell completion scripts.

Outputs a shell-specific completion script that, when sourced in the user's
shell profile, enables tab-completion for all Sonar commands and options.
"""

from __future__ import annotations

import click

from sonar.console.root import sonar_cli

_PROG_NAME = "sonar"
_ENV_PREFIX = _PROG_NAME.upper()

# ── Completion script templates ─────────────────────────────────────────────

_BASH_SCRIPT = f"""\
# Sonar bash completion — add to ~/.bashrc
_sonar_completion() {{
    local IFS=$'\\n'
    COMPREPLY=( $( env COMP_WORDS="${{COMP_WORDS[*]}}" \\
                   COMP_CWORD=$COMP_CWORD \\
                   _{_ENV_PREFIX}_COMPLETE=bash_complete ${{COMP_WORDS[0]}} ) )
    return 0
}}
complete -o default -F _sonar_completion {_PROG_NAME}
"""

_ZSH_SCRIPT = f"""\
# Sonar zsh completion — add to ~/.zshrc
#compdef {_PROG_NAME}
_{_PROG_NAME}_completion() {{
    local -a completions
    local -a completions_with_descriptions
    local -a response
    (( ! $+commands[{_PROG_NAME}] )) && return 1
    response=("${{(@f)$(env COMP_WORDS="${{words[*]}}" \\
        COMP_CWORD=$((CURRENT-1)) \\
        _{_ENV_PREFIX}_COMPLETE=zsh_complete {_PROG_NAME})}}")
    for key descr in ${{(kv)response}}; do
        if [[ "$descr" == "_" ]]; then
            completions+=("$key")
        else
            completions_with_descriptions+=("$key":"$descr")
        fi
    done
    if [ -n "$completions_with_descriptions" ]; then
        _describe -V unsorted completions_with_descriptions -U
    fi
    if [ -n "$completions" ]; then
        compadd -U -V unsorted -a completions
    fi
}}
if [[ $zsh_eval_context[-1] == loadautofunc ]]; then
    _{_PROG_NAME}_completion "$@"
else
    compdef _{_PROG_NAME}_completion {_PROG_NAME}
fi
"""

_FISH_SCRIPT = f"""\
# Sonar fish completion
complete -c {_PROG_NAME} -f -a \\
    "(env _{_ENV_PREFIX}_COMPLETE=fish_complete \\
          COMP_WORDS=(commandline -cp) \\
          COMP_CWORD=(commandline -t) {_PROG_NAME})"
"""

_POWERSHELL_SCRIPT = f"""\
# Sonar PowerShell completion — add to $PROFILE
Register-ArgumentCompleter -Native -CommandName {_PROG_NAME} -ScriptBlock {{
    param($wordToComplete, $commandAst, $cursorPosition)
    $env:COMP_WORDS = $commandAst.ToString()
    $env:COMP_CWORD = $cursorPosition
    $env:_{_ENV_PREFIX}_COMPLETE = "powershell_complete"
    {_PROG_NAME} | ForEach-Object {{
        [System.Management.Automation.CompletionResult]::new(
            $_, $_, "ParameterValue", $_
        )
    }}
    Remove-Item Env:\\_{_ENV_PREFIX}_COMPLETE
    Remove-Item Env:\\COMP_WORDS
    Remove-Item Env:\\COMP_CWORD
}}
"""

_SHELL_SCRIPTS: dict[str, str] = {
    "bash": _BASH_SCRIPT,
    "zsh": _ZSH_SCRIPT,
    "fish": _FISH_SCRIPT,
    "powershell": _POWERSHELL_SCRIPT,
}


# ── Command ─────────────────────────────────────────────────────────────────


@sonar_cli.command(name="shell-setup")
@click.argument(
    "shell",
    type=click.Choice(["bash", "zsh", "fish", "powershell"], case_sensitive=False),
)
def shell_setup(shell: str) -> None:
    """Generate shell completion scripts for Sonar.

    Outputs a completion script for the specified shell.
    Source this script in your shell profile for tab-completion support.

    \b
    Examples
    --------
      # Bash (add to ~/.bashrc)
      eval "$(sonar shell-setup bash)"

      # Zsh (add to ~/.zshrc)
      eval "$(sonar shell-setup zsh)"

      # Fish
      sonar shell-setup fish | source

      # PowerShell (add to $PROFILE)
      sonar shell-setup powershell | Invoke-Expression
    """
    script = _SHELL_SCRIPTS[shell.lower()]
    click.echo(script)
