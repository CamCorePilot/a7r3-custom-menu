"""Build a7r3_menu_prototype_v5.html from v4 plus v5_data.json (real settings from the camera firmware).
Every edit must match exactly once, so a changed v4 cannot be patched silently."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "a7r3_menu_prototype_v4.html"), encoding="utf-8").read()
data = open(os.path.join(HERE, "v5_data.json"), encoding="utf-8").read().strip()
json.loads(data)  # fail early on a broken data file


def sub(old, new, s):
    assert s.count(old) == 1, ("expected exactly one match", old[:70], s.count(old))
    return s.replace(old, new)


def sub_re(pattern, new, s):
    out, n = re.subn(pattern, lambda m: new, s, count=1, flags=re.S)
    assert n == 1, ("regex did not match", pattern[:60])
    return out


s = src
# ---- page text
s = sub("<title>α7R III 菜单原型 v4 · 整套替换 · 640×480</title>", "<title>α7R III 菜单原型 v5 · 真实设置表 · 640×480</title>", s)
s = sub('<b>α7R III 菜单原型 v4</b><span>整套替换 · 新功能融入原菜单 · 12 格可自定义快捷设置 · 严格 640×480 · <a href="a7r3_menu_prototype_v3.html" style="color:#8f8f8b">v3</a></span>',
        '<b>α7R III 菜单原型 v5</b><span>真实设置表（相机固件） · 新功能融入原菜单 · 12 格可自定义快捷设置 · 严格 640×480 · <a href="a7r3_menu_prototype_v4.html" style="color:#8f8f8b">v4</a></span>', s)
s = sub_re(r"<tr><th>数据来源</th><td>.*?</td></tr>",
           "<tr><th>数据来源</th><td>设置的名称、编号和全部选项来自相机固件里解码出来的真实设置表（中文名取自机内语言文件）；原厂菜单条目（206 项）来自官方说明书目录，其中约 180 项已对应到真实设置，点开显示真实选项列表。标「真机实测」的当前值是 2026-12-08 从本机菜单读出的真实值（拍摄模式=单张、对焦=AF-C、区域=广域、测光=多重、ISO=AUTO、WB=AWB、创意风格=Std、DRO=AUTO、文件格式=RAW & JPEG、JPEG=超精细、尺寸=42M）；静音拍摄、防抖等未读到的项仍为示意值。EXT 项的值是我们自己的功能。</td></tr>", s)

# ---- data + registry
s = sub("<script>\n(()=>{\n'use strict';", '<script id="v5" type="application/json">' + data + "</script>\n<script>\n(()=>{\n'use strict';", s)
s = sub_re(r"// 原厂（示意值）\n.*?// 新功能（EXT）",
           """// 原厂：来自相机固件的真实设置表（名称、编号、选项为真实数据；当前值见 DATA.R 标记）
const DATA=JSON.parse($('#v5').textContent),GRP=CAT.map(g=>g.z);
Object.entries(DATA.S).forEach(([k,d])=>{V[k]=DATA.D[k]!==undefined?DATA.D[k]:d.o[0][0];
  R[k]={id:k,s:d.s,z:d.z,en:d.e,oe:d.o.map(x=>x[2]),grp:DATA.Q.includes(k)?'常用':(GRP[d.g]||'其他'),type:'enum',opts:d.o.map(x=>[x[0],x[1]]),ext:false,
    desc:`原厂 · 编号 0x${d.i.toString(16).toUpperCase()} · ${d.o.length} 项 · ${(DATA.R||[]).includes(k)?'真机实测':'示意值'}`}});
// 新功能（EXT）""", s)
s = sub("""const GO=['驱动','对焦','曝光','色彩','画质','显示','网络','回放','系统'];
const PICK=Object.values(R).filter(r=>r.type==='enum'||r.type==='toggle'||r.type==='ruler').sort((a,b)=>GO.indexOf(a.grp)-GO.indexOf(b.grp)).map(r=>r.id);""",
        """Object.values(R).forEach(r=>{if(r.ext)r.grp='新功能'});
const GO=['常用','新功能',...GRP,'其他'];
const PICK=Object.values(R).filter(r=>r.type==='enum'||r.type==='toggle'||r.type==='ruler').map((r,i)=>[r,i])
  .sort((a,b)=>GO.indexOf(a[0].grp)-GO.indexOf(b[0].grp)||(a[0].grp==='常用'?DATA.Q.indexOf(a[0].id)-DATA.Q.indexOf(b[0].id):a[1]-b[1])).map(x=>x[0].id);""", s)
