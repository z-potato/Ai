# 网页协作契约
目标：中文旅行杂志风格静态网页，三套佛山出发2026年12月自驾露营备选。主助手提供已验收真实data.js和本地实景图片，你只写指定代码模块。全部纯HTML/CSS/JS，无第三方库/CDN/后端，无密钥。window.TRIPS由data.js设置，放在app.js之前。外部来源用真实数据内链接，不能编造文旅事实。

HTML的固定DOM：#cards（三张路线选择卡）；#tabs（3个button[data-trip=id]可由JS渲染）；#detail（当前攻略）；#checklist（准备清单）；#lightbox（dialog）、#lightbox-image(img)、#lightbox-caption、#lightbox-source(a)、#lightbox-close(button)；#print(button，打印当前攻略)；#copy(button，复制当前线路摘要)；#feedback(role=status)。Hero使用本地assets/yingxi-wide.webp（主助手准备），大标题“十二月，往山海去”，辅助文字“从佛山出发 · 三种自驾与露营计划”。轻提示：资料核对2026-11-22；单程500公里口径；2成人1车；里程/预算规划估算，日期营位尚待确认。正文至少16px，标签14px，色调松林绿/深蓝/白，留白、清晰层级、照片主导，不做营销口吻，不保证晴天星空。

数据模式：window.TRIPS=[{id:'yingde'|'zhaoqing'|'huidong',name:'英西峰林',region:'清远·英德',tag:'峰林慢游',days:'3天2夜',dates:'12月1—3日（周二—周四）',alternate:'12月7—9日（周一—周三）',budget:[1450,2450],drive:'约230—300公里 / 3.5—4.5小时',total:'全程约600—750公里（含当地游览）',intro:'...',audience:'...',stops:['佛山','黄花镇','竹林奇境','佛山'],camp:{name:'...',evidence:'...',confirm:'...',fallback:'...'},photos:[{src:'assets/x.webp',title:'...',caption:'...',source:'https://real-source',credit:'来源名，年份',alt:'真实画面描述'}],schedule:[{day:'DAY 1',title:'抵达黄花镇',sleep:'营地，第1晚',items:['上午...','下午...']}],costs:[{label:'燃油',min:360,max:450},...],sources:[{label:'...',url:'https://...'}]}]

每个地点3—4张不同照片；照片只表示对应地点历史风貌，不证明当前营业或日期天气/设备。页面图片caption须有这一边界，来源可点击。优先展示路线风景，不能把别的露营地当所选营地。卡片点击、tab点击切换整份方案。#detail里显示当前路线日期/路程/总里程/适合谁、图片画廊、3日或2日timeline、路线stops线性示意（非地图，不能假装导航实测）、营地证据与核验/退路、预算分项及总额、真实来源链接。图片button[data-photo=index]打开原生dialog大图，点击关闭按钮、背景或Escape退出，焦点可回到触发者。

准备清单6项：核对实际起点和营地定位/导航；书面确认自带帐篷过夜及两人总价；确认热水卫浴夜间值守及停车；查冷空气大风降雨森林火险；检查睡袋舒适温标和防风防潮装备；确认退改及酒店退路（肇庆另查载车渡运末班）。勾选用localStorage，异常不得阻断页面。打印当前路线；复制摘要用navigator.clipboard失败时给可选中文本反馈；不能虚报复制成功。

共通文案：燃油按8L/100km、7.5元/L即0.6元/km假设，非当日油价；营位酒店为准备金额度非报价，改酒店须重算。临行3—5天及前晚查天气；12月广东森林特别防护期，默认外食无明火，帐篷内不用燃气/炭火取暖。历史实景照片非12月实时画面；肇庆/惠东分销页面仅索引可查且直开404，不能当当前过夜许可或库存。

模块输出需完整合法JSON五字段，代码放artifacts[0].content，其他数组可空。控制在2048输出tokens之内，代码尽量紧凑，不重复契约、不要解释、自测或自称已保存。主助手会负责保存、运行、浏览器验收并补齐细节。
