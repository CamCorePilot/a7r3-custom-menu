# -*- coding: utf-8 -*-
"""Build a7r3_menu_prototype_v7.html: left rail + quick 12-grid + three-column categories."""
import json
from pathlib import Path

import build_v7_layout  # writes v7_layout.json / v7_ext.json

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "v5_data.json").read_text(encoding="utf-8"))
LAY = json.loads((HERE / "v7_layout.json").read_text(encoding="utf-8"))
EXT = json.loads((HERE / "v7_ext.json").read_text(encoding="utf-8"))

SHORT = {
    "拍摄更高分辨率的静止影像（像素转换多重拍摄）": "像素转换多重拍摄",
    "调出（拍摄设置1/拍摄设置2）": "调出存储", "存储（拍摄设置1/拍摄设置2）": "存储设置",
    "选择媒体（调出存储）": "选择媒体", "将拍摄设置注册到自定义键（注册自定义拍摄设置）": "注册自定义拍摄",
    "根据相机朝向（水平/垂直）调整对焦区域设置（换垂直和水平AF区）": "换垂直和水平AF区",
    "注册当前的对焦区域（AF区域注册功能）": "AF区域注册", "删除所注册的自动对焦区域（删除注册的AF区域）": "删除注册AF区域",
    "人脸登记（新登记）": "人脸登记 · 新登记", "人脸登记 （交换顺序）": "人脸登记 · 换顺序", "人脸登记 （删除）": "人脸登记 · 删除",
    "发送到智能手机功能：发送到智能手机": "发送到智能手机", "发送到智能手机功能：发送目标（proxy动态影像）": "发送目标(proxy)",
    "将根证书导入相机（导入根证书）": "导入根证书", "放大正在播放的影像（放大）": "放大播放影像",
    "删除多张所选影像（删除）": "删除所选影像", "使用幻灯片播放播放影像（幻灯片播放）": "幻灯片播放",
    "指定要打印的影像（指定打印）": "指定打印", "将影像从一张存储卡复制到另一张（复制）": "在存储卡间复制",
    "设定在影像之间跳转的方式（影像跳转设置）": "影像跳转设置", "选择要播放的存储卡（选择播放媒体）": "选择播放媒体",
    "HDMI设置：24p/60p输出切换（动态影像）（仅限于兼容1080 60i的型号）": "HDMI 24p/60p输出",
    "HDMI设置：HDMI分辨率": "HDMI分辨率", "HDMI设置：HDMI信息显示": "HDMI信息显示",
    "HDMI设置：TC输出（动态影像）": "HDMI TC输出", "HDMI设置：REC控制（动态影像）": "HDMI REC控制",
    "HDMI设置： CTRL FOR HDMI": "HDMI控制", "电脑遥控设置: 静态影像保存目的地": "PC遥控·静像保存",
    "电脑遥控设置: RAW+J电脑保存影像": "PC遥控·RAW+J保存", "摄像媒体设置: 优先摄像媒体": "优先摄像媒体",
    "摄像媒体设置：记录模式": "记录模式", "摄像媒体设置：自动切换摄像媒体": "自动切换媒体",
    "自定义键（静止影像/动态影像/播放）": "自定义键", "动态影像：曝光模式": "视频·曝光模式",
    "慢和快动作: 曝光模式": "S&Q·曝光模式",
}
for c in LAY["cats"]:
    for g in c["groups"]:
        for it in g["items"]:
            it["z"] = SHORT.get(it["z"], it["z"])

QUICK = ["DriveMode", "FocusMode", "FocusArea", "WhiteBalance", "ISOSensitivity", "MeteringMode",
         "StlImageRecordFormat", "SilentShutter", "StillSteadyShot", "CreativeStyle", "@lut", "@dof"]
CANDS = ["DriveMode", "FocusMode", "FocusArea", "WhiteBalance", "ISOSensitivity", "MeteringMode",
         "StlImageRecordFormat", "SilentShutter", "StillSteadyShot", "CreativeStyle", "ExposureCompensation",
         "StlImageJPEGQuality", "DRO_Auto_HDR", "@lut", "@dof", "@raw14", "@shutter", "@hud", "@redview",
         "@nobright", "@wifi5", "@touch", "@pinch"]