s = sub("const LIST=CAT.map((g,ci)=>{const out=[];g.items.forEach((it,i)=>{out.push({z:it.z,e:it.e});",
        "const LIST=CAT.map((g,ci)=>{const out=[];g.items.forEach((it,i)=>{const k=DATA.L[ci+'.'+i];out.push(k?{z:it.z,e:it.e,k}:{z:it.z,e:it.e});", s)

# ---- state, quick defaults
s = sub("q:['drive','focusm','focusa','wb','iso','meter','fmt','silent','ss','cs','lut','steps'],",
        "q:['DriveMode','FocusMode','FocusArea','WhiteBalance','ISOSensitivity','MeteringMode','StlImageRecordFormat','SilentShutter','StillSteadyShot','CreativeStyle','lut','steps'],", s)
s = sub("pi:0,ps:0,pf:0,msg:'',last:15};", "pi:0,ps:0,pf:0,oi:0,os:0,msg:'',last:15};", s)

# ---- footer hints, rows, picker
s = sub("ext:[['◀▶','调节'],['●','确定'],['MENU','返回']],pick:[['▲▼','移动'],['●','选择'],['MENU','取消']]})[S.view]",
        "ext:[['◀▶','调节'],['●','确定'],['MENU','返回']],opt:[['▲▼','移动'],['●','选定'],['◀','返回'],['MENU','返回']],pick:[['▲▼','移动'],['◀▶','换分组'],['●','选择'],['MENU','取消']]})[S.view]", s)
s = sub("{z:r.z,e:r.e,v:'›'});", "{z:r.z,e:r.e,v:r.k?val(r.k):'›'});", s)
s = sub("const rows=PICK.map(id=>({z:R[id].z,e:R[id].grp,v:val(id),bd:R[id].ext}))",
        "const rows=PICK.map(id=>({z:R[id].z,e:(R[id].en?R[id].en+' · ':'')+R[id].grp,v:val(id),bd:R[id].ext}))", s)
s = sub("micro:'SLOT '+String(S.pf+1).padStart(2,'0'),act:'pk'",
        "micro:'SLOT '+String(S.pf+1).padStart(2,'0')+` <span data-a=\"pgrp:1\" style=\"display:inline-block;min-width:104px;height:46px;line-height:46px;text-align:center;border:1px solid rgba(255,255,255,.34)\">${R[PICK[S.pi]].grp} ▸</span>`,act:'pk'", s)

# ---- real option list view + extended page tags
s = sub("function stockHtml(){const g=CAT[S.cat]",
        """/* 真实选项列表（原厂设置） */
function optHtml(){const r=R[S.x],n=r.opts.length;S.oi=clamp(S.oi,0,n-1);if(S.oi<S.os)S.os=S.oi;if(S.oi>=S.os+LV)S.os=S.oi-LV+1;S.os=clamp(S.os,0,Math.max(0,n-LV));
  const rows=r.opts.map((o,i)=>({z:o[1],e:r.oe[i]||'',v:String(o[0])===String(V[S.x])?'●':''}));
  return pagedHtml({title:r.z,micro:(r.en||'').toUpperCase(),act:'op',track:'optrack',l:'OPT'},rows,S.oi,S.os)}
function stockHtml(){const g=CAT[S.cat]""", s)
s = sub("<span class=\"mi\">${g.z} › EXT</span>", "<span class=\"mi\">${g.z} › ${r.ext?'EXT':'设置'}</span>", s)
s = sub("dockWrap('','ADJUST · EXT',instr(S.x),true)", "dockWrap('','ADJUST'+(r.ext?' · EXT':''),instr(S.x),true)", s)
s = sub("{quick:quickHtml,main:mainHtml,list:listHtml,stock:stockHtml,ext:extHtml,pick:pickHtml}", "{quick:quickHtml,main:mainHtml,list:listHtml,stock:stockHtml,ext:extHtml,opt:optHtml,pick:pickHtml}", s)

# ---- HUD references
s = sub("<span class=\"chip\">${val('focusm')}</span>", "<span class=\"chip\">${val('FocusMode')}</span>", s)
s = sub("${val('iso')==='自动'?'AUTO':val('iso')}", "${val('ISOSensitivity').replace(/^ISO\\s*/,'')}", s)
s = sub("WB ${val('wb')} · ${val('drive')}", "WB ${val('WhiteBalance')} · ${val('DriveMode')}", s)

