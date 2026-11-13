# Stage 37: after enabling more MCP toolset plugins - confirm the project loads and list the toolset plugins that are on.
import unreal
names = []
try:
    names = [str(n) for n in unreal.PluginBlueprintLibrary.get_enabled_plugin_names()]
except Exception as e:
    unreal.log_warning('S37_TOOLSETS enabled-plugin query failed: %s' % e)
ts = sorted(n for n in names if 'toolset' in n.lower())
unreal.log('S37_TOOLSETS enabled=%d: %s' % (len(ts), ', '.join(ts)))
unreal.log('S37_TOOLSETS_OK')
