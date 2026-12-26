# OVERNIGHT_PROGRESS (Basalt 婢舵粓妫块懛顏冨瘜閹恒劏绻?

- 閹恒儲澧滈弮鍫曟？: 2026-12-18T03:14Z (閹搭亝顒?13:13:39 閺堫剙婀?
- 閻滎垰顣ㄩ弽绋款嚠: 閺?QEMU 閸︺劏绐? watch.py 閻╂垼顫嬫潻娑氣柤濮濓絽鐖? fx205/206 閸у洤鍑?rc=0 闁偓閸戞亽鈧?
## 濮濄儵顎? 閺嶇顕紒鎾寸亯 (閺囧瓨顒?
- review_20261216/dmf5.sh 缁?鐞涘瞼鈥樼拋銈呮儓 --define DB_MF_VAL=4 (mfread 濞夈劌鍙嗛崷銊ь儑7鐞?閵嗕窘K
- review_20261216/mf_check.sh 缁?鐞涘瞼宸?DB_MF_VAL=4 (mfread 閺?閵嗗倸绶熼弨鐟扮杽妤犲苯澹囬張? 閸忓牆顦禒濮愨偓?- 閻喎鐤勫Ο鈥虫健閸濆牆绗?(INSTALLED.txt /lib/liba7r_menu_product_v21.so):
  - inputs-fxdmf14: f76ac7f803903d89... (DB_MF_VAL=4 閺嬪嫬缂?
  - inputs-feaudit16: b5127218b5e49201... (閸╄櫣鍤?
  - 閸忔湹缍戝Ο鈥虫健娑撱倛鈧懎鎼辩敮灞肩閼锋番鈧?- 閺冦儱绻旈弽鍥╊劮: r5-dmf/r4-mf2 閺嬪嫬缂?.so 閸愬懎鎯?dofam/dofb1/dofe1/dofsv/mfread 鐎涙顑佹稉灞傗偓?
## P1 閸掋倕鐣?(fx205/206)
- fx205/206 娴犮儵绮拋?inputs-feaudit16 閸氼垰濮?(qoder_focus.sh 缂傝櫣娓?, 閺堫亣顔?FX_INPUTS=inputs-fxdmf14閵?- 鐠囦焦宓? serial.log 閺?dofsv/dofam/dofk/dofsh; boot10.py 缁?dofam 420s 鐡掑懏妞? near pressed 閹垫挸宓冩稉鐑樻￥閺夆€叉 (閼存碍婀扮紓娲, 鐠囶垰顕?閵?- spc 绾喗婀侀幎鏇⑩偓?(fx206 閻?3000ms 娣囨繃瀵旈悧?, 娴ｅ棛濮搁幀浣规簚閺堫亜绔烽梼? 閺?dofk; 14 濞?repress 閺堢喖妫?EX 鐠佲剝鏆熼棃娆愵剾 (fx205 閹?260519, fx206 閹?416240)閵?- 鐎靛湱鍙? fx199/fx200 閻?fxdmf14, dofam 00000004, dofk 1c00000a 閸戣櫣骞? repress 閺?EX 闁帒顤冮妴?- dofe1/2 瑜版帡娴傛稉?keyline 鏉烆喛顕楅幎鏍уЗ, 娑?fx199 閸氬本褰冩禒?(t371)閵?- 缂佹捁顔? 娑撳秷鍏橀幑顔筋劃鐠併倕鐣惧鍫曟毐閹稿鏁張澶嬫櫏; fx205/206 閺嶇懓娲滈弰顖濈翻閸忋儵娉﹂柨娆掝嚖, 闂堢偞瀵滈柨顔芥鎼村繈鈧?
## 娑撳绔寸€圭偤鐛?- fx207: FX_INPUTS=inputs-fxdmf14 + boot10.py + watch32.so 婢跺秶骞?fx199, 妤犲矁鐦?dofam=4/dofk/閸ョ偟鈻煎銉ㄧ箻, 娑?P4-6 闁插洭娉?DOF_RETURN_ERROR 閺佺増宓侀妴?- 娣?mf_check.sh 鐎圭偤鐛欓崜顖涙拱 (婢跺洣鍞ら崥搴″ DB_MF_VAL=4)閵?
## 濮ｅ繗鐤嗙拋鏉跨秿
| 鏉?| 閺冨爼妫?UTC) | 鐎圭偤鐛?| 缂佹挻鐏?|
|---|---|---|---|
| 0 | 03:14-03:40 | 娴溿倖甯撮弽绋款嚠 + P1 閸掋倕鐣?| 鐎瑰本鍨?|
## 鏉? (03:14-03:30Z)
- P2/P3/P7 娑撳鍞ら弬鍥ㄣ€傚鎻掑晸: REAL_VS_QEMU.md, FOCUS_DRIVER_REPORT.md, DOF_PRECISION_PLAN.md (閸?~/a7r3proj/)閵?- 閺囧瓨顒? 0x2286=閸椾礁鍙氭潻娑樺煑=8838, 闂?2286ms; 娑?rel1->press2=2201ms 娑撳秴鎯㈤崥? 娑?focus-inh c06a_inferred=0x2286 閸氬本绨?閹恒劍鏌囩€涙顔?閵?- fx207 閸掋倕鐣鹃崑婊勭哺: run.out/serial.log 閼?03:17:00 闂嗚泛鍟撻崗? 閸?guest 2.57s lenslog 闂冭埖顔? 20s 婢跺秵鐓￠弮鐘差杻闂€? kill -9 633/502/503 (SIGTERM 閺冪姵鏅?, 绾喛顓?CLEAN閵?- fx208 娴犮儱鎮撻柊宥囩枂闁插秴鎯?(fxdmf14 + watch32.so + RM3_R8B), 03:23Z 閸氼垰濮╅妴?- 瀵板懎濮? fx208 缂佹挻鐏?-> P4-6 NEAR/FAR 妞瑰崬濮╂宀冪槈 (閸?/閸? -> 閸?/閸?0) -> DOF_RETURN_ERROR.csv -> P8 娑擃厽鏋冩禍銈嗗复閵?
| 1 | 03:23- | fx208 (fxdmf14+watch32) 婢跺秶骞?| fxdmf14 | watch32 | 鏉╂劘顢戞稉?| fx207 閸嬫粍绮搁崚銈嗩劥閸氬骸鎮撻柊宥囩枂闁插秴鎯?|

## 鏉? (03:23-03:45Z) fx208/fx209
- fx208 (閸?s鐏忓墽鐡?: 鐠ф澘鍩?dofrt/dofsh/dofk 瀵邦亞骞? 閺?doffa/dofrb/dofend; 娑?fx203 娴滃娆㈢槐銏犵穿閸戠姳绠柅鎰鐎电懓绨?(#82-#104), 娴犲懐宸?dofam 鐞涘被鈧?- boot10.py 鐎圭偤鐛欓崜顖涙拱: 婢跺洣鍞?boot10.py.bak-fx208, 鐏?sleep 4->15閵?- fx209 (15s鐏忓墽鐡?: doffa 閸戣櫣骞?t33.872 #114 (娑?fx199 t33.069 閸氬本膩瀵?, 娑斿鎮楁禒宥嗘￥ dofrb/dofend, 鎼村繐鍨顫艾 leg2 瀵偓婵鈧?- 閸忔娊鏁崣鎴犲箛: fx-src product.c:370 dofam 閹垫挸宓?(DB_MF_VAL,mfq,db_saved)=(4,4,1) 娑?fx199 閸氳鎮? /mnt/c src 閸欐ü缍嬮幍鎾冲祪 (0,0,0) 闂堢偛鐤勯梽鍛€鐑樼爱閵?- 缂傚搫銇戦弽鍥╊劮濡€崇础: dofgo/dofsv/dofb1/dofrb 閸︺劍澧嶉張?run 閸у洦婀拃?serial.log (dofrt/doffa/dofam 閸?, 閻ゆ垳瑕嗛崣锝勬丢鐞涘本鍨ㄩ弮璺虹碍; dofrb 閻?mp_trace 闂?_f閵?- guest:real 閺冨爼鎸撳В?~0.19 (5.3x); dofrt->doffa 閼佃儻鈧妞?guest 6.5s閵?- 閸愬啿鐣? fx210 鐏忓墽鐡?260s 鐏忔繆鐦幑鏇″箯鐎瑰本鏆ｉ崶鐐碘柤 (dofrb x2 + dofend why=0)閵?
| 2 | 03:23-03:45 | fx208+fx209 (鐏忓墽鐡?s/15s) | fxdmf14 | watch32 | partial-repro | dofk/dofsh/dofrt 婢跺秶骞? fx209 瀵?doffa; 閺?dofrb/dofend, 鐏忓墽鐡戞稉宥堝喕 |

## 鏉? (03:45-04:00Z) fx210 鐎瑰本鏆ｉ崶鐐碘柤!
- boot10 鐏忓墽鐡?15->260s (鐎圭偤鐛欓崜顖涙拱)閵?- fx210 閹规洝骞忕€瑰本鏆?bracket: 5鐢?(dofsh #82/22.8/27.3/37.97/42.31, db_total=5), dofrt t27.43 (leg1閸ョ偟鈻?db_back=2), doffa t33.93 (leg2 FAR 2鐢?, dofrn t42.41 (leg3閸ョ偟鈻?, dofend t48.55 why=0 rem=0 total=5 缂佹挻娼崷銊よ厬韫?閵?- guest閺冨爼妫块懙鎸庢闂€? NEAR閸樿崵鈻?2鐢?濮濄儴绻? 9.11s; FAR閸ョ偟鈻?6.50s; FAR閸樿崵鈻?8.48s; NEAR閸ョ偟鈻?6.14s閵嗗倸娲栫粙瀣焊瀹?|6.50-6.14|=0.36s閵?- dofrb/dofgo/dofsv/dofb1/dofa 娴犲秵妫?serial 鐞?(mp_trace/mp_trace_f 闁劌鍨庨弽鍥╊劮娑撱垹銇戝Ο鈥崇础娑撳秴褰?, 娴ｅ棛濮搁幀浣规簚鐎瑰本鏆ｇ挧鏉跨暚閵?- DOF_RETURN_ERROR.csv 妫ｆ牞顢戦弫鐗堝祦鐏忚京鍗?(k=2)閵?
| 3 | 03:45-04:00 | fx210 鐏忓墽鐡?60s | fxdmf14 | watch32 | FULL-ROUNDTRIP | 5鐢?4閼?dofend why=0, 閸ョ偟鈻奸崑蹇撴▕0.36s |

## 鏉? (03:45-04:02Z) fx211 婢跺秶骞囬幋鎰
- fx211 (k=2, 鐏忓墽鐡?60s) 鐎瑰本鏆ｉ崶鐐碘柤缁?濞嗏€愁槻閻? dofsf #80/18.305(1,4,1), #90/22.746(2,3), #98/27.184(3,2), dofrt #99/27.284, doffa #108/33.592, #116/37.734(4,1,2), #124/42.138(5,0,2), dofrn #125/42.238, dofend #140/48.419 why=0 rem=0 total=5.
- 閼垫寧妞傞梹?guest): NEAR閸?8.88 / FAR閸?6.31 / FAR閸?8.65 / NEAR閸?6.18; 閸ョ偟鈻奸崑蹇撴▕ 0.127s (fx210 0.36s).
- 鐢囨？闂?4.441/4.438/10.550/4.404 vs fx210 4.510/4.492/10.646/4.339 -> k=2 鐎瑰本鏆ｉ崶鐐碘柤 2/2 閸欘垰顦查悳?
- DOF_RETURN_ERROR.csv 瀹告彃缂? 閸愭瑥鍙?fx210/fx211 娑撱倛顢?(k=2).
- 妫板嫬顦?P4-6 k=3: boot10_k3.py (閼挎粌宕熸惔蹇撳灙閺堫偄濮炴稉鈧稉?down, 婢跺洣鍞?boot10.py.bak-k3) + fx212.sh.

| 4 | 03:45-04:02 | fx211 鐏忓墽鐡?60s 婢跺秶骞?| fxdmf14 | watch32 | FULL-ROUNDTRIP-REPRO | dofrt/doffa/dofrn/dofend 閸忋劌顦查悳? 閸ョ偟鈻奸崑蹇撴▕0.127s |

## 鏉? (03:57-04:10Z) fx212 k=3 妫ｆ牗顐奸幋鎰
- boot10_k3.py (閼挎粌宕熼張顐㈠ 1 down) 閻㈢喐鏅? db_total=7, dofsf 1..7, dofrt t31.957(db_back=3), doffa t41.440, dofrn t54.193, dofend t63.311 why=0 rem=0 total=7閵?- 閼垫寧妞傞梹?guest): NEAR閸?13.16 / FAR閸?9.48 / FAR閸?12.75 / NEAR閸?9.12; 閸ョ偟鈻奸崑蹇撴▕ 0.365s (娑?k=2 閻?0.127-0.36 閸氬矂鍣虹痪?閵?- 鐢囨？闂?4.306/4.505/4.344/13.729(鐠恒劌娲栫粙瀣悪)/4.265/4.251閵?- k=10 鐏忓墽鐡戠拠鍕強: 閹?k=2/3 婢舵牗甯?guest 缂佸牏鍋?~168s 閳?鐏忓墽鐡戦棁鈧?~520s, boot10_k10.py 鐏忓墽鐡戝鍙夋暭 700s閵?- fx213 (k=5) / fx214 (k=10) 閼存碍婀扮亸杈╁崕閵?
| 5 | 03:57-04:10 | fx212 k=3 | fxdmf14 | watch32 | FULL-ROUNDTRIP-k3 | 7鐢?dofend why=0; 閸嬪繐妯?.365s; k=3 妫ｆ牗顐奸幋鎰 |

## 鏉? (04:09-04:21Z) fx213 k=5 妫ｆ牗顐奸幋鎰
- db_total=11, dofsf 1..11 (19.039..77.752), dofrt t41.403(db_back=5), doffa t56.893, dofrn t77.864, dofend t92.933 why=0 rem=0 total=11閵?- 閼垫寧妞傞梹?guest): NEAR閸?22.27 / FAR閸?15.49 / FAR閸?20.97 / NEAR閸?15.07; 閸ョ偟鈻奸崑蹇撴▕ 0.421s閵?- 閸ョ偟鈻奸崑蹇撴▕闂?k 婢х偛銇? k=2 0.127/0.36, k=3 0.365, k=5 0.421 (guest 缁?閵?- 鐢囨？闂呮柧绮?~4.3-4.5s, 閸ョ偟鈻奸懙鍧楁 k 缁炬寧鈧冾杻闂€瑁も偓?
| 6 | 04:09-04:21 | fx213 k=5 | fxdmf14 | watch32 | FULL-ROUNDTRIP-k5 | 11鐢?dofend why=0; 閸嬪繐妯?.421s |

## 鏉? (04:20-04:36Z) fx214 k=10 妫ｆ牗顐奸幋鎰
- 鐏忓墽鐡?700s (boot10_k10) 鐡掑啿顧? db_total=21, dofsf 1..21 (19.472..134.698), dofrt t62.669(db_back=10), doffa t92.896, dofrn t134.822, dofend t164.990 why=0 rem=0 total=21閵?- 閼垫寧妞傞梹?guest): NEAR閸?43.10 / FAR閸?30.23 / FAR閸?41.93 / NEAR閸?30.17; 閸ョ偟鈻奸崑蹇撴▕ 0.059s (閸ユ稐閲?k 娑擃厽娓剁亸?閵?- 閸ョ偟鈻奸懙鎸庢闂€鑳箮娴艰偐鍤庨幀褌绨?k: FAR閸?k=2/3/5/10 -> 6.3-6.5 / 9.48 / 15.49 / 30.23閵?- 娑擃參鈧?guest 閺勫孩妯夐崣妯诲弮 (run.out 15s 娴犲懎顤?90B, 21鐢嗙鏉?, 娴?dofend 娴犲秵宕熼懢鏋偓?- P4-6 閸?/閸?/閸?/閸?0 閸忋劑鍎存＃鏍偧閹存劕濮涢妴鍌濐吀閸? k=3/5/10 閸氬嫯藟缁?濞嗏€愁槻閻?(fx215/216/217)閵?
| 7 | 04:20-04:36 | fx214 k=10 鐏忓墽鐡?00s | fxdmf14 | watch32 | FULL-ROUNDTRIP-k10 | 21鐢?dofend why=0; 閸嬪繐妯?.059s |

## 鏉? (04:35-04:44Z) fx215 k=3 婢跺秶骞?- dofrt 31.834 / doffa 41.254 / dofrn 54.075 / dofend 63.268 why=0 total=7; 閸嬪繐妯?0.227s (fx212 0.365)閵?- k=3 闁插秴顦查幀? 鐢勬闂傛潙妯?<=0.15s, 閼垫寧妞傞梹鍨▕ <=0.13s閵?
| 8 | 04:35-04:44 | fx215 k=3 婢跺秶骞?| fxdmf14 | watch32 | FULL-ROUNDTRIP-k3-REPRO | 閸嬪繐妯?.227s |

## 杞? (04:44-04:52Z) fx216 k=5 澶嶇幇鎴愬姛
- fx216 (k=5, 灏剧瓑700s) 瀹屾暣鍥炵▼: dofsf 1..11 (19.352..78.793), dofrt t41.415, doffa t57.238, dofrn t78.908, dofend t94.447 why=0 rem=0 total=11銆?- 鑵挎椂闀?guest): NEAR鍘?21.96 / FAR鍥?15.82 / FAR鍘?21.67 / NEAR鍥?15.54; 鍥炵▼鍋忓樊 |15.82-15.54|=0.284s銆?- 涓?fx213 閫愬抚宸?<=0.75s -> k=5 瀹屾暣鍥炵▼ 2/2 鍙鐜般€?- DOF_RETURN_ERROR.csv / OVERNIGHT_EXPERIMENTS.csv 宸插綍杞?銆?- 涓嬩竴姝? fx217 (k=10 澶嶈窇), 楠岃瘉 k=10 閲嶅鎬у悗鏀跺熬銆?
| 9 | 04:44-04:52 | fx216 k=5澶嶇幇 | fxdmf14 | watch32 | FULL-ROUNDTRIP-k5-REPRO | 鍋忓樊0.284s |

## 轮10 (04:56-05:05Z) fx217 k=10 复现成功 — P4-6 全部完成
- fx217 (k=10, 尾等700s) 完整回程: dofsf 1..21 (19.378..134.630), dofrt t62.536, doffa t92.999, dofrn t134.728, dofend t164.899 why=0 rem=0 total=21。
- 腿时长(guest): NEAR去 43.03 / FAR回 30.46 / FAR去 41.73 / NEAR回 30.17; 回程偏差 0.29s (fx214 为 0.059)。
- 与 fx214 逐帧差 <=0.1s -> k=10 完整回程 2/2 可复现。
- P4-6 结论: k=2/3/5/10 各 2 次完整回程全部成功 (8/8), 回程偏差 0.059-0.421s; 帧间隔恒 ~4.2-4.5s; 回程腿时长 ≈ 3.05×k。DOF_RETURN_ERROR.csv 共 8 行数据。
- 收尾: 更新 HANDOFF_BASALT_OVERNIGHT.md 全部表格与结论, 等 fx217 QEMU 自然退出后确认 CLEAN。

| 10 | 04:56-05:05 | fx217 k=10复现 | fxdmf14 | watch32 | FULL-ROUNDTRIP-k10-REPRO | 偏差0.29s; P4-6 收官 8/8 |