# ---- input handling
s = sub("function openRow(i){const r=LIST[S.cat][i];S.li=i;if(r.x){S.x=r.x;S.view='ext'}else{S.view='stock';S.sp=0}}",
        "function openRow(i){const r=LIST[S.cat][i];S.li=i;if(r.x){S.x=r.x;S.view='ext'}else if(r.k){S.x=r.k;S.view='opt';S.oi=Math.max(0,R[r.k].opts.findIndex(o=>String(o[0])===String(V[r.k])));S.os=0}else{S.view='stock';S.sp=0}}\n"
        "function jumpGrp(d){const gs=[...new Set(PICK.map(i=>R[i].grp))],j=clamp(gs.indexOf(R[PICK[S.pi]].grp)+d,0,gs.length-1);S.pi=PICK.findIndex(i=>R[i].grp===gs[j])}\n"
        "function pickOpt(i){const r=R[S.x];S.oi=i;V[S.x]=r.opts[i][0];say(`${r.z} → ${val(S.x)}`);S.view='list'}", s)
s = sub("  if(v==='pick'){if(k==='ArrowDown')S.pi=Math.min(PICK.length-1,S.pi+1);else if(k==='ArrowUp')S.pi=Math.max(0,S.pi-1);else if(k==='Enter')assign();else if(k==='Escape'||k==='ArrowLeft')S.view='quick'}}",
        "  if(v==='opt'){const n=R[S.x].opts.length;if(k==='ArrowDown')S.oi=Math.min(n-1,S.oi+1);else if(k==='ArrowUp')S.oi=Math.max(0,S.oi-1);else if(k==='Enter')pickOpt(S.oi);else if(k==='Escape'||k==='ArrowLeft')S.view='list';return}\n"
        "  if(v==='pick'){if(k==='ArrowDown')S.pi=Math.min(PICK.length-1,S.pi+1);else if(k==='ArrowUp')S.pi=Math.max(0,S.pi-1);else if(k==='ArrowRight')jumpGrp(1);else if(k==='ArrowLeft')jumpGrp(-1);else if(k==='Enter')assign();else if(k==='Escape')S.view='quick'}}", s)
s = sub("  else if(v==='pick')S.pi=clamp(S.pi+(e.shiftKey?5*d:d),0,PICK.length-1);",
        "  else if(v==='pick')S.pi=clamp(S.pi+(e.shiftKey?5*d:d),0,PICK.length-1);\n  else if(v==='opt')S.oi=clamp(S.oi+(e.shiftKey?5*d:d),0,R[S.x].opts.length-1);", s)
s = sub("  else if(k==='pk'){S.pi=+a;assign()}",
        "  else if(k==='pk'){S.pi=+a;assign()}\n  else if(k==='op'){pickOpt(+a)}\n  else if(k==='pgrp'){jumpGrp(+a)}", s)
s = sub("else if(k==='lstrack'||k==='pktrack'){const r=el.getBoundingClientRect(),f=clamp((e.clientX-r.left)/r.width,0,1);if(k==='lstrack'){const n=LIST[S.cat].length;S.li=clamp(Math.round(f*(n-1)),0,n-1)}else S.pi=clamp(Math.round(f*(PICK.length-1)),0,PICK.length-1)}",
        "else if(k==='lstrack'||k==='pktrack'||k==='optrack'){const r=el.getBoundingClientRect(),f=clamp((e.clientX-r.left)/r.width,0,1);if(k==='lstrack'){const n=LIST[S.cat].length;S.li=clamp(Math.round(f*(n-1)),0,n-1)}else if(k==='optrack'){S.oi=clamp(Math.round(f*(R[S.x].opts.length-1)),0,R[S.x].opts.length-1)}else S.pi=clamp(Math.round(f*(PICK.length-1)),0,PICK.length-1)}", s)
s = sub("if(H.has('x'))S.x=H.get('x');", "if(H.has('x'))S.x=H.get('x');\nif(H.has('oi'))S.oi=Math.max(0,+H.get('oi'));", s)
s = sub("{mode:'hud',d:'mix'},{mode:'hud',d:'inst'}];", "{mode:'menu',view:'opt',x:'FocusArea',oi:3,d:'mix'},{mode:'menu',view:'opt',x:'ISOSensitivity',oi:9,d:'inst'},{mode:'hud',d:'mix'},{mode:'hud',d:'inst'}];", s)

out = os.path.join(HERE, "a7r3_menu_prototype_v5.html")
open(out, "w", encoding="utf-8", newline="\n").write(s)
print("wrote", out, len(s), "bytes")
