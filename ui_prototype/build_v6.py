# -*- coding: utf-8 -*-
"""Build a7r3_menu_prototype_v6.html: Sony-style three-column shell over the v6 layout."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "v5_data.json").read_text(encoding="utf-8"))
LAY = json.loads((HERE / "v6_layout.json").read_text(encoding="utf-8"))

# long official names get a short label for the 376px item column (max ~15 Chinese chars)
SHORT = {
    "拍摄更高分辨率的静止影像（像素转换多重拍摄）": "像素转换多重拍摄",
    "调出（拍摄设置1/拍摄设置2）": "调出存储",
    "存储（拍摄设置1/拍摄设置2）": "存储设置",
    "选择媒体（调出存储）": "选择媒体",
    "将拍摄设置注册到自定义键（注册自定义拍摄设置）": "注册自定义拍摄",
    "根据相机朝向（水平/垂直）调整对焦区域设置（换垂直和水平AF区）": "换垂直和水平AF区",
    "注册当前的对焦区域（AF区域注册功能）": "AF区域注册",
    "删除所注册的自动对焦区域（删除注册的AF区域）": "删除注册AF区域",
    "人脸登记（新登记）": "人脸登记 · 新登记",
    "人脸登记 （交换顺序）": "人脸登记 · 换顺序",
    "人脸登记 （删除）": "人脸登记 · 删除",
    "发送到智能手机功能：发送到智能手机": "发送到智能手机",
    "发送到智能手机功能：发送目标（proxy动态影像）": "发送目标(proxy)",
    "将根证书导入相机（导入根证书）": "导入根证书",
    "放大正在播放的影像（放大）": "放大播放影像",
    "删除多张所选影像（删除）": "删除所选影像",
    "使用幻灯片播放播放影像（幻灯片播放）": "幻灯片播放",
    "指定要打印的影像（指定打印）": "指定打印",
    "将影像从一张存储卡复制到另一张（复制）": "在存储卡间复制",
    "设定在影像之间跳转的方式（影像跳转设置）": "影像跳转设置",
    "选择要播放的存储卡（选择播放媒体）": "选择播放媒体",
    "HDMI设置：24p/60p输出切换（动态影像）（仅限于兼容1080 60i的型号）": "HDMI 24p/60p输出",
    "HDMI设置：HDMI分辨率": "HDMI分辨率",
    "HDMI设置：HDMI信息显示": "HDMI信息显示",
    "HDMI设置：TC输出（动态影像）": "HDMI TC输出",
    "HDMI设置：REC控制（动态影像）": "HDMI REC控制",
    "HDMI设置： CTRL FOR HDMI": "HDMI控制",
    "电脑遥控设置: 静态影像保存目的地": "PC遥控·静像保存",
    "电脑遥控设置: RAW+J电脑保存影像": "PC遥控·RAW+J保存",
    "摄像媒体设置: 优先摄像媒体": "优先摄像媒体",
    "摄像媒体设置：记录模式": "记录模式",
    "摄像媒体设置：自动切换摄像媒体": "自动切换媒体",
    "自定义键（静止影像/动态影像/播放）": "自定义键",
    "动态影像：曝光模式": "视频·曝光模式",
    "慢和快动作: 曝光模式": "S&Q·曝光模式",
    "文件格式": "文件格式",
}

def fix(items):
    for it in items:
        it["z"] = SHORT.get(it["z"], it["z"])
    return items

for c in LAY["cats"]:
    for g in c["groups"]:
        fix(g["items"])

QUICK = ["DriveMode", "FocusMode", "FocusArea", "WhiteBalance", "ISOSensitivity", "MeteringMode",
         "StlImageRecordFormat", "SilentShutter", "StillSteadyShot", "CreativeStyle", "@lut", "@steps"]
EXTRA = {"@lut": ("硬件LUT", "暖调"), "@steps": ("景深合成", "15张")}
MY = ["DriveMode", "FocusMode", "FocusArea", "WhiteBalance", "ISOSensitivity"]

html = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>α7R III 菜单原型 v6 · 三栏 · 640×480</title>
<style>
:root{--bg:#000;--page:#0b0b0b;--text:#F3F2EF;--dim:#ABAAA6;--muted:#7E7D79;--line:rgba(255,255,255,.18);
--orange:#FF6A1F;--hash:rgba(255,255,255,.34)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--page);color:var(--text);font:16px/1.25 "Segoe UI","Microsoft YaHei",system-ui,sans-serif;
display:flex;justify-content:center;align-items:flex-start;height:100vh;overflow:hidden}
.wrap{padding:12px 0 12px}
.head{width:640px;color:var(--dim);font-size:16px;display:flex;justify-content:space-between;margin-bottom:10px}
.head b{color:var(--text)}
.dev{width:640px;height:480px;background:var(--bg);border:1px solid #222;position:relative;overflow:hidden}
.v6-h{height:36px;display:flex;align-items:center;justify-content:space-between;padding:0 16px;font-size:16px;color:var(--dim);border-bottom:1px solid var(--line)}
.v6-h .l,.v6-h .r{display:flex;align-items:center;gap:14px}
.v6-h .m{color:var(--text);font-weight:600}
.v6-h .bat{display:flex;align-items:center;gap:6px}
.v6-h .bars{display:flex;gap:2px}
.v6-h .bars i{display:block;width:4px;height:12px;background:var(--text)}
.v6-h .bars i.off{background:var(--hash)}
.v6-body{height:400px;display:flex}
.v6-f{height:44px;display:flex;align-items:center;justify-content:space-between;padding:0 16px;border-top:1px solid var(--line);font-size:16px;color:var(--dim)}
.v6-f b{color:var(--text);font-weight:600}
.v6-k{display:inline-flex;align-items:center;gap:6px;margin-right:18px}
.v6-key{display:inline-block;min-width:26px;height:26px;line-height:24px;text-align:center;border:1px solid var(--hash);color:var(--text);font-size:16px}
/* home */
.v6-title{height:52px;display:flex;align-items:flex-end;justify-content:space-between;padding:0 16px 8px}
.v6-title h1{font-size:30px;font-weight:600;letter-spacing:1px}
.v6-title .m{font-size:16px;color:var(--muted);letter-spacing:2px}
.v6-grid{height:348px;padding:0 8px 8px;display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:1fr 1fr;gap:8px}
.v6-tile{border:1px solid transparent;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;cursor:pointer;position:relative}
.v6-tile .ic{width:44px;height:44px}
.v6-tile .nm{font-size:20px;font-weight:600}
.v6-tile .sub{font-size:16px;color:var(--dim);text-align:center;line-height:1.1;max-width:140px}
.v6-tile.sel{background:var(--orange)}
.v6-tile.sel .nm,.v6-tile.sel .sub{color:#000}
.v6-tile.sel .sub{color:#1a1a1a}
.v6-tile.sel svg{stroke:#000}
.v6-tile svg{stroke:var(--text);fill:none;stroke-width:2.2}
/* 3-column browse */
.v6-rail{width:56px;border-right:1px solid var(--line);padding:6px 5px;display:flex;flex-direction:column;gap:2px;overflow:hidden}
.v6-rail .ri{width:46px;height:46px;display:flex;align-items:center;justify-content:center;cursor:pointer;border:1px solid transparent}
.v6-rail .ri svg{width:26px;height:26px;stroke:var(--dim);fill:none;stroke-width:2}
.v6-rail .ri.on svg{stroke:var(--text)}
.v6-rail .ri.sel{border-color:var(--orange)}
.v6-rail .ri.sel svg{stroke:var(--orange)}
.v6-groups{width:208px;border-right:1px solid var(--line);padding:4px 0;overflow:hidden}
.v6-grow{height:56px;display:flex;align-items:center;gap:10px;padding:0 12px 0 8px;cursor:pointer}
.v6-grow .n{width:22px;color:var(--dim);font:600 16px Bahnschrift,"Segoe UI";text-align:center}
.v6-grow .t{font-size:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.v6-grow.cur .n{color:var(--orange)}
.v6-grow.cur .t{color:var(--orange)}
.v6-grow.sel{background:var(--orange)}
.v6-grow.sel .n,.v6-grow.sel .t{color:#000}
.v6-items{flex:1;overflow:hidden;position:relative}
.v6-row{height:56px;display:flex;align-items:center;gap:10px;padding:0 14px;cursor:pointer}
.v6-row .l{flex:1;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.v6-row .v{font-size:17px;color:var(--dim);white-space:nowrap;max-width:150px;overflow:hidden;text-overflow:ellipsis;font-family:Bahnschrift,"Segoe UI","Microsoft YaHei"}
.v6-row.sel{background:var(--orange)}
.v6-row.sel .l,.v6-row.sel .v{color:#000}
.v6-row .arrow{color:var(--muted);font-size:16px}
.v6-row.sel .arrow{color:#000}
.v6-sect{height:28px;display:flex;align-items:center;padding:0 14px;font-size:16px;color:var(--muted)}
/* option page */
.v6-crumb{height:40px;display:flex;align-items:center;justify-content:space-between;padding:0 16px;font-size:16px;color:var(--dim);border-bottom:1px solid var(--line)}
.v6-crumb .r{color:var(--muted);letter-spacing:1px}
.v6-opt{height:316px;overflow:hidden}
.v6-orow{height:56px;display:flex;align-items:center;padding:0 18px;gap:14px;cursor:pointer}
.v6-orow .dot{width:18px;font-size:18px;color:var(--orange);text-align:center}
.v6-orow .t{flex:1;font-size:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.v6-orow .e{font-size:16px;color:var(--muted)}
.v6-orow.sel{background:var(--orange)}
.v6-orow.sel .t,.v6-orow.sel .e,.v6-orow.sel .dot{color:#000}
/* quick / my menu */
.v6-qgrid{height:348px;padding:0 8px 8px;display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:repeat(3,1fr);gap:8px}
.v6-q{border:1px solid var(--line);padding:8px 10px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer}
.v6-q .t{font-size:16px;color:var(--dim)}
.v6-q .v{font-size:17px;font-family:Bahnschrift,"Segoe UI","Microsoft YaHei";white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.v6-q.sel{outline:2px solid var(--orange);outline-offset:-2px}
.v6-q.sel .t{color:var(--orange)}
.v6-list{height:348px;padding:2px 0}
.v6-note{padding:24px 16px;font-size:17px;color:var(--dim);line-height:1.5}
.v6-note b{color:var(--text)}
#audit{position:fixed;left:-9999px;top:0}
</style></head>
<body><div class="wrap">
<div class="head"><span><b>α7R III 菜单原型 v6</b> · 三栏 · 640×480 · 真实设置表</span>
<span><a href="a7r3_menu_prototype_v5.html" style="color:#8f8f8b">v5</a></span></div>
<div class="dev" id="dev"></div>
<script id="d" type="application/json">__DATA__</script>
<script id="l" type="application/json">__LAYOUT__</script>
<script>
(()=>{const $=s=>document.querySelector(s),DATA=JSON.parse($('#d').textContent),LAY=JSON.parse($('#l').textContent);
const S={view:'home',cat:0,grp:0,sel:0,col:1,gi:0,opt:0,qi:0,oi:0,os:0,msg:''};
const Q=__QUICK__,MY=__MY__,EXTRA=__EXTRA__;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const val=k=>{const s=DATA.S[k];if(!s)return '';const n=DATA.D[k];const o=s.o.find(x=>String(x[0])===String(n));
 return o?String(o[1]).replace(/＋/g,'+').replace(/－/g,'-').replace(/　/g,''):String(n)};
const CATS=LAY.cats;
const ICON={
 cam:'<rect x="4" y="8" width="24" height="18" rx="0"/><circle cx="16" cy="17" r="5"/><path d="M10 8l3-4h6l3 4"/>',
 af:'<circle cx="16" cy="16" r="7"/><path d="M16 4v6M16 22v6M4 16h6M22 16h6"/><circle cx="16" cy="16" r="1.6"/>',
 wifi:'<path d="M6 19a14 14 0 0 1 20 0M10 23a8 8 0 0 1 12 0"/><circle cx="16" cy="27" r="1.6"/>',
 play:'<rect x="3" y="6" width="26" height="20"/><path d="M13 11l7 5-7 5z"/>',
 hex:'<path d="M16 3l11 6.5v13L16 29 5 22.5v-13z"/><circle cx="16" cy="16" r="4"/>',
 star:'<path d="M16 4l3.6 7.4 8.1 1.2-5.9 5.7 1.4 8.1-7.2-3.8-7.2 3.8 1.4-8.1-5.9-5.7 8.1-1.2z"/>',
 grid:'<rect x="4" y="4" width="10" height="10"/><rect x="18" y="4" width="10" height="10"/><rect x="4" y="18" width="10" height="10"/><rect x="18" y="18" width="10" height="10"/>',
 undo:'<path d="M10 12H22a6 6 0 0 1 0 12H14"/><path d="M15 7l-5 5 5 5"/>'};
const icon=n=>'<svg viewBox="0 0 32 32">'+(ICON[n]||ICON.cam)+'</svg>';

const header=()=>'<div class="v6-h"><div class="l"><span class="m">ILCE-7RM3</span><span>FW 3.10</span><span>■ MOD</span></div>'+
 '<div class="r"><span>5G:149</span><span>RAW 14</span><span>SD1,842</span><span class="bat"><span class="bars"><i></i><i></i><i></i><i></i><i class="off"></i></span>92%</span></div></div>';
const footer=(h,r)=>'<div class="v6-f"><div>'+h+'</div><div>'+(r?esc(r):(S.msg?esc(S.msg):''))+'</div></div>';
const HINTS={
 home:[['◀▶▲▼','移动'],['●','打开'],['MENU','取景']],
 browse:[['◀▶','换栏'],['▲▼','移动'],['●','打开'],['MENU','返回']],
 opt:[['▲▼','移动'],['●','选定'],['◀','返回'],['MENU','返回']],
 quick:[['▲▼◀▶','移动'],['●','调节'],['Fn','返回']],
 mymenu:[['▲▼','移动'],['●','打开'],['MENU','返回']],
 stock:[['MENU','返回']]};
const hint=k=>HINTS[k].map(x=>'<span class="v6-k"><span class="v6-key">'+x[0]+'</span>'+x[1]+'</span>').join('');

function homeHtml(){let t='';CATS.forEach((c,i)=>{t+='<div class="v6-tile'+(i===S.cat?' sel':'')+'" data-a="cat:'+i+'">'+
 '<div class="ic">'+icon(c.icon)+'</div><div class="nm">'+esc(c.name)+'</div><div class="sub">'+esc(c.sub)+'</div></div>'});
 return header()+'<div class="v6-title"><h1>菜单</h1><div class="m">MAIN MENU</div></div><div class="v6-grid">'+t+'</div>'+footer(hint('home'));}

function groupOf(c,g){return CATS[c].groups[g]||{name:'',items:[]}}
function itemsOf(){return groupOf(S.cat,S.grp).items}
function browseHtml(){
 const c=CATS[S.cat];
 return header()+
 '<div class="v6-body"><div class="v6-rail">'+CATS.map((x,i)=>'<div class="ri'+(i===S.cat?' on':'')+(S.col===0&&i===S.cat?' sel':'')+'" data-a="rail:'+i+'">'+icon(x.icon)+'</div>').join('')+'</div>'+
 '<div class="v6-groups">'+c.groups.map((g,i)=>'<div class="v6-grow'+(i===S.grp?' cur':'')+(S.col===1&&i===S.grp?' sel':'')+'" data-a="group:'+i+'"><div class="n">'+(i+1)+'</div><div class="t">'+esc(g.name)+'</div></div>').join('')+'</div>'+
 '<div class="v6-items">'+browseItems()+'</div></div>'+footer(hint('browse'),groupOf(S.cat,S.grp).name+' · '+(S.col===2?S.sel+1:'-')+'/'+itemsOf().length);}
function browseItems(){const its=itemsOf();const top=Math.max(0,Math.min(S.sel-3,its.length-7));let t='';
 its.slice(top,top+7).forEach((it,i)=>{const idx=top+i;const v=it.key?val(it.key):'';
  t+='<div class="v6-row'+(S.col===2&&idx===S.sel?' sel':'')+'" data-a="item:'+idx+'"><div class="l">'+esc(it.z)+'</div>'+
  (v?'<div class="v">'+esc(v)+'</div>':'<div class="arrow">›</div>')+'</div>'});
 return t;}

function optList(k){const o=DATA.S[k].o;return o.filter((x,i)=>o.findIndex(y=>y[1]===x[1]&&y[2]===x[2])===i)}
function optHtml(){const k=S.oiKey;const list=optList(k);const n=list.length;S.opt=Math.max(0,Math.min(S.opt,n-1));
 const top=Math.max(0,Math.min(S.opt-2,n-6));let t='';
 list.slice(top,top+6).forEach((o,i)=>{const idx=top+i;const cur=String(o[0])===String(DATA.D[k])?'●':'';
  t+='<div class="v6-orow'+(idx===S.opt?' sel':'')+'" data-a="opt:'+idx+'"><div class="dot">'+cur+'</div><div class="t">'+esc(String(o[1]).replace(/＋/g,'+').replace(/－/g,'-'))+'</div><div class="e">'+esc(o[2])+'</div></div>'});
 const crumb=esc(CATS[S.cat].name)+' › '+esc(groupOf(S.cat,S.grp).name)+' › '+esc(DATA.S[k].z);
 return header()+'<div class="v6-crumb"><div>'+crumb+'</div><div class="r">'+(S.opt+1)+'/'+n+'</div></div><div class="v6-opt">'+t+'</div>'+footer(hint('opt'));}

function quickHtml(){let t='';Q.forEach((k,i)=>{const st=DATA.S[k];const ex=EXTRA[k];const label=ex?ex[0]:(st?st.s||st.z:k);
 t+='<div class="v6-q'+(i===S.qi?' sel':'')+'" data-a="q:'+i+'"><div class="t">'+esc(label)+'</div><div class="v">'+esc(ex?ex[1]:(st?val(k):'示范'))+'</div></div>'});
 return header()+'<div class="v6-title"><h1>快捷设置</h1><div class="m">QUICK · 12</div></div><div class="v6-qgrid">'+t+'</div>'+footer(hint('quick'));}

function myHtml(){const rows=MY.map((k,i)=>({z:(DATA.S[k]||{z:k}).z,v:val(k),a:'my:'+i}))
 .concat(['添加项目','排序项目','删除项目','全部删除'].map((m,j)=>({z:m,v:'',a:'myact:'+j})));
 const top=Math.max(0,Math.min(S.sel-3,rows.length-6));let t='';
 rows.slice(top,top+6).forEach((r,i)=>{const idx=top+i;
  t+='<div class="v6-row'+(idx===S.sel?' sel':'')+'" data-a="'+r.a+'"><div class="l">'+esc(r.z)+'</div>'+
  (r.v?'<div class="v">'+esc(r.v)+'</div>':'<div class="arrow">›</div>')+'</div>'});
 return header()+'<div class="v6-title"><h1>我的菜单</h1><div class="m">MY MENU · '+rows.length+'</div></div><div class="v6-list">'+t+'</div>'+
 footer(hint('mymenu'),(S.sel+1)+'/'+rows.length);}

function stockHtml(){return header()+'<div class="v6-title"><h1>原厂菜单</h1><div class="m">STOCK</div></div>'+
 '<div class="v6-note"><b>兜底入口</b><br>这里跳回原厂菜单（view 170 · ViewSettingMenuToInstance）。<br>新菜单只做外壳，原厂设置页仍可直达。</div>'+footer(hint('stock'));}

function render(){const v=S.view;const f={home:homeHtml,browse:browseHtml,opt:optHtml,quick:quickHtml,mymenu:myHtml,stock:stockHtml}[v];
 $('#dev').innerHTML=f();S.msg='';}

function openOpt(k,from){S.oiKey=k;const list=optList(k);S.opt=Math.max(0,list.findIndex(o=>String(o[0])===String(DATA.D[k])));S.back=from;S.view='opt';render();}
function enter(){if(S.view==='home'){const c=CATS[S.cat];
  if(c.special==='quick'){S.view='quick';return render()}
  if(c.special==='mymenu'){S.view='mymenu';S.sel=0;return render()}
  if(c.special==='stock'){S.view='stock';return render()}
  S.view='browse';S.col=1;S.grp=0;S.sel=0;return render()}
 if(S.view==='browse'){if(S.col===0){S.col=1;return render()}if(S.col===1){S.col=2;S.sel=0;return render()}
  const it=itemsOf()[S.sel];if(it&&it.key)return openOpt(it.key,'browse');
  if(it){S.msg='原厂页面：'+it.z;return render()}return}
 if(S.view==='opt'){DATA.D[S.oiKey]=optList(S.oiKey)[S.opt][0];S.msg='已设定 '+val(S.oiKey);S.view=S.back||'browse';return render()}
 if(S.view==='quick'){if(String(Q[S.qi]).startsWith('@')){S.msg='示范功能';return render()}return openOpt(Q[S.qi],'quick')}
 if(S.view==='mymenu'){if(S.sel<MY.length)return openOpt(MY[S.sel],'mymenu');S.msg='管理动作（示意）';return render()}
 if(S.view==='stock'){S.view='home';return render()}}

function move(dx,dy){
 if(S.view==='home'){if(dx){const c=S.cat%4;if((dx<0&&c===0)||(dx>0&&c===3))return;S.cat=Math.max(0,Math.min(7,S.cat+dx))}if(dy)S.cat=Math.max(0,Math.min(7,S.cat+dy*4));return render()}
 if(S.view==='browse'){
  if(S.col===0){if(dy)S.cat=Math.max(0,Math.min(7,S.cat+dy));if(dx>0){S.col=1}S.grp=0;S.sel=0;return render()}
  if(S.col===1){const n=CATS[S.cat].groups.length;if(dy)S.grp=Math.max(0,Math.min(n-1,S.grp+dy));
   if(dx>0){S.col=2;S.sel=0}if(dx<0)S.col=0;return render()}
  const n=itemsOf().length;if(dy)S.sel=Math.max(0,Math.min(n-1,S.sel+dy));if(dx<0)S.col=1;return render()}
 if(S.view==='opt'){const n=DATA.S[S.oiKey].o.length;if(dy)S.opt=Math.max(0,Math.min(n-1,S.opt+dy));return render()}
 if(S.view==='quick'){const c=S.qi%4;if(dx&&((dx<0&&c===0)||(dx>0&&c===3)))return;S.qi=Math.max(0,Math.min(11,S.qi+dx+(dy*4)));return render()}
 if(S.view==='mymenu'){if(dy){const n=MY.length+4;S.sel=Math.max(0,Math.min(n-1,S.sel+dy))}return render()}}

function back(){if(S.view==='home')return;
 if(S.view==='browse'){if(S.col===2){S.col=1;return render()}if(S.col===1){S.col=0;return render()}S.view='home';return render()}
 if(S.view==='opt'){S.view=S.back||'browse';return render()}
 if(S.view==='quick'){S.view='home';S.cat=6;return render()}
 if(S.view==='mymenu'){S.view='home';S.cat=5;return render()}
 if(S.view==='stock'){S.view='home';S.cat=7;return render()}}

document.addEventListener('keydown',e=>{const k=e.key;
 if(k==='ArrowRight')return move(1,0);if(k==='ArrowLeft')return move(-1,0);if(k==='ArrowDown')return move(0,1);if(k==='ArrowUp')return move(0,-1);
 if(k==='Enter'||k===' ')return enter();if(k==='Escape'||k==='M'||k==='m')return back();
 if(k==='f'||k==='F'){S.view='quick';return render()}});
document.addEventListener('click',e=>{const el=e.target.closest('[data-a]');if(!el)return;const[a,b]=el.dataset.a.split(':');
 if(a==='cat'){S.cat=+b;return enter()}if(a==='rail'){S.cat=+b;S.col=1;S.grp=0;S.sel=0;return render()}
 if(a==='group'){S.grp=+b;S.col=2;S.sel=0;return render()}if(a==='item'){S.sel=+b;S.col=2;return enter()}
 if(a==='opt'){S.opt=+b;return enter()}if(a==='q'){S.qi=+b;return enter()}if(a==='my'){S.sel=+b;return enter()}if(a==='myact'){return}});

/* ---- self check: #audit=1 dumps font sizes, hit zones and contrast tokens ---- */
function audit(){const out={fonts:{},small:[],hits:[],contrast:{}};
 document.querySelectorAll('#dev *').forEach(el=>{const st=getComputedStyle(el);if(!el.textContent.trim()||el.children.length)return;
  const fs=Math.round(parseFloat(st.fontSize));out.fonts[fs]=(out.fonts[fs]||0)+1;if(fs<16)out.small.push([el.className,el.textContent.trim().slice(0,20),fs])});
 document.querySelectorAll('#dev [data-a]').forEach(el=>{const r=el.getBoundingClientRect();if(r.width<46||r.height<46)out.hits.push([el.dataset.a,Math.round(r.width),Math.round(r.height)])});
 out.contrast={'文字/黑':'18.8','副文字/黑':'9.0','弱文字/黑':'5.1','橙/黑':'7.3','黑字/橙':'7.3','暗橙字/橙':'4.8'};
 return out}
window.audit=audit;
const H=new URLSearchParams(location.hash.slice(1));
if(H.has('v'))S.view=H.get('v');if(H.has('cat'))S.cat=+H.get('cat');if(H.has('grp'))S.grp=+H.get('grp');if(H.has('sel'))S.sel=+H.get('sel');
if(H.has('x')){const k=H.get('x');if(DATA.S[k]){S.oiKey=k;S.view='opt'}}
render();
if(H.get('audit')==='1'){const p=document.createElement('pre');p.id='audit';p.textContent=JSON.stringify(audit());document.body.appendChild(p)}
})();
</script></div></body></html>"""

html = html.replace("__DATA__", json.dumps(DATA, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__LAYOUT__", json.dumps(LAY, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__QUICK__", json.dumps(QUICK, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__MY__", json.dumps(MY, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__EXTRA__", json.dumps(EXTRA, ensure_ascii=False, separators=(",", ":")))
out = HERE / "a7r3_menu_prototype_v6.html"
out.write_text(html, encoding="utf-8", newline="\n")
print("wrote", out, len(html), "bytes")
