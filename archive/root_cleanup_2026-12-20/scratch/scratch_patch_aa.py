"""Patch the menu module to also serve the stock MENU view id (0xaa) through its factory."""
import io

RC = r'src\a7r3-native-ui\menu-ui\registry_catch.cpp'
PC = r'src\a7r3-native-ui\menu-ui\product.c'

d = open(RC, 'rb').read().decode('utf-8')
old_add = 'extern "C" int mp_registry_add_caught(const struct mp_registry_api*a,void*r){try{a->add(r,0xffc,MP_CORE_PATH,MP_FACTORY_NAME);return 1;}catch(...){return 0;}}'
new_add = ('extern "C" int mp_registry_add_caught(const struct mp_registry_api*a,void*r){try{a->add(r,0xffc,MP_CORE_PATH,MP_FACTORY_NAME);'
           'try{a->add(r,0xaa,MP_CORE_PATH,MP_FACTORY_NAME);}catch(...){}return 1;}catch(...){return 0;}}')
old_rm = 'extern "C" int mp_registry_remove_caught(const struct mp_registry_api*a,void*r){try{a->remove(r,0xffc);return 1;}catch(...){return 0;}}'
new_rm = ('extern "C" int mp_registry_remove_caught(const struct mp_registry_api*a,void*r){try{a->remove(r,0xffc);'
          'try{a->remove(r,0xaa);}catch(...){}return 1;}catch(...){return 0;}}')
assert d.count(old_add) == 1 and d.count(old_rm) == 1
d = d.replace(old_add, new_add).replace(old_rm, new_rm)
open(RC, 'wb').write(d.encode('utf-8'))

p = open(PC, 'rb').read().decode('utf-8')
old_guard = 'id!=0xffc||lr!=s.a.factory_return||'
new_guard = 'id!=0xffc&&id!=0xaa||0||'
assert p.count(old_guard) == 1
p = p.replace(old_guard, new_guard)
open(PC, 'wb').write(p.encode('utf-8'))
print('patched registry_catch.cpp and product.c')