RAIL = [("快捷", "grid"), ("拍摄", "cam"), ("对焦", "af"), ("连接", "wifi"), ("播放", "play"),
        ("系统", "hex"), ("原厂", "undo")]

html = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>α7R III 菜单原型 v7 · 左轨 + 速调 · 640×480</title>
<style>
:root{--bg:#000;--text:#F3F2EF;--dim:#ABAAA6;--muted:#7E7D79;--line:rgba(255,255,255,.18);--orange:#FF6A1F}
*{box-sizing:border-box;margin:0;padding:0}
body{background:#0b0b0b;color:var(--text);font:16px/1.2 "Segoe UI","Microsoft YaHei",system-ui,sans-serif;
display:flex;justify-content:center;height:100vh;overflow:hidden}
.wrap{padding:12px 0}
.head{width:640px;display:flex;justify-content:space-between;color:var(--dim);font-size:16px;margin-bottom:10px}
.head b{color:var(--text)}
.dev{width:640px;height:480px;background:#000;border:1px solid #222;position:relative}
.h{height:36px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;font-size:16px;color:var(--dim);border-bottom:1px solid var(--line)}
.h .m{color:var(--text);font-weight:600}.h .r{display:flex;gap:14px;align-items:center}
.bars{display:flex;gap:2px}.bars i{width:4px;height:12px;background:var(--text);display:block}.bars i.off{background:rgba(255,255,255,.34)}
.body{height:400px;display:flex}
.f{height:44px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;border-top:1px solid var(--line);font-size:16px;color:var(--dim)}
.k{margin-right:16px}.k b{display:inline-block;min-width:26px;height:26px;line-height:24px;text-align:center;border:1px solid rgba(255,255,255,.34);color:var(--text);font-weight:400;margin-right:6px}
/* rail */
.rail{width:64px;border-right:1px solid var(--line);display:flex;flex-direction:column;padding:8px 0 8px}
.rl{height:48px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;cursor:pointer;position:relative}
.rl svg{width:22px;height:22px;stroke:var(--dim);fill:none;stroke-width:2}
.rl .t{font-size:16px;color:var(--dim);line-height:1}
.rl.on svg{stroke:var(--text)}.rl.on .t{color:var(--text)}
.rl.on:before{content:"";position:absolute;left:0;top:6px;bottom:6px;width:3px;background:var(--orange)}
/* content */
.ct{flex:1;display:flex;flex-direction:column}
.title{height:46px;display:flex;align-items:center;justify-content:space-between;padding:0 12px 0 14px}
.title h1{font-size:24px;font-weight:600}
.title .m{font-size:16px;color:var(--muted);letter-spacing:1px}
.btn{height:46px;min-width:64px;border:1px solid rgba(255,255,255,.34);display:inline-flex;align-items:center;justify-content:center;font-size:16px;cursor:pointer;padding:0 10px}
/* quick grid */
.qgrid{height:294px;display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:repeat(3,1fr);padding:0 8px}
.q{border-right:1px solid var(--line);border-bottom:1px solid var(--line);padding:6px 10px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer;position:relative}
.q:nth-child(4n){border-right:0}
.q .t{font-size:16px;color:var(--dim);line-height:1.1}
.q .v{font-size:20px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.q .x{position:absolute;right:8px;bottom:8px;font-size:16px;color:var(--muted);letter-spacing:1px}
.q.sel{background:var(--orange)}
.q.sel .t,.q.sel .v,.q.sel .x{color:#000}
/* meta + strip */
.strip{height:56px;display:flex;padding:0 8px;gap:0}
.ch{flex:1;display:flex;align-items:center;justify-content:center;border:1px solid rgba(255,255,255,.18);font-size:17px;color:var(--dim);white-space:nowrap;overflow:hidden}
.ch.cur{color:var(--text);border:2px solid #fff}
.ch.act{border:2px solid var(--orange);color:var(--orange)}
/* 3 columns */
.grp{width:200px;border-right:1px solid var(--line);padding:2px 0}
.g{height:56px;display:flex;align-items:center;gap:8px;padding:0 10px 0 8px;cursor:pointer}
.g .n{width:20px;text-align:center;font:600 16px Bahnschrift,"Segoe UI";color:var(--dim)}
.g .t{font-size:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.g.cur .n,.g.cur .t{color:var(--orange)}
.g.sel{background:var(--orange)}.g.sel .n,.g.sel .t{color:#000}
.items{flex:1;overflow:hidden}
.row{height:56px;display:flex;align-items:center;gap:8px;padding:0 12px;cursor:pointer}
.row .l{flex:1;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row .v{font-size:17px;color:var(--dim);max-width:138px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-family:Bahnschrift,"Segoe UI","Microsoft YaHei"}
.row .e{font-size:16px;color:var(--muted)}
.row .a{font-size:16px;color:var(--muted)}
.row.sel{background:var(--orange)}.row.sel .l,.row.sel .v,.row.sel .e,.row.sel .a{color:#000}
.ext{font-size:16px;color:var(--muted);border:1px solid rgba(255,255,255,.34);padding:0 3px;line-height:20px}
.row.sel .ext{color:#000;border-color:#000}
/* option page */
.crumb{height:36px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;font-size:16px;color:var(--dim);border-bottom:1px solid var(--line)}
.crumb .r{color:var(--muted)}
.opt{height:364px;overflow:hidden}
.or{height:56px;display:flex;align-items:center;gap:12px;padding:0 16px;cursor:pointer}
.or .d{width:18px;color:var(--orange);font-size:18px;text-align:center}
.or .t{flex:1;font-size:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.or .e{font-size:16px;color:var(--muted)}
.or.sel{background:var(--orange)}.or.sel .t,.or.sel .e,.or.sel .d{color:#000}
/* my / stock / live */
.rows{height:400px;padding:2px 0}
.note{padding:22px 16px;font-size:17px;color:var(--dim);line-height:1.55}
.note b{color:var(--text)}
.live{height:400px;position:relative;padding:14px 16px}
.live .lv{position:absolute;font-family:Bahnschrift,"Segoe UI";color:#fff}
#audit{position:fixed;left:-9999px;top:0}
</style></head>
<body><div class="wrap">
<div class="head"><span><b>α7R III 菜单原型 v7</b> · 左轨 + 速调 · 640×480 · 真实设置表 + 魔改功能</span>
<span><a href="a7r3_menu_prototype_v6.html" style="color:#8f8f8b">v6</a></span></div>
<div class="dev" id="dev"></div>
<script id="d" type="application/json">__DATA__</script>
<script id="l" type="application/json">__LAYOUT__</script>
<script id="x" type="application/json">__EXT__</script>
<script>
(()=>{const $=s=>document.querySelector(s),DATA=JSON.parse($('#d').textContent),LAY=JSON.parse($('#l').textContent),EXT=JSON.parse($('#x').textContent);
const QUICK=__QUICK__,CANDS=__CANDS__,RAIL=__RAIL__;
const S={view:'quick',rail:0,cat:0,grp:0,sel:0,col:1,qi:0,strip:false,ov:0,optKey:'',back:'quick',cand:0,msg:''};
const extv={};for(const k in EXT)extv[k]=k==='@dof'?3:0;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const isExt=k=>k&&k[0]==='@';
const label=k=>isExt(k)?EXT[k].name:(DATA.S[k]?DATA.S[k].z:k);
const short=k=>isExt(k)?EXT[k].name:(DATA.S[k]?(DATA.S[k].s||DATA.S[k].z):k);
const opts=k=>isExt(k)?EXT[k].opts.map((x,i)=>[i,x,x]):DATA.S[k].o;
const cur=k=>isExt(k)?extv[k]:DATA.D[k];
const val=k=>{const o=opts(k).find(x=>String(x[0])===String(cur(k)));return o?String(o[1]).replace(/＋/g,'+').replace(/－/g,'-'):''};
const setv=(k,i)=>{if(isExt(k))extv[k]=i;else DATA.D[k]=i};
const ICON={cam:'<rect x="4" y="8" width="24" height="18"/><circle cx="16" cy="17" r="5"/><path d="M10 8l3-4h6l3 4"/>',
 af:'<circle cx="16" cy="16" r="7"/><path d="M16 4v6M16 22v6M4 16h6M22 16h6"/><circle cx="16" cy="16" r="1.6"/>',
 wifi:'<path d="M6 19a14 14 0 0 1 20 0M10 23a8 8 0 0 1 12 0"/><circle cx="16" cy="27" r="1.6"/>',
 play:'<rect x="3" y="6" width="26" height="20"/><path d="M13 11l7 5-7 5z"/>',
 hex:'<path d="M16 3l11 6.5v13L16 29 5 22.5v-13z"/><circle cx="16" cy="16" r="4"/>',
 star:'<path d="M16 4l3.6 7.4 8.1 1.2-5.9 5.7 1.4 8.1-7.2-3.8-7.2 3.8 1.4-8.1-5.9-5.7 8.1-1.2z"/>',
 grid:'<rect x="4" y="4" width="10" height="10"/><rect x="18" y="4" width="10" height="10"/><rect x="4" y="18" width="10" height="10"/><rect x="18" y="18" width="10" height="10"/>',
 undo:'<path d="M10 12H22a6 6 0 0 1 0 12H14"/><path d="M15 7l-5 5 5 5"/>'};
const icon=n=>'<svg viewBox="0 0 32 32">'+(ICON[n]||ICON.grid)+'</svg>';

const header=()=>'<div class="h"><div><span class="m">ILCE-7RM3</span> FW 3.10 ■ MOD</div>'+
 '<div class="r"><span>5G:149</span><span>RAW 14</span><span>SD1,842</span><span class="bars"><i></i><i></i><i></i><i></i><i class="off"></i></span>92%</div></div>';
const railHtml=()=>'<div class="rail">'+RAIL.map((r,i)=>'<div class="rl'+(S.rail===i?' on':'')+'" data-a="rail:'+i+'">'+icon(r[1])+'<div class="t">'+r[0]+'</div></div>').join('')+'</div>';
const footer=h=>'<div class="f"><div>'+h+'</div><div>'+esc(S.msg||'')+'</div></div>';
const hint=(pairs)=>pairs.map(p=>'<span class="k"><b>'+p[0]+'</b>'+p[1]+'</span>').join('');
const HINT={
 quick:()=>S.strip?hint([['◀▶','调节'],['●','确认'],['MENU','返回']]):hint([['▲▼◀▶','选格'],['●','调节'],['E','编辑'],['MENU','返回']]),
 browse:()=>hint([['◀▶','换栏'],['▲▼','移动'],['●','打开'],['MENU','返回']]),
 opt:()=>hint([['▲▼','移动'],['●','选定'],['◀','返回']]),
 stock:()=>hint([['MENU','返回']]),
 edit:()=>hint([['▲▼','移动'],['●','替换'],['◀','取消']]),
 live:()=>hint([['MENU','菜单']])};

/* ---------- quick ---------- */
function quickHtml(){const k=QUICK[S.qi];const ob=opts(k);const ci=Math.max(0,ob.findIndex(o=>String(o[0])===String(cur(k))));
 let w=Math.max(0,Math.min(ci-1,ob.length-3));if(ob.length<3)w=0;
 const chunks=ob.slice(w,w+3).map((o,i)=>{const idx=w+i;let cls='ch';if(idx===ci)cls+=' cur';if(S.strip&&idx===ci)cls+=' act';
  return '<div class="'+cls+'" data-a="ch:'+idx+'">'+esc(String(o[1]).replace(/＋/g,'+').replace(/－/g,'-'))+'</div>'}).join('');
 let cells='';QUICK.forEach((q,i)=>{const ex=isExt(q);cells+='<div class="q'+(i===S.qi?' sel':'')+'" data-a="q:'+i+'">'+
  (ex?'<div class="x">EXT</div>':'')+'<div class="t">'+esc(short(q))+'</div><div class="v">'+esc(val(q))+'</div></div>'});
 return header()+'<div class="body">'+railHtml()+'<div class="ct">'+
  '<div class="title"><h1>快捷设置</h1><div class="m">QUICK · 12</div><div class="btn" data-a="edit:0">编辑</div></div>'+
  '<div class="qgrid">'+cells+'</div>'+
  '<div class="strip">'+chunks+'</div></div></div>'+footer(HINT.quick());}

/* ---------- category (3 columns) ---------- */
const catOf=()=>LAY.cats[S.cat];
function browseHtml(){const c=catOf();const g=c.groups[S.grp];const its=g?g.items:[];
 return header()+'<div class="body">'+railHtml()+'<div class="ct"><div class="body" style="height:400px">'+
  '<div class="grp">'+c.groups.map((x,i)=>'<div class="g'+(i===S.grp?' cur':'')+(S.col===1&&i===S.grp?' sel':'')+'" data-a="group:'+i+'"><div class="n">'+(i+1)+'</div><div class="t">'+esc(x.name)+'</div></div>').join('')+'</div>'+
  '<div class="items">'+itemsHtml(its)+'</div></div></div></div>'+footer(HINT.browse());}
function itemsHtml(its){const top=Math.max(0,Math.min(S.sel-3,its.length-7));let t='';
 its.slice(top,top+7).forEach((it,i)=>{const idx=top+i;const v=it.key?val(it.key):'';
  t+='<div class="row'+(S.col===2&&idx===S.sel?' sel':'')+'" data-a="item:'+idx+'"><div class="l">'+esc(it.z)+'</div>'+
  (it.ext?'<div class="ext">EXT</div>':'')+(v?'<div class="v">'+esc(v)+'</div>':'<div class="a">›</div>')+'</div>'});
 return t;}

/* ---------- option page ---------- */
function optList(k){return opts(k).filter((x,i)=>opts(k).findIndex(y=>y[1]===x[1])===i)}
function optHtml(){const k=S.optKey;const list=optList(k);const n=list.length;S.ov=Math.max(0,Math.min(S.ov,n-1));
 const top=Math.max(0,Math.min(S.ov-2,n-6));let t='';
 list.slice(top,top+6).forEach((o,i)=>{const idx=top+i;const c=String(o[0])===String(cur(k))?'●':'';
  t+='<div class="or'+(idx===S.ov?' sel':'')+'" data-a="ov:'+idx+'"><div class="d">'+c+'</div><div class="t">'+esc(String(o[1]).replace(/＋/g,'+').replace(/－/g,'-'))+'</div><div class="e">'+esc(o[2])+'</div></div>'});
 const where=isExt(k)?('新功能 · '+EXT[k].cat+' › '+EXT[k].group):(catOf().name+' › '+catOf().groups[S.grp].name);
 return header()+'<div class="body">'+railHtml()+'<div class="ct"><div class="crumb"><div>'+esc(where)+' › '+esc(label(k))+'</div><div class="r">'+(S.ov+1)+'/'+n+'</div></div>'+
  '<div class="opt">'+t+'</div></div></div>'+footer(HINT.opt());}

/* ---------- my menu / stock / live ---------- */
function stockHtml(){return header()+'<div class="body">'+railHtml()+'<div class="ct"><div class="title"><h1>原厂菜单</h1><div class="m">STOCK</div></div>'+
 '<div class="note"><b>兜底入口</b><br>跳回原厂菜单（view 170 · ViewSettingMenuToInstance）。<br>新菜单只做外壳，原厂设置页仍可直达，每项叶子也可以单独打开原厂页。</div></div></div>'+footer(HINT.stock());}
function liveHtml(){return header()+'<div class="body"><div class="live" style="flex:1">'+
 '<div style="font:600 34px Bahnschrift;position:absolute;left:18px;top:20px">M</div>'+
 '<div style="font:600 34px Bahnschrift;position:absolute;left:18px;top:120px">1/250</div>'+
 '<div style="font:600 34px Bahnschrift;position:absolute;left:160px;top:120px">F5.6</div>'+
 '<div style="font:600 34px Bahnschrift;position:absolute;left:300px;top:120px">ISO AUTO</div>'+
 '<div style="position:absolute;left:18px;bottom:24px;font:16px/1.6 \'Microsoft YaHei\';color:var(--dim)">AF-C · 广域 · AWB · Std.<br></div>'+
 '<div style="position:absolute;right:16px;bottom:24px;font:16px Bahnschrift;color:var(--dim)">3:2 42M RAW&JPEG</div>'+
 '</div></div>'+footer(HINT.live());}
function editHtml(){const top=Math.max(0,Math.min(S.cand-3,CANDS.length-6));let t='';
 CANDS.slice(top,top+6).forEach((k,i)=>{const idx=top+i;const inUse=QUICK.includes(k);
  t+='<div class="row'+(idx===S.cand?' sel':'')+'" data-a="cand:'+idx+'"><div class="l">'+esc(label(k))+'</div>'+
  (isExt(k)?'<div class="ext">EXT</div>':'')+'<div class="v">'+esc(val(k))+'</div>'+(inUse?'<div class="e">已用</div>':'')+'</div>'});
 return header()+'<div class="body">'+railHtml()+'<div class="ct"><div class="title"><h1>编辑快捷格</h1><div class="m">SLOT '+String(S.qi+1).padStart(2,'0')+' · 选择要放入的设置</div></div>'+
 '<div class="rows" style="height:364px">'+t+'</div></div></div>'+footer(HINT.edit());}

function render(){const f={quick:quickHtml,browse:browseHtml,opt:optHtml,stock:stockHtml,edit:editHtml,live:liveHtml}[S.view];
 $('#dev').innerHTML=f();S.msg='';}

/* ---------- actions ---------- */
function railGo(i){S.rail=i;S.strip=false;
 if(i===0){S.view='quick';return render()}
 if(i>=1&&i<=5){S.cat=i-1;S.view='browse';S.grp=0;S.sel=0;S.col=1;return render()}
 S.view='stock';return render()}
function openOpt(k,back){S.optKey=k;S.back=back;const l=optList(k);S.ov=Math.max(0,l.findIndex(o=>String(o[0])===String(cur(k))));S.view='opt';render()}
function applyOpt(){setv(S.optKey,optList(S.optKey)[S.ov][0]);S.msg='已设定 '+val(S.optKey);S.view=S.back;render()}
function enter(){
 if(S.view==='quick'){
  if(S.strip){setv(QUICK[S.qi],optList(QUICK[S.qi])[Math.min(S.ov,optList(QUICK[S.qi]).length-1)][0]);S.strip=false;S.msg='已设定 '+val(QUICK[S.qi]);return render()}
  S.strip=true;const l=optList(QUICK[S.qi]);S.ov=Math.max(0,l.findIndex(o=>String(o[0])===String(cur(QUICK[S.qi]))));return render()}
 if(S.view==='browse'){if(S.col===1){S.col=2;S.sel=0;return render()}
  const it=catOf().groups[S.grp].items[S.sel];if(it.key)return openOpt(it.key,'browse');S.msg='原厂页面：'+it.z;return render()}
 if(S.view==='opt')return applyOpt();
 if(S.view==='stock'){S.view='quick';S.rail=0;return render()}
 if(S.view==='edit'){QUICK[S.qi]=CANDS[S.cand];S.msg='已替换';S.view='quick';return render()}
}
function move(dx,dy){
 if(S.view==='quick'){if(S.strip){if(dx){const l=optList(QUICK[S.qi]);S.ov=Math.max(0,Math.min(l.length-1,S.ov+dx));setv(QUICK[S.qi],l[S.ov][0]);render()}return}
  if(dx){const c=S.qi%4;if(!((dx<0&&c===0)||(dx>0&&c===3)))S.qi+=dx}
  if(dy)S.qi=Math.max(0,Math.min(11,S.qi+dy*4));return render()}
 if(S.view==='browse'){
  if(S.col===0){if(dy)S.rail=Math.max(1,Math.min(5,S.rail+dy)),S.cat=S.rail-1,S.grp=0,S.sel=0;if(dx>0){S.col=1;S.grp=0;S.sel=0}return render()}
  if(S.col===1){const n=catOf().groups.length;if(dy)S.grp=Math.max(0,Math.min(n-1,S.grp+dy));if(dx>0){S.col=2;S.sel=0}if(dx<0){S.col=0}return render()}
  const n=catOf().groups[S.grp].items.length;if(dy)S.sel=Math.max(0,Math.min(n-1,S.sel+dy));if(dx<0)S.col=1;return render()}
 if(S.view==='opt'){const n=optList(S.optKey).length;if(dy)S.ov=Math.max(0,Math.min(n-1,S.ov+dy));return render()}
 if(S.view==='edit'){if(dy)S.cand=Math.max(0,Math.min(CANDS.length-1,S.cand+dy));return render()}}
function back(){
 if(S.view==='opt'){S.view=S.back;return render()}
 if(S.view==='edit'){S.view='quick';return render()}
 if(S.view==='quick'){S.strip=false;S.view='live';S.rail=-1;return render()}
 if(S.view==='browse'){if(S.col===2){S.col=1;return render()}if(S.col===1){S.col=0;return render()}S.view='quick';S.rail=0;return render()}
 if(S.view==='stock'){S.view='quick';S.rail=0;return render()} if(S.view==='live'){S.view='quick';S.rail=0;return render()}}
document.addEventListener('keydown',e=>{const k=e.key;
 if(k==='ArrowRight')return move(1,0);if(k==='ArrowLeft')return move(-1,0);if(k==='ArrowDown')return move(0,1);if(k==='ArrowUp')return move(0,-1);
 if(k==='Enter'||k===' ')return enter();if(k==='Escape'||k==='m'||k==='M')return back();
 if((k==='e'||k==='E')&&S.view==='quick'){S.view='edit';S.cand=0;return render()}});
document.addEventListener('click',e=>{const el=e.target.closest('[data-a]');if(!el)return;const[a,b]=el.dataset.a.split(':');
 if(a==='rail')return railGo(+b);if(a==='q'){S.qi=+b;S.strip=false;return render()}
 if(a==='ch'){if(S.strip){const l=optList(QUICK[S.qi]);S.ov=+b;setv(QUICK[S.qi],l[+b][0]);render()}return}
 if(a==='edit'){S.view='edit';S.cand=0;return render()}
 if(a==='group'){S.grp=+b;S.col=2;S.sel=0;return render()}
 if(a==='item'){S.sel=+b;S.col=2;return enter()}
 if(a==='ov'){S.ov=+b;return applyOpt()}
 if(a==='cand'){S.cand=+b;return enter()}});

/* self check */
function audit(){const out={fonts:{},small:[],hits:[]};
 document.querySelectorAll('#dev *').forEach(el=>{const st=getComputedStyle(el);if(!el.textContent.trim()||el.children.length)return;
  const fs=Math.round(parseFloat(st.fontSize));out.fonts[fs]=(out.fonts[fs]||0)+1;if(fs<16)out.small.push([el.className,el.textContent.trim().slice(0,16),fs])});
 document.querySelectorAll('#dev [data-a]').forEach(el=>{const r=el.getBoundingClientRect();if(r.width<46||r.height<46)out.hits.push([el.dataset.a,Math.round(r.width),Math.round(r.height)])});
 return out}
window.audit=audit;
const H=new URLSearchParams(location.hash.slice(1));
if(H.has('v'))S.view=H.get('v');if(H.has('cat')){S.cat=+H.get('cat');S.rail=S.cat+1}
if(H.has('grp'))S.grp=+H.get('grp');if(H.has('sel')){S.sel=+H.get('sel');S.col=2}
if(H.has('qi'))S.qi=+H.get('qi');if(H.has('x')){const k=H.get('x');if(EXT[k]||DATA.S[k]){S.optKey=k;S.view='opt'}}
render();
if(H.get('audit')==='1'){const p=document.createElement('pre');p.id='audit';p.textContent=JSON.stringify(audit());document.body.appendChild(p)}
})();
</script></div></body></html>"""

html = html.replace("__DATA__", json.dumps(DATA, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__LAYOUT__", json.dumps(LAY, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__EXT__", json.dumps(EXT, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__QUICK__", json.dumps(QUICK, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__CANDS__", json.dumps(CANDS, ensure_ascii=False, separators=(",", ":")))
html = html.replace("__RAIL__", json.dumps(RAIL, ensure_ascii=False, separators=(",", ":")))
out = HERE / "a7r3_menu_prototype_v7.html"
out.write_text(html, encoding="utf-8", newline="\n")
print("wrote", out, len(html), "bytes")
