# -*- coding: utf-8 -*-
# A) prepend the helpers + prepare that the rewrite still needs
P = r'src\a7r3-native-ui\menu-ui\graphics.c'
d = open(P, 'rb').read().decode('utf-8')
helpers = '''static uint32_t tid(void){register uint32_t r0 __asm__("r0");register uint32_t r7 __asm__("r7")=224;__asm__ volatile("svc 0":"=r"(r0):"r"(r7):"memory","cc");return r0;}
static int same_entries(const struct a7_gfx_snapshot*a,const struct a7_gfx_snapshot*b){
 if(!a||!b||a->layers!=b->layers||a->screens!=b->screens)return 0;
 for(unsigned i=0;i<a->layers;i++)if(a->layer[i].id!=b->layer[i].id||a->layer[i].object!=b->layer[i].object)return 0;
 for(unsigned i=0;i<a->screens;i++)if(a->screen[i].id!=b->screen[i].id||a->screen[i].object!=b->screen[i].object)return 0;
 return 1;
}
static int absent(const struct a7_gfx_snapshot*s){for(unsigned i=0;i<s->layers;i++)if(s->layer[i].id==A7_LAYER_ID)return 0;for(unsigned i=0;i<s->screens;i++)if(s->screen[i].id==A7_LAYER_ID)return 0;return 1;}
static int ids(const struct a7_gfx_api*a){uint32_t d,h,i;
 return a->reader(a->reader_context,a->default_id,&d,4)&&a->reader(a->reader_context,a->hidden_id,&h,4)&&a->reader(a->reader_context,a->invisible_id,&i,4)&&d&&h&&i&&A7_LAYER_ID!=d&&A7_LAYER_ID!=h&&A7_LAYER_ID!=i;}
static int reserved_layers(const struct a7_gfx_api*a,const struct a7_gfx_snapshot*s){uint32_t d,h;unsigned dc=0,hc=0;
 if(!a->reader(a->reader_context,a->default_id,&d,4)||!a->reader(a->reader_context,a->hidden_id,&h,4))return 0;
 for(unsigned j=0;j<s->layers;j++){dc+=s->layer[j].id==d;hc+=s->layer[j].id==h;}return dc==1&&hc==1;}
int a7_gfx_prepare(struct a7_gfx_context*c,const struct a7_gfx_api*a,uint32_t owner){
 if(!c||!a||!owner)return 0;for(unsigned i=0;i<sizeof(*c);i++)((uint8_t*)c)[i]=0;c->api=*a;c->report.version=1;c->report.owner_tid=owner;c->report.font_id=0xffffffffu;
 if(tid()!=owner){c->report.thread_errors++;c->report.status=20;return 0;}
 if(!ids(a)||!a7_gfx_snapshot(a,&c->before)||!absent(&c->before)||!reserved_layers(a,&c->before)){c->report.status=c->before.status?100+c->before.status:21;c->report.reads=c->before.reads;c->report.bytes=c->before.bytes;return 0;}
 c->report.pre_valid=1;c->report.before_layers=c->before.layers;c->report.before_screens=c->before.screens;return 1;
}

'''
anchor = 'int a7_gfx_create(struct a7_gfx_context *c) {'
assert d.count(anchor) == 1
d = d.replace(anchor, helpers + anchor)

junk = '''    if (c->layer_live) {
        if (r->screen && r->label) {
            void *pre[2] = {c->layer, c->label};
            (void)pre;
        }
    }
'''
assert d.count(junk) == 1
d = d.replace(junk, '')
open(P, 'wb').write(d.encode('utf-8'))
print('graphics.c: helpers restored, junk removed')

# B) graphics.h: more labels + per-font state
H = r'src\a7r3-native-ui\menu-ui\graphics.h'
h = open(H, 'rb').read().decode('utf-8')
h = h.replace('#define A7_GFX_LABELS 8', '#define A7_GFX_LABELS 40')
old = 'void*layer;void*label;void*labels[A7_GFX_LABELS];char text[A7_GFX_LABELS][64];uint32_t record[2],font[18];uint32_t font_live,record_live,label_live,layer_live;'
assert h.count(old) == 1, h.count(old)
new = 'void*layer;void*label;void*labels[A7_GFX_LABELS];char text[A7_GFX_LABELS][64];uint32_t records[6][2],fontbuf[6][18],font_ids[6];uint32_t font_live,record_live,label_live,layer_live;'
h = h.replace(old, new)
open(H, 'wb').write(h.encode('utf-8'))
print('graphics.h: 40 labels, 6 font slots')
