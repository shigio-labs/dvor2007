for script in ['s26_import.py','s26_layout.py','s26_goods.py']:
 p='E:/dvor2007/fix/'+script
 exec(compile(open(p,encoding='utf8').read(),p,'exec'))
