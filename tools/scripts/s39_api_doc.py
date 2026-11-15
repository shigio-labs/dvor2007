# Stage 39: dumps the Python docs of the retarget classes of this engine build (the API changed between versions).
import unreal

OUT = r'D:\dvor2007_work\auto\s39_api_doc.txt'
names = ['IKRigController', 'IKRetargeterController', 'IKRetargetBatchOperation', 'IKRigDefinitionFactory', 'IKRetargetFactory',
         'IKRetargetOpControllerBase', 'IKRetargetFKChainsController', 'IKRetargetIKChainsController',
         'IKRetargetPelvisMotionController', 'IKRetargetRunIKRigController', 'IKRetargetRootMotionController',
         'RetargetSourceOrTarget', 'RetargetAutoAlignMethod', 'AutoMapChainType', 'IKRigSolverControllerBase',
         'IKRigFBIKController', 'IKRigFullBodyIKSolver', 'IKRigFBIKSolver', 'IKRigDefinition', 'IKRetargeter',
         'AnimPoseEvaluationOptions', 'BoneTranslationRetargetingMode', 'SkeletalMesh', 'RootMotionRootLock']
lines = []
for n in dir(unreal):
    low = n.lower()
    if ('retarget' in low or low.startswith('ikrig')) and n not in names:
        names.append(n)
for n in names:
    c = getattr(unreal, n, None)
    lines.append('=' * 100)
    lines.append('%s%s' % (n, '' if c else '  MISSING'))
    if not c:
        continue
    lines.append(str(c.__doc__))
    for m in sorted(dir(c)):
        if m.startswith('_'):
            continue
        a = getattr(c, m, None)
        doc = getattr(a, '__doc__', None)
        if doc and callable(a) and m not in ('cast', 'get_class', 'get_default_object', 'get_editor_property', 'get_fname', 'get_full_name',
                                              'get_name', 'get_outer', 'get_outermost', 'get_package', 'get_path_name', 'get_typed_outer',
                                              'get_world', 'is_editor_property_overridden', 'is_package_external', 'modify', 'rename',
                                              'reset_editor_property', 'set_editor_properties', 'set_editor_property', 'static_class',
                                              'acquire_editor_element_handle', 'call_method', 'static_struct', 'assign', 'copy',
                                              'export_text', 'import_text', 'to_dict', 'to_tuple'):
            lines.append('  -- %s: %s' % (m, ' '.join(str(doc).split())[:700]))
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
unreal.log('S39_ api doc written, classes=%d' % len(names))
