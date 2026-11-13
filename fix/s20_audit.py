"""Read-only saved scene audit after the Stage 20 edits."""
result={
 'laundry_visible':[label(a) for a in find('Laundry|Clothesline') if not a.hidden],
 'bare_trees':len(find('^S20_BareTree_')),
 'dry_shrubs':len(find('^S20_DryShrub_')),
 'litter_patches':len(find('^S20_Litter_')),
 'falling_leaves':len(find('^S20_FallingLeaf_')),
 'added_graffiti':len(find('^S20_Graffiti_')),
 'dirty_maps':[str(x) for x in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()],
 'matiz_headlights_visible':[c.is_visible() for c in one('S14_DrivableCar_Matiz').get_components_by_class(unreal.LightComponent)],
 'niva_two_sided':smc(one('S16G_Car_niva2121')).get_material(0).get_editor_property('two_sided'),
}
open(S18_OUT+'/final_audit.json','w',encoding='utf-8').write(json.dumps(result,ensure_ascii=False,indent=2))
print(result)
