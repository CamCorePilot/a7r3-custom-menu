# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')

# 1) boot-health marker helper (raw ARM EABI syscalls, no libc file I/O)
anchor = 'static void input_hook(void*event);'
assert d.count(anchor) == 1
helper = '''static long sc3(long n,long a,long b,long c){
 register long r0 __asm__("r0")=a;register long r1 __asm__("r1")=b;register long r2 __asm__("r2")=c;
 register long r7 __asm__("r7")=n;__asm__ volatile("svc 0":"+r"(r0):"r"(r0),"r"(r1),"r"(r2),"r"(r7):"memory","cc");
 return r0;
}
static void bootmark(void){
 static const char path[]="/tmp/a7r_menu_ok";
 long fd=sc3(5,(long)(uintptr_t)path,0x241,0644);   /* O_WRONLY|O_CREAT|O_TRUNC */
 if(fd<0)return;
 sc3(4,fd,(long)(uintptr_t)"ok\\n",3);              /* write */
 sc3(6,fd,0,0);                                    /* close */
}
'''
d = d.replace(anchor, helper + anchor)

# 2) write the marker once the page content is up
old = 'int mp_view_content_open(void){\n if(s.v7.status)return 1;\n'
assert d.count(old) == 1
new = 'int mp_view_content_open(void){\n if(s.v7.status)return 1;\n if(!s.boot_marked){s.boot_marked=1;bootmark();}\n'
d = d.replace(old, new)

anchor2 = 'uint32_t hook_cell,hook_prev'
assert d.count(anchor2) == 1
d = d.replace(anchor2, 'uint32_t boot_marked;\n' + anchor2)
open(P, 'wb').write(d.encode('utf-8'))
print('boot-health marker added')
