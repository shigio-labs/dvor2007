# -*- coding: utf-8 -*-
"""Editor start-up hook for Dvor2007 (run by PythonScriptPlugin for every Content/Python folder).

Registers the agent toolset used for level dressing over MCP. Safe to delete: nothing in the game
depends on it.
"""
import unreal

try:
    import dvor_agent_tools
    dvor_agent_tools.install()
except Exception as _e:  # pylint: disable=broad-except
    unreal.log_warning('[Dvor2007] agent toolset not installed: %s' % _e)
