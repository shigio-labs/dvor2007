# -*- coding: utf-8 -*-
"""Dvor2007 agent toolset: lets an MCP client (Claude) run editor Python in the live editor.

Registered from Content/Python/init_unreal.py through the UE 5.8 ToolsetRegistry, so it shows up in
the editor's MCP server (http://127.0.0.1:8000/mcp) as toolset 'dvor_agent_tools.DvorPyTools'.
Editor-only helper; has no effect on the packaged game.
"""
import contextlib
import io
import json
import time
import traceback

import unreal

import toolset_registry
from toolset_registry.registration import Registration

# Globals shared by every run_python / run_python_file call, so helpers defined once stay available.
_GLOBALS = {'__name__': '__dvor_agent__', 'unreal': unreal}
_MAX_OUT = 60000


def _exec(code: str, label: str) -> str:
    buf = io.StringIO()
    t0 = time.time()
    ok = True
    _GLOBALS.pop('result', None)
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(code, label, 'exec'), _GLOBALS)  # pylint: disable=exec-used
    except Exception:  # pylint: disable=broad-except
        ok = False
        buf.write('\n' + traceback.format_exc())
    out = buf.getvalue()
    if len(out) > _MAX_OUT:
        out = out[:2000] + '\n...[%d chars cut]...\n' % (len(out) - _MAX_OUT) + out[-(_MAX_OUT - 2000):]
    payload = {'ok': ok, 'sec': round(time.time() - t0, 2), 'out': out}
    if 'result' in _GLOBALS:
        payload['result'] = _GLOBALS.get('result')
    return json.dumps(payload, ensure_ascii=False, default=str)


@unreal.uclass()
class DvorPyTools(unreal.ToolsetDefinition):
    """Run editor Python (full `unreal` API) inside the live Unreal Editor for the Dvor2007 project."""

    @toolset_registry.tool_call
    @staticmethod
    def run_python(code: str) -> str:
        """Execute Python source in the editor on the game thread with the full `unreal` module.

        Globals persist between calls. Anything printed is captured. If the code sets a global
        named `result`, it is returned too (JSON-serialised, non-serialisable values via str()).

        Args:
            code: Python source to execute.
        Returns:
            JSON string: {"ok": bool, "sec": float, "out": captured stdout + traceback, "result": any}.
        """
        return _exec(code, '<run_python>')

    @toolset_registry.tool_call
    @staticmethod
    def run_python_file(path: str) -> str:
        """Execute a Python file in the editor on the game thread (same shared globals as run_python).

        Args:
            path: Absolute path of the .py file to execute.
        Returns:
            JSON string: {"ok": bool, "sec": float, "out": captured stdout + traceback, "result": any}.
        """
        with open(path, 'r', encoding='utf-8') as f:
            code = f.read()
        return _exec(code, path)


_registration = Registration([DvorPyTools])
_retry_handle = None
_retry_left = 600


def _retry_register(_dt: float) -> None:
    global _retry_handle, _retry_left
    _retry_left -= 1
    done = False
    try:
        done = bool(_registration.register())
    except Exception as e:  # pylint: disable=broad-except
        unreal.log_warning('[Dvor2007] agent toolset register failed: %s' % e)
        done = True
    if done or _retry_left <= 0:
        if _retry_handle is not None:
            unreal.unregister_slate_post_tick_callback(_retry_handle)
            _retry_handle = None
        unreal.log('[Dvor2007] agent toolset registered=%s' % done)


def install() -> None:
    """Register the toolset now, or keep retrying on editor ticks until the registry is up."""
    global _retry_handle
    try:
        if _registration.register():
            unreal.log('[Dvor2007] agent toolset registered')
            return
    except Exception as e:  # pylint: disable=broad-except
        unreal.log_warning('[Dvor2007] agent toolset register failed: %s' % e)
        return
    _retry_handle = unreal.register_slate_post_tick_callback(_retry_register)
