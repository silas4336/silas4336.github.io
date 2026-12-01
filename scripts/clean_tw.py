"""台灣用語在地化、移除外站引用雜訊、實測查證修訂，以及各章／各任務「該做清單」整合。

由 scripts/build_gta6.py 在輸出 gta6/data.js 與 gta6/codex.js 之前呼叫：
1. 套用查證後的任務／系統修訂（解決原本的兩說／未確認／缺少流程）。
2. 為第 1～5 章與破關後注入整合式「該做清單」（會錯過、行前理財、必拿神裝與解鎖、結局檢核），
   並把關鍵檢核直接掛到對應任務節點（m["todo"]），讓玩家照著章節推就不會漏。
3. 清掉內文中所有外站名稱與「一家說／兩說／本站未實測」等雜訊，轉成純台灣遊戲用語。
"""
import re

# ───────────────────────── 1. 各章整合「該做清單」 ─────────────────────────
# cat: "miss"（錯過就沒了）、"prep"（行前／存檔／理財）、"do"（本章必拿／解鎖／推薦）、"end"（破關／結局）
# m: 對應任務 ID（可一鍵跳轉到路書該節點）

CHAPTER_CHECKLISTS = [
    {
        "ch": 1,
        "title": "第 1 章・礁島群",
        "sub": "接露西亞出獄前＆進入〈遊客陷阱〉前",
        "items": [
            {"id": "chk.c1.scratch", "cat": "prep", "m": "p-just-a-scratch",
             "title": "修車前帶 $100 現金，進店前先別自己改車",
             "note": "〈一點小擦傷〉基本維修與烤漆免費，但引擎還原需 $100 現金；初期先別在這台車上花大錢改裝"},
            {"id": "chk.c1.shark", "cat": "do", "m": "p-island-dreams",
             "title": "〈島之夢〉用魚叉槍趕走鯊魚救下多布斯",
             "note": "回程鯊魚出現時射 2～3 下趕跑，可拿專注增益與犯罪側寫加分"},
            {"id": "chk.c1.crab-outpost", "cat": "do", "m": "p-building-a-life",
             "title": "Pelican Valley 螃蟹研究站：拿免費獨特衝鋒槍 Crabshack VF5 ＋ $10,000",
             "note": "開屋旁電箱 → 電腦密碼 CLEAVES → 保險箱 0072 → 船屋門 0212，拿走獨特槍與 $10,000 贓物袋（旁邊沼澤木屋另可免費撿左輪與狙擊槍）"},
            {"id": "chk.c1.bunker-rpg", "cat": "do", "m": "p-building-a-life",
             "title": "〈打造新生活〉後到 Balsero 廢車場天線露營車：免費拿衝鋒手槍與火箭筒",
             "note": "打開露營車地板暗門進地下碉堡，可免費拿獨特槍 Conspiracist Type 9、Hauners H-AT 火箭筒（附 4 發火箭）與手榴彈"},
            {"id": "chk.c1.house-prep", "cat": "miss", "m": "p-coming-home",
             "title": "接露西亞出獄前：修好傑森家＋完成 5 項迎接準備",
             "note": "前門樓梯、屋頂、後陽台欄杆、臥室牆（修完可漆牆）免費加感情；買項鍊需 $475（後續很有用且加感情），拿衣服後袋子放後斗別亂動"},
            {"id": "chk.c1.meditation", "cat": "miss", "m": "p-down-to-earth",
             "title": "〈實地行動〉後早上回廚房，跟著露西亞去陽台冥想",
             "note": "第 1 章限定、地圖不標示，關乎白金獎盃〈正向心態〉（18 次冥想之一），錯過最危險"},
            {"id": "chk.c1.shirley", "cat": "miss", "m": "y-793266265",
             "title": "完成女鄰居雪莉兩段支線＋拿酒行後院現金",
             "note": "買萊姆酒時順手清掉酒行後院據點，保險箱與鸚鵡籠／通風口共可拿約 $2,200"},
            {"id": "chk.c1.donnie-pay", "cat": "miss", "m": "p-swamped",
             "title": "開〈身陷沼澤〉前：睡一覺領完唐尼信箱貨款、賣完毒品",
             "note": "〈唐尼的包裹〉$600 與〈找回弄丟的貨〉約 $3,400 會在睡一覺後寄到門口信箱；過了〈身陷沼澤〉唐尼據點永久關閉"},
            {"id": "chk.c1.donnie-gun", "cat": "miss", "m": "p-don-gone",
             "title": "〈消失的老唐〉毀掉唐尼的車前，先開後車廂拿獨特手槍",
             "note": "車子處理掉就拿不回來"},
            {"id": "chk.c1.donnie-wreck", "cat": "do", "m": "p-donnies-lost-drugs",
             "title": "撈〈唐尼弄丟的貨〉拿去布萊恩儲藏庫（密碼 7700）賣 $1,200",
             "note": "交貨後等約一天入帳，再把錢存進家庭儲蓄"},
            {"id": "chk.c1.bed-cash", "cat": "miss", "m": "p-tourist-trap",
             "title": "拿走傑森床底下現金，確認第 1 章收藏與支線皆已清完",
             "note": "進入〈遊客陷阱〉前把屋內現金拿走，並清完第 1 章限定互動與支線"},
            {"id": "chk.c1.save-money", "cat": "prep", "m": "p-tourist-trap",
             "title": "開〈遊客陷阱〉（第 1 章無回頭點）前：手動另存＋轉 $5,000 進家庭儲蓄＋花光餘錢",
             "note": "章末身上現金、床底藏錢與 BuckMe 支票帳戶全會歸零，只有家庭儲蓄（上限 $5,000）留得住；超過 $5,000 全拿去買槍、衣服或刺青（會繼承，但別留東西在車後箱）"},
        ],
    },
    {
        "ch": 2,
        "title": "第 2 章・換車、切角色",
        "sub": "初星汽車旅館＆搬去罪惡市前",
        "items": [
            {"id": "chk.c2.linda-first", "cat": "prep", "m": "p-overnight-charges",
             "title": "出房門先去櫃檯找經理琳達，再去過馬路買菜",
             "note": "先找琳達可把房租鎖在 $900；若先去買菜讓她上門催租，房租會漲到 $1,080"},
            {"id": "chk.c2.wyman", "cat": "miss", "m": "p-overnight-charges",
             "title": "第 2 章初期用露西亞在旅館停車場幫懷曼修車",
             "note": "非常容易路過錯過，拖到章末或退房後就無法觸發"},
            {"id": "chk.c2.motel-loot", "cat": "miss", "m": "p-whats-in-the-bag",
             "title": "搜刮初星汽車旅館內的 3 張收藏卡與 2 本刊物",
             "note": "進入〈辦理退房〉後旅館永久鎖住無法再進入"},
            {"id": "chk.c2.guns-back", "cat": "do", "m": "p-pick-up-a-gun",
             "title": "在蓋爾霍恩裝備店的綠色武器櫃免費領回第 1 章槍枝",
             "note": "所有第 1 章買過或存過的槍皆可 $0 取回（第 1 章裝過的改裝配件會重置）"},
            {"id": "chk.c2.moses-car", "cat": "do", "m": "p-moses",
             "title": "〈摩西〉免費烤漆＋免費登記挑一台好車，再做〈日常代步車〉拿免費車庫",
             "note": "免費登記只有這一次；之後可用望尻掃描沒追蹤器的車賣給摩西賺錢（一台約 $1,000 起）"},
            {"id": "chk.c2.old-stash", "cat": "do", "m": "p-whats-in-the-bag",
             "title": "可選回本：溜回礁島群舊家臥室地板拿 $5,000 預備金＋舊照片",
             "note": "第 2 章可從屋後船坡道避開警察摸進去（或等第 3～4 章再去）；用露西亞拿照片可加感情，樓梯下還能看到活下來的寵物蛇"},
            {"id": "chk.c2.early-loot", "cat": "do", "m": "p-hit-kingpin-bowling",
             "title": "初期免費神裝：保齡球館保險箱（0300）、哈姆雷特外無戰鬥倉庫與旅館狙擊槍",
             "note": "霸道保齡球館可拿獨特霰彈槍與名錶；哈姆雷特外泰迪熊倉庫無戰鬥可撿約 $13,000＋$6,000 棒球卡；海牛旅館擊退老虎可拿傳說狙擊槍"},
            {"id": "chk.c2.ambulance", "cat": "miss", "m": "p-ambulance-chaser",
             "title": "在〈鄧峰造極〉之前做完〈移動救護車〉＋用現金付清琳達贖回項鍊",
             "note": "開始〈鄧峰造極〉後〈移動救護車〉會消失；琳達只收現金（可先在大廳 ATM 領出）"},
            {"id": "chk.c2.keep-15k", "cat": "prep", "m": "p-prepare-for-vice-city",
             "title": "湊齊 $15,000 留在 BuckMe 支票帳戶（千萬別轉進家庭儲蓄！）",
             "note": "家庭儲蓄轉進去就領不出來，全轉進去會卡住搬去罪惡市的主線進度"},
            {"id": "chk.c2.checkout", "cat": "prep", "m": "p-checking-out",
             "title": "開始〈辦理退房〉前：手動另存一格，補滿防彈衣與喪必斯",
             "note": "退房會開戰；離開後無法再回初星汽車旅館房間，第 2 章資金與槍枝會正常保留進第 3 章"},
        ],
    },
    {
        "ch": 3,
        "title": "第 3 章・進罪惡市",
        "sub": "海灣公寓＆販毒集團大搶案前",
        "items": [
            {"id": "chk.c3.yago", "cat": "miss", "m": "p-welcome-to-vice-city",
             "title": "看到地圖沙漏圖示立刻做〈Race Against Yago〉",
             "note": "第 3 章限時街頭賽車（傑森限定），收到簡訊當天就跑並接續做完〈Brother to Brother〉，避免錯過陌生人支線"},
            {"id": "chk.c3.halifax", "cat": "miss", "m": "p-dubious-provenance",
             "title": "〈來歷不明〉交出雕像並追完哈利法克斯第 2～3 部後續",
             "note": "古董店答應可得 1972 Crowex 名錶，若拒絕記得在第 3 章結束前主動致電補接！第 2 部旅館選信任可開啟第 3 部，領約 $2,500 現金珠寶與免費 '32 Hustler 老爺車（最後放過他不傷側寫）"},
            {"id": "chk.c3.club-vip", "cat": "miss", "m": "p-top-billing",
             "title": "〈登台主演〉去停車場前：在紅心傑克夜店先解兩處可選互動",
             "note": "上舞池把重低音旋鈕調大看淡霹靂饒舌演出，並進一樓 VIP 包廂偷聽波比與唱片製作人對話"},
            {"id": "chk.c3.growler", "cat": "miss", "m": "p-welcome-to-vice-city",
             "title": "破解海灣公寓 201 臥室筆電，領免費粉紅超跑與隱藏車庫（92665）",
             "note": "走廊紀念照拿「Muffins」、梳妝台便條正反面拿「Queen」與「15」解開筆電讀「Unknown」對話，再到 La Perle Auntie's Place 旁車庫輸 92665 開走免費粉紅色 Pfister Growler 超跑與免費車庫（第 4 章搬家後就回不去公寓筆電！）"},
            {"id": "chk.c3.lorena", "cat": "prep", "m": "p-send-money-to-lorena",
             "title": "預留兩筆 $5,000 支票帳戶現金匯給洛蕾娜",
             "note": "共 $10,000 主線必要匯款，不算進家庭儲蓄"},
            {"id": "chk.c3.jewelry", "cat": "do", "m": "p-yasmanis-jewelry-jobs",
             "title": "〈亞斯馬尼的珠寶活〉先搶當舖之家拿「撬鎖槍」",
             "note": "保險箱密碼：當舖之家 1680、理查森 6815、唐納文 0104；先交第一件拿撬鎖槍後，另兩間都能走後門零通緝通關"},
            {"id": "chk.c3.credit", "cat": "do", "m": "p-credit-check",
             "title": "完成〈信用調查〉拿染色包干擾器（報酬 $6,000）並搶 2 間發薪日貸款店",
             "note": "開啟 14 間小銀行搶劫；替亞斯馬尼搶 2 間發薪日貸款店後，就能付 $10,000 買運鈔車情報"},
            {"id": "chk.c3.sneakers", "cat": "do", "m": "p-ride-or-die",
             "title": "〈不飆則死〉進庫房免費拿球鞋＋順手撿架上收藏卡",
             "note": "從結帳區旁員工門進庫房，架上有收藏卡，紅門休息室圓桌直接免費拿鞋（向黃牛殺價則為 $1,200）"},
            {"id": "chk.c3.randy", "cat": "do", "m": "p-clonin-keys",
             "title": "解鎖鑰匙複製器與「蘭迪願望清單」超跑支線",
             "note": "每台清單超跑無損交付可賺 $30,000+，全部交完可拿獎盃〈供需法則〉"},
            {"id": "chk.c3.safeword-gun", "cat": "miss", "m": "p-safe-word",
             "title": "〈安全詞〉選拒絕參與拍片＋結尾務必開完保險箱拿 Gil's Kalinga .50",
             "note": "選不參與拍片保兩人感情；妮可帶妳練開保險箱時別提早退出，鑽孔→導線→拉開門就能拿永久獨特手槍 Gil's Kalinga .50 ＋ $1,500"},
            {"id": "chk.c3.monty-gun", "cat": "miss", "m": "p-the-missing-link",
             "title": "〈失落環節〉清完第一個敵人立刻回頭撿地上的 Monty's 1992 手槍",
             "note": "打倒第一名敵人馬上回剛才拍照房間的地板撿走這把金色獨特手槍，往前推進就拿不到了！（審問別把蒙提全浸進水裡保專業評價）"},
            {"id": "chk.c3.bricked-bricks", "cat": "miss", "m": "p-bricked-up",
             "title": "〈磚斷毒行〉出第一個房間前務必撿桌尾紅袋拿 $3,500",
             "note": "警察攻進來後出第一間房前撿走波比的紅袋貨物，過關多賺 $3,500 且保冷靜專業加分；車記得停紅圈外防被扣"},
            {"id": "chk.c3.bayside-mags", "cat": "miss", "m": "p-south-leonida-real-estate",
             "title": "離開第 3 章前拿齊海灣公寓 2 本限定雜誌＋順手偷 Y 飯店車道高級車",
             "note": "浴室浴缸旁《Passion B.C.》與客廳電視前《Two Pricks in the Bush》搬家後永久鎖閉；Y 飯店成為第 4 章住處後車道也不再免費刷高價車（第 3 章先開走多台可賣 $10,000+ 或解蘭迪清單）"},
            {"id": "chk.c3.heist-prep", "cat": "prep", "m": "p-the-cartel-heist",
             "title": "〈搶劫販毒集團〉乾淨脫身 4 大準備＋開打前手動存檔",
             "note": "〈公司資產〉全貨保住 ＋ 〈電信炸騙〉3 座基地台全炸 ＋ 〈安全詞〉練開保險箱 ＋ 金庫警報前先搶中間 10 疊大鈔"},
            {"id": "chk.c3.leave-apt", "cat": "prep", "m": "p-the-cartel-heist",
             "title": "進第 4 章（回公寓開〈海洋沙灘〉）前手動另存一格",
             "note": "搬進飯店後就回不去海灣公寓；遇到「凱利郡失蹤人口」隨機事件前也建議先手動存檔"},
        ],
    },
    {
        "ch": 4,
        "title": "第 4 章・金庫與機場大案",
        "sub": "Y 飯店＆進入〈日落〉不歸點前",
        "items": [
            {"id": "chk.c4.abe-75k", "cat": "prep", "m": "p-pay-abes-fee",
             "title": "支票帳戶預留 $75,000 付〈付亞伯的律師費〉；別給艾迪 $50,000",
             "note": "艾迪．阿科斯塔要的 $50,000 投資是詐騙（只換來沒用的 NFT），直接拒絕"},
            {"id": "chk.c4.bad-driver", "cat": "miss", "m": "p-bad-driver",
             "title": "開始〈權力遊戲〉前必做〈爛駕駛！〉（找菲利佩）",
             "note": "〈終極狂歡〉後開啟，一進〈權力遊戲〉就會永久消失！殺掉拿 $20,000，放走會送你專屬車"},
            {"id": "chk.c4.shayna", "cat": "miss", "m": "p-free-call",
             "title": "用露西亞看到沙漏立刻做〈這是一通免付費電話，來自…〉接獄友夏娜",
             "note": "第 4 章限時可選任務，錯過就無法補做"},
            {"id": "chk.c4.vaults", "cat": "do", "m": "p-thats-where-the-money-is",
             "title": "做〈錢就在那裡…〉解鎖 8 間大銀行金庫，衝刺 $2,000,000 家庭儲蓄",
             "note": "跟蹤運鈔車或向亞斯馬尼買情報趁保全開門衝入金庫，每間可賺 $65,000～$205,000，是湊結局 200 萬最快方法"},
            {"id": "chk.c4.profile", "cat": "prep", "m": "p-vcia-takedown",
             "title": "盯緊兩人的犯罪側寫，絕不要掉到永久性的「十惡不赦」",
             "note": "十惡不赦無法挽回、警察見面就開槍且會鎖死壞結局；多用非致命、少傷平民"},
            {"id": "chk.c4.sunset", "cat": "prep", "m": "p-sunset",
             "title": "去 Y 飯店櫃檯問留言（觸發〈日落〉）前：手動另存一格！",
             "note": "〈日落〉是第 4 章不歸點，會連打〈從零開始〉進入第 5 章；帳戶雖會暫時凍結，但第 5 章〈野性榮耀行動〉後會全數歸還"},
        ],
    },
    {
        "ch": 5,
        "title": "第 5 章・最終結局前",
        "sub": "〈未了之事〉最後自由整理期＆〈保護性拘留〉前",
        "items": [
            {"id": "chk.c5.abe-fee", "cat": "prep", "m": "p-pay-abes-fee-ch5",
             "title": "確認第 5 章律師費已結清（支票帳戶先留 $150,000）",
             "note": "〈野性榮耀行動〉後凍結帳戶與資產會全部恢復；確認無需再付款後，再把多餘現金轉進家庭儲蓄"},
            {"id": "chk.c5.2m", "cat": "end", "m": "p-unfinished-business",
             "title": "最好結局條件 ①：BuckMe 家庭儲蓄存滿 $2,000,000",
             "note": "家庭儲蓄轉進去就領不出來，記得留一筆零用錢買最後一戰的彈藥、防彈衣與喪必斯"},
            {"id": "chk.c5.romance", "cat": "end", "m": "p-unfinished-business",
             "title": "最好結局條件 ②：傑森與露西亞感情拉到最高級「炙熱相伴」",
             "note": "多切換兩人一起約會、用餐與互動；感情太差會在〈保護性拘留〉開頭觸發分手路線"},
            {"id": "chk.c5.profile", "cat": "end", "m": "p-unfinished-business",
             "title": "最好結局條件 ③：兩人的犯罪側寫都壓低（冷靜專業或鐵石心腸）",
             "note": "兩位主角各自計算，進最終戰前務必兩邊都檢查一次"},
            {"id": "chk.c5.save-end", "cat": "prep", "m": "p-protective-custody",
             "title": "走進亞伯事務所開始〈保護性拘留〉前：獨立手動另存一格＋補滿裝備",
             "note": "之後連打兩關直到片尾不能存檔；留著這格獨立存檔，破關後隨時可重讀體驗各種結局分支"},
            {"id": "chk.c5.choice", "cat": "end", "m": "p-the-end-of-the-road",
             "title": "最好結局選法：拒絕門德茲交易 → 選「游過去」並及時撤離；片尾字幕別跳過",
             "note": "片尾名單後面還有一段收尾畫面，點繼續即可回到自由探索"},
        ],
    },
    {
        "ch": 0,
        "title": "破關後・100% 與白金收尾",
        "sub": "自由探索補齊收集、挑戰與秘技",
        "items": [
            {"id": "chk.post.100", "cat": "end",
             "title": "打開遊戲內 100% 完成度清單，依序補齊剩餘項目",
             "note": "100% 約佔全遊戲六成內容（例：挑戰 80 做 70、冥想 18 做 15、小店搶劫 91 做 50），不必每項全收集"},
            {"id": "chk.post.meditate", "cat": "do",
             "title": "用直升機巡迴 8 個一般冥想點（傑森與露西亞各冥想一次）＋最後山頂點",
             "note": "加上第 1 章陽台冥想共 18 次，解鎖獎盃〈正向心態〉"},
            {"id": "chk.post.trophies", "cat": "do",
             "title": "補齊特殊技巧獎盃：海洋沙灘騎機車 60 秒內踢倒 10 人、搶運鈔車、偷坦克與客機",
             "note": "騎機車按 ⟦□⟧／X 踢人；在罪惡市國際機場登機門偷客機飛離 1 公里；偷犀牛坦克並交戰"},
            {"id": "chk.post.cheats", "cat": "prep",
             "title": "玩秘技前先另開獨立存檔！",
             "note": "破關後可陸續解鎖 61 組秘技，但啟用任何秘技後該次遊玩會停用獎盃與存檔"},
        ],
    },
]

# 掛在關鍵任務節點卡內的行內提醒（引用上方同一組 chk.* ID，兩邊勾選即時同步！）
MISSION_TODOS = {
    "p-just-a-scratch": ["chk.c1.scratch"],
    "p-island-dreams": ["chk.c1.shark"],
    "p-building-a-life": ["chk.c1.crab-outpost", "chk.c1.bunker-rpg"],
    "p-coming-home": ["chk.c1.house-prep"],
    "p-down-to-earth": ["chk.c1.meditation"],
    "y-793266265": ["chk.c1.shirley"],
    "p-swamped": ["chk.c1.donnie-pay"],
    "p-don-gone": ["chk.c1.donnie-gun"],
    "p-donnies-lost-drugs": ["chk.c1.donnie-wreck"],
    "p-recalibration": ["chk.c1.bed-cash", "chk.c1.save-money"],
    "p-tourist-trap": ["chk.c1.meditation", "chk.c1.bed-cash", "chk.c1.save-money"],
    "p-whats-in-the-bag": ["chk.c2.motel-loot", "chk.c2.old-stash"],
    "p-overnight-charges": ["chk.c2.linda-first", "chk.c2.wyman"],
    "p-pick-up-a-gun": ["chk.c2.guns-back"],
    "p-moses": ["chk.c2.moses-car"],
    "p-ambulance-chaser": ["chk.c2.ambulance"],
    "p-prepare-for-vice-city": ["chk.c2.keep-15k"],
    "p-checking-out": ["chk.c2.motel-loot", "chk.c2.wyman", "chk.c2.keep-15k", "chk.c2.checkout"],
    "p-welcome-to-vice-city": ["chk.c3.yago", "chk.c3.growler"],
    "p-dubious-provenance": ["chk.c3.halifax"],
    "p-yasmanis-jewelry-jobs": ["chk.c3.jewelry"],
    "p-top-billing": ["chk.c3.club-vip"],
    "p-credit-check": ["chk.c3.credit"],
    "p-clonin-keys": ["chk.c3.randy"],
    "p-ride-or-die": ["chk.c3.sneakers"],
    "p-safe-word": ["chk.c3.safeword-gun"],
    "p-the-missing-link": ["chk.c3.monty-gun"],
    "p-bricked-up": ["chk.c3.bricked-bricks"],
    "p-south-leonida-real-estate": ["chk.c3.growler", "chk.c3.bayside-mags"],
    "p-the-cartel-heist": ["chk.c3.growler", "chk.c3.bayside-mags", "chk.c3.heist-prep", "chk.c3.leave-apt"],
    "p-pay-abes-fee": ["chk.c4.abe-75k"],
    "p-bad-driver": ["chk.c4.bad-driver"],
    "p-free-call": ["chk.c4.shayna"],
    "p-power-play": ["chk.c4.bad-driver"],
    "p-thats-where-the-money-is": ["chk.c4.vaults"],
    "p-sunset": ["chk.c4.bad-driver", "chk.c4.shayna", "chk.c4.sunset"],
    "p-unfinished-business": ["chk.c5.abe-fee", "chk.c5.2m", "chk.c5.romance", "chk.c5.profile"],
    "p-pay-abes-fee-ch5": ["chk.c5.abe-fee"],
    "p-protective-custody": ["chk.c5.2m", "chk.c5.romance", "chk.c5.profile", "chk.c5.save-end"],
    "p-the-end-of-the-road": ["chk.c5.choice"],
}

# ───────────────────────── 2. 查證後的重點修訂 ─────────────────────────
# 針對原先標「兩說／未確認／缺少流程」的關鍵任務，以多方實測與影片查證結果直接更新為明確步驟。

MISSION_OVERRIDES = {
    "p-just-a-scratch": {
        "sum": "找喬伊修車：基本維修與第一頁烤漆免費（只有這次）；引擎還原需 $100 現金，進店前先備妥",
        "keys": [
            "身上先帶 **$100 現金**：基本維修與烤漆免費，但任務要求的「Stock Engine (Restore)」需付 $100",
            "進店前先手動存檔、別先自己修車或改裝，避免觸發選單卡死；別誤買旁邊 $50 的「Restore Engine Bay」",
            "前期先別在鋼納多上花大錢改裝，後面會換更實用的座駕",
        ],
    },
    "p-island-dreams": {
        "keys": [
            "回程鯊魚出現時立刻切到**魚叉槍**射 2～3 下趕走救下多布斯：可獲得專注條增益並提升犯罪側寫",
            "完成後解鎖肯頓的水下尋寶支線，可隨時回來潛水尋寶",
        ],
    },
    "p-coming-home": {
        "keys": [
            "接露西亞前先完成修繕傑森家與 5 個迎接準備任務（包含花 **$475** 訂購項鍊，第 2 章可當房租抵押並加感情）",
            "找安蒂拿衣服後放進鋼納多後斗就別再動，帶著進屋或被抓會弄丟袋子",
            "接到露西亞第一通電話後先清完準備任務，再睡覺等第二通電話去監獄接人",
        ],
    },
    "p-donnies-lost-drugs": {
        "sum": "撈回沉船上的毒品，送到布萊恩的儲藏庫（小巷密碼 7700）固定可賣 $1,200",
        "keys": [
            "開船到海盜礁島（Corsair Key）北方搜尋圈東南方，水面漂浮垃圾正下方即為沉船",
            "潛水到船尾甲板置物格取出毒品袋，送去布萊恩的儲藏庫（密碼 **7700**）可賣 **$1,200**",
            "款項會在下一個遊戲日入帳，領完錢存進家庭儲蓄再去開〈遊客陷阱〉",
        ],
    },
    "p-recalibration": {
        "sum": "和卡爾烤魚聚會；完成後、開始〈遊客陷阱〉前是第 1 章最後的自由探索空檔",
        "keys": [
            "**第 1 章不歸點是下一個任務〈遊客陷阱〉**：建議回家觸發〈重新整頓〉前先手動另存一格，並把陽台冥想、唐尼貨款與雪莉支線全清完",
            "身上現金進章末會清空，務必先把 **$5,000** 存進 BuckMe 家庭儲蓄，多餘的錢全買成槍枝、衣服或刺青",
        ],
    },
    "p-tourist-trap": {
        "sum": "第 1 章不歸點！開始後直接連打〈遊客陷阱〉→〈溫暖的家〉→〈出院時間〉進入第 2 章",
        "keys": [
            "**開始前最後確認**：手動另存一格、BuckMe 家庭儲蓄存滿 **$5,000**（其餘現金、床底藏錢、支票帳戶全會歸零）",
            "多餘現金全部拿去買槍、衣服與刺青（武器與服裝會繼承，但鋼納多與後車廂物品會失去）",
            "確認露西亞陽台冥想、雪莉支線、唐尼貨款與獨特手槍都已處理完畢",
        ],
    },
    "p-whats-in-the-bag": {
        "keys": [
            "記得先搜刮初星汽車旅館內的 **3 張收藏卡與 2 本刊物**（搬走後進不去）",
            "**隱藏回本技巧**：第 2 章起可從礁島群燒毀的傑森舊家後方船坡道溜進去（避開兩側警察，或等第 3～4 章警力撤離），臥室鬆動地板下還有 **$5,000 緊急預備金**與**傑森舊照片**（用露西亞撿取可加感情），樓梯下還能看到活下來的寵物蛇 Dolores",
        ],
    },
    "p-overnight-charges": {
        "sum": "出房門先到櫃檯找經理琳達把房租鎖在 $900（先去買菜會漲成 $1,080）；第 1 章有買項鍊會先交出抵押，付清即可贖回",
        "keys": [
            "**務必先找琳達再去過馬路買菜**：主動去櫃檯房租是 **$900**；若先買菜讓她找上門，房租會漲到 **$1,080**",
            "第 1 章有買項鍊時露西亞會先交出當抵押，之後在〈拖欠款項〉付清房租就會還給你",
            "順手在旅館停車場找**懷曼**幫他修車（第 2 章初期限定，拖到章末就沒了）",
        ],
    },
    "p-pick-up-a-gun": {
        "keys": [
            "互動蓋爾霍恩裝備店內的**綠色武器櫃**，可 **$0 免費領回第 1 章所有買過或存過的槍**（第 1 章的槍枝改裝配件會重置）",
            "身上最多帶兩把手槍、兩把長槍，其餘留在武器櫃；建議做完〈摩西〉有登記車後再大量補彈藥",
        ],
    },
    "p-behind-on-payments": {
        "sum": "付清旅館房租（先找琳達為 $900，拖到上門催租為 $1,080），贖回露西亞的項鍊",
        "keys": [
            "琳達只收**身上現金**（可先在旅館大廳 ATM 領出），可一次付清或分期，付完立刻拿回項鍊",
            "最快湊錢法：做完〈摩西〉後用望尻掃描沒追蹤器的車賣給摩西（每台約 $1,000 起）",
        ],
    },
    "p-prepare-for-vice-city": {
        "keys": [
            "湊齊 **$15,000 留在 BuckMe 支票帳戶或現金**，千萬不要把第 2 章的錢全轉進家庭儲蓄（領不出來會卡住進度）",
            "贓物袋要先銷贓入帳才算金額；做完〈午後歡豔〉與其他第 2 章主線後即可推進〈辦理退房〉",
        ],
    },
    "p-checking-out": {
        "keys": [
            "**離開第 2 章前確認**：搜刮旅館 3 張收藏卡＋2 本刊物、幫停車場懷曼修車、付清琳達贖回項鍊、領回第 1 章武器",
            "開始前**手動另存一格**並補滿防彈衣與喪必斯（退房會開戰）；現金、BuckMe 與槍枝會正常保留進第 3 章",
        ],
    },
    "p-yasmanis-jewelry-jobs": {
        "keys": [
            "劇情保險箱密碼：當舖之家 **1680**、理查森珠寶鑽石 **6815**、唐納文珠寶店 **0104**（之後自由探索重搶時密碼會隨機，看後面辦公室紙條）",
            "**最順順序**：先搶最小的「當舖之家」（沒後門）並回小古巴交貨領取**撬鎖槍**，再用撬鎖槍無聲開後門搶另外兩間，關掉警報與監視器可零通緝通關",
        ],
    },
    "p-credit-check": {
        "sum": "做完拿到：$6,000 現金與染色包干擾器（可偷被標記的鈔票），並解鎖全地圖小銀行與發薪日貸款店搶劫",
        "keys": [
            "第三間銀行警報**一定會響**，警報響後約 20 秒警車就到，別碰保險箱、清完 4 個有記號的抽屜拿鈔票就立刻撤退",
            "做完後幫亞斯馬尼搶 2 間發薪日貸款店，可解鎖他提供的 $10,000 運鈔車情報",
        ],
    },
    "p-ride-or-die": {
        "keys": [
            "**免費拿鞋＋不漏收藏卡**：從結帳區旁員工門走進庫房，順手撿架上的收藏卡（Christoph Schulz），再進紅門休息室圓桌直接免費拿鞋！",
            "若找店內黃牛買鞋，原價 $1,580 選「**殺價**」可砍到 **$1,200**；到 VIP 區給保鑣看鞋即可放行（沒鞋可花 $250 賄賂或等德瑞冠出面）",
        ],
    },
    "p-the-cartel-heist": {
        "keys": [
            "**乾淨脫身 4 條件**：〈公司資產〉全貨保住 ＋ 〈電信炸騙〉3 座基地台全炸 ＋ 〈安全詞〉練開保險箱 ＋ 別提早觸發警報、進金庫先拿齊中間 **10 疊大鈔（$1,000 萬）**",
            "開打前務必**手動另存一格**；打完後進公寓開〈海洋沙灘〉就會搬離海灣公寓進入第 4 章",
        ],
    },
    "p-bad-driver": {
        "sum": "會錯過！〈終極狂歡〉後開放，開始〈權力遊戲〉就會永久消失；殺掉菲利佩拿 $20,000，放走會送你專屬車",
        "keys": [
            "**永久錯過警示**：一進入〈權力遊戲〉這個任務就會直接消失，務必在這之前先做完",
            "找到菲利佩後的選擇：殺掉立刻拿 **$20,000**；放走他之後會留下他的車給你領取",
        ],
    },
    "p-heist-plans-in-place": {
        "sum": "機場大案所有準備任務就緒後的過渡步驟：做完德瑞冠的〈壓軸大咖〉後，切回露西亞等到隔天早上接內森電話即進入〈罪惡機場交鋒〉",
        "keys": [
            "完成〈全套外燴〉與所有機場準備任務後，隔天早上會收到拉烏爾簡訊，清單上的「搶案規劃」會更新為〈搶案計畫就緒〉",
            "接著用傑森把德瑞冠的剩餘任務（含〈壓軸大咖〉）做完，再**切回露西亞等到隔天早上**，內森就會來電並自動進入〈罪惡機場交鋒〉",
        ],
        "steps": [
            "這是機場大案準備全部完成後的銜接狀態，本身沒有獨立戰鬥流程。",
            {"ol": [
                "**確認準備任務都已清完。** 確認地圖「劇情」分頁中傑森與露西亞兩人的機場準備任務（〈增肌特訓〉到〈全套外燴〉）皆已完成，隔天會收到拉烏爾確認就緒的簡訊。",
                "**用傑森完成德瑞冠線。** 把〈小心點〉、〈新證據〉與〈壓軸大咖〉做完。",
                "**切回露西亞等到隔天早上。** 內森會來電通知行動開始，直接銜接進入〈罪惡機場交鋒〉。",
            ]},
        ],
    },
    "p-sunset": {
        "sum": "第 4 章不歸點！到 Y 飯店櫃檯問留言即觸發，連打〈從零開始〉進入第 5 章",
        "keys": [
            "**開始前務必手動另存一格**：確認第 4 章的〈爛駕駛！〉、接夏娜、〈錢就在那裡…〉與想做的支線都已完成",
            "〈從零開始〉期間警察會暫時凍結 BuckMe 帳戶（畫面顯示 $0），不用慌張：進入第 5 章完成〈野性榮耀行動〉後，原本的資產與帳戶會全數恢復（外加 $50,000）",
        ],
    },
    "p-unfinished-business": {
        "sum": "第 5 章最終自由整理階段！沒有戰鬥流程，趁進入〈保護性拘留〉前補滿 $2,000,000 家庭儲蓄、拉滿感情與存檔",
        "keys": [
            "這是完成〈誠實的亞伯〉後、進入結局連戰前**最後一次自由探索空檔**（沒有獨立戰鬥或獎盃）",
            "**進〈保護性拘留〉前 4 件必做**：① 確認律師費已付清（支票帳戶先留 $150,000） ② 家庭儲蓄存滿 **$2,000,000** ③ 兩人感情衝到「炙熱相伴」且犯罪側寫維持低檔 ④ **手動另存一格獨立存檔**",
        ],
        "steps": [
            "完成〈誠實的亞伯〉後會自動出現在劇情清單，本身沒有獨立戰鬥，用來提醒你在最終不歸點前把未完成的事一次整理好。",
            {"ol": [
                "**確認並結清亞伯律師費。** 支票帳戶先保留 $150,000，確認無需再透過 BuckMe 匯款給亞伯的律師事務所後，再把多餘現金轉進家庭儲蓄。",
                "**補齊最好結局條件。** 家庭儲蓄累計達 **$2,000,000**、兩人感情達到最高級「炙熱相伴」、兩人的犯罪側寫維持在「冷靜專業」或「鐵石心腸」。",
                "**清完想做的角色支線與補裝備。** 檢查地圖「劇情」分頁中剩餘的角色支線，順便把防彈衣、彈藥與喪必斯補滿。",
                "**手動另存一格獨立存檔。** 遊戲沒有任務重玩功能，留著這格存檔，破關後想看不同結局分支就能直接讀檔。",
            ]},
            "準備好後等亞伯來電，前往律師事務所即可開啟〈保護性拘留〉（門外會跳出是否繼續的最後確認提示）。",
        ],
    },
    "p-pay-abes-fee-ch5": {
        "sum": "結清第 5 章亞伯律師事務所的費用（支票帳戶預留 $150,000）；部分流程在〈誠實的亞伯〉結束時即完成結算",
        "keys": [
            "把資金轉進家庭儲蓄前，**支票帳戶先保留 $150,000**（家庭儲蓄轉進去後無法領出）",
            "收到事務所簡訊或亞伯來電確認費用結清後，再將多餘資金轉進家庭儲蓄衝 $2,000,000",
        ],
        "steps": [
            "在進入〈保護性拘留〉之前，先確認第 5 章給亞伯事務所的律師費是否已結清。",
            {"ol": [
                "**支票帳戶先留足 $150,000。** 先不要急著把全部資金轉進家庭儲蓄，若收到事務所付款通知，直接打開手機 BuckMe 匯款即可。",
                "**確認結清後再補滿家庭儲蓄。** 收到亞伯來電通知可隨時來簽約，就把想留的資金轉進家庭儲蓄（目標 $2,000,000），接著手動另存一格再前往事務所。",
            ]},
        ],
    },
    "p-starting-from-zero": {
        "name": "從零開始",
        "en": "Starting from Zero",
    },
    "p-protective-custody": {
        "keys": [
            "**最終無回頭點（門外會有繼續／延後提示）**：開始前務必確認家庭儲蓄滿 **$2,000,000**、感情滿級「炙熱相伴」、側寫低檔，並**手動另存獨立存檔**",
            "若兩人感情過低，任務開頭會觸發**分手過場**並進入分手結局分支；想走最好結局務必**拒絕門德茲交易**",
            "全程約 40～50 分鐘，後半段為長槍戰，並會直接銜接最終任務〈路到盡頭〉",
        ],
    },
    "p-the-end-of-the-road": {
        "name": "路到盡頭",
        "en": "The End of the Road",
        "keys": [
            "最好結局選法：前面拒絕門德茲交易 ＋ 最後選擇「**游過去（Swim for It）**」並及時按下撤離",
            "片尾字幕**別跳過**，後面還有一段收尾畫面；結束後點「繼續」可回到自由探索補 100% 與白金獎盃（想試不同結局讀〈保護性拘留〉前存檔最保險）",
        ],
    },
}

# ───────────────────────── 3. 外站引用清除 & 台灣用語轉換 ─────────────────────────

# 常見外站與攻略網名（清除用）
_SITES = (
    r"PowerPyx|Output\s*Lag|Outputlag|GamesRadar|GTABase|MetaForge|Metaforge|4Gamers|"
    r"Game8|The\s*Click|theclick|GameWith|GameSpot|MeowDB|Gamerch|TrueAchievements|"
    r"Gamersky|oplay\.cc|oplay|Beebom|Nerdschalk|VGC|IGN|PC\s*Gamer|Dexerto|Gameriv|"
    r"Insider\s*Gaming|Playday|Alcast|Power\s*Up|RockstarINTEL|PlayTheory|Bloxodes|"
    r"Game\s*Rant|CNET|ayther\.fr|LeonidaHub|MobstersDaily|GTA6\s*Bible|GameTrek|"
    r"thegameswiki|games\.gg|gta\.wiki|Eurogamer|Polygon|Kotaku|Push\s*Square|Shacknews|ComicBook|"
    r"遊民星空|遊民|游民星空|游民|巴哈姆特|巴哈"
)

_SITE_PAREN_RE = re.compile(
    r"[（(][^（）()]{0,180}?(?:" + _SITES + r"|外站|本站|原站|單一來源|只有一家|一家寫|一家說|兩家|同源|未實測|畫面用字)[^（）()]{0,180}?[）)]",
    re.I,
)
_SITE_BRACKET_RE = re.compile(
    r"〔[^〕]{0,240}?(?:" + _SITES + r"|一家說|兩說|兩家說|幾家說|單一來源|外站|本站|原站|未實測|未確認|未驗證)[^〕]{0,240}?〕",
    re.I,
)
_TEMP_TRANS_RE = re.compile(r"〈暫譯[；;：:]\s*([^〉]+)〉")
_BARE_TEMP_RE = re.compile(r"〈暫譯〉")
_SITE_ANGLE_RE = re.compile(r"〈[^〉]{0,60}?(?:" + _SITES + r"|畫面用字)[^〉]{0,60}?〉", re.I)

# 行內句子層級的外站主詞／附註改寫（有序執行）
_INLINE_REWRITES = [
    (re.compile(r"這頁的「已完成\s*x／81」是本站的勾，不是遊戲內的完成度。?"), "這裡的勾選僅供個人記錄，與遊戲內完成度獨立。"),
    (re.compile(r"地圖上「隨機事件」分類的點是\s*GTABase\s*的玩家投稿，只代表有人在那裡遇過。?", re.I), "隨機事件多半不是固定點，地圖標記僅代表常見出沒位置。"),
    (re.compile(r"外站目前沒有這一項的單篇攻略。?"), ""),
    (re.compile(r"遇到這頁沒寫的卡關，到\s*DC\s*的\s*GTA6\s*聊天區回報，我們會補上。?"), ""),
    (re.compile(r"目前只有\s*(?:" + _SITES + r")\s*寫[，、]?(?:我們|本站)?(?:還)?沒(?:實測|驗證|確認)?[。，]?", re.I), ""),
    (re.compile(r"這個任務只有\s*(?:" + _SITES + r")\s*一家寫了完整步驟[，、]?(?:我們|本站)?(?:還)?沒(?:實測|驗證|確認)?[。，]?", re.I), ""),
    (re.compile(r"另外[二兩三四]家沒寫這一步[，、]?(?:我們|本站)?(?:還)?沒(?:實測|驗證|確認)?[。，]?"), ""),
    (re.compile(r"沒有攻略寫(?:清楚)?[，、]?(?:我們|本站)?(?:都)?(?:還)?沒(?:實測|驗證|確認)?[。，]?"), "實際情況以遊戲內提示為準。"),
    (re.compile(r"兩家(?:都)?沒寫(?:清楚)?[，、]?(?:我們|本站)?(?:都)?(?:還)?沒(?:實測|驗證|確認)?[。，]?"), ""),
    (re.compile(r"兩家對不上[，、]?"), ""),
    (re.compile(r"(?:[，、；]\s*)?(?:我們|本站)(?:也|都)?(?:還)?沒(?:實測|驗證|確認|查到)[。，]?"), ""),
    (re.compile(r"(?:[，、；]\s*)?本站未(?:實測|驗證|確認)[。，]?"), ""),
    (re.compile(r"^未實測[：:]\s*"), ""),
    (re.compile(r"(?:[，、；]\s*)?獨立交叉查證未完成[，、]?均未確認"), ""),
    (re.compile(r"是不是本站地圖"), "是不是地圖上"),
    (re.compile(r"互動地圖上還沒有這個點。?"), ""),
    (re.compile(r"外站估約"), "估約"),
    (re.compile(r"外站截圖是用"), "實測是用"),
    (re.compile(r"外站攻略(?:與本站互動地圖)?整理[，、；。]?"), ""),
    (re.compile(r"外站說法相反"), "實際請先存檔再確認"),
    (re.compile(r"本文核對過的路線"), "此路線"),
    (re.compile(r"本攻略〈互動地圖的槍械店〉"), "互動地圖的槍械店分類"),
    (re.compile(r"本站〈互動地圖的槍械店〉"), "互動地圖的槍械店分類"),
    # 清除「A 和 B 都寫／A、B 寫／A 建議…」這類來源主詞
    (re.compile(r"(?:(?:" + _SITES + r")(?:[、，\s與和及]+(?:" + _SITES + r"))*)\s*(?:的(?:全任務目錄|整章順序|整章總攻略|單篇|獎勵欄|搶案篇|100%\s*清單|攻略|接人總攻略|項鍊專頁|結局篇|全結局篇|〈[^〉]+〉頁)\s*)?(?:[0-9\-]+\s*的[^\s，。]{1,8}\s*)?(?:實測回報|回報|明寫|另寫|也寫|都寫|另外提醒|建議|列為|列出|提醒|指出|記錄|轉述另一家的說法[：:]?|說|寫道|寫的是|寫成|寫|稱|估計|給出|提到|標成|排成|把)[：:]?\s*", re.I), ""),
    (re.compile(r"(?:(?:" + _SITES + r")(?:[、，\s與和及]+(?:" + _SITES + r"))*)\s*等(?:兩家|三家)?(?:說|寫)[：:]?\s*", re.I), ""),
    (re.compile(r"(?:(?:" + _SITES + r")(?:[、，\s與和及]+(?:" + _SITES + r"))*)\s*(?:玩家|兩位玩家|幾位玩家|的說法|一致|這篇的說法也跟|玩了|只在|沒提|還在確認|三座全炸卻|自己的存檔裡|影片說|編輯一家實玩回報)", re.I), "實測"),
    # 清掉殘留的單獨網站名與孤立連接詞
    (re.compile(r"(?:" + _SITES + r")", re.I), ""),
    (re.compile(r"(?:[，、；]\s*)?和\s*都寫"), "，也可以"),
    (re.compile(r"兩說[：:。，]?\s*"), ""),
    (re.compile(r"說法不一[：:。，]?\s*"), ""),
    (re.compile(r"說法相反[。，]?\s*"), ""),
    (re.compile(r"一家說[：:。，]?\s*"), ""),
    (re.compile(r"兩家(?:寫法|說法)不同[，。]?\s*"), ""),
    (re.compile(r"只有這?一家寫(?:了)?[，。：:]?\s*"), ""),
    (re.compile(r"另有一家攻略說"), "也可以"),
    (re.compile(r"這幾條只有\s*一家寫[，、]?不能判定一定擋白金。?"), "建議接任務前先另存一格以防卡關。"),
    (re.compile(r"哪個對[、，]?是不是看觸發順序[，、]?還沒確認"), "依實際觸發順序為準"),
    (re.compile(r"誰這樣說[：:]?"), "備註："),
    (re.compile(r"本站"), "這裡"),
    (re.compile(r"外站"), "實測"),
    (re.compile(r"原站"), "遊戲內"),
    (re.compile(r"法文站\s*寫"), "有實測指出"),
    (re.compile(r"各家(?:沒寫清楚|都提醒|攻略|說法不同)"), "實測提醒"),
    (re.compile(r"同站(?:另一篇|正文)(?:寫|說)"), "另有情況"),
    (re.compile(r"繁中(?:遊戲)?(?:畫面|選單|清單|字幕)(?:上的字|用字|名字)?(?:我們)?還沒核到[，。]?"), ""),
    (re.compile(r"項目名是照英文意思寫的暫譯[，。]?"), ""),
    (re.compile(r"其他人名是暫譯[。，]?"), ""),
    (re.compile(r"實測實玩過的其他賺法"), "其他賺錢方法"),
    (re.compile(r"攻略實玩過的其他賺法"), "其他賺錢方法"),
    (re.compile(r"整理自攻略攻略"), "整理自玩家實測"),
    (re.compile(r"這頁"), "本節"),
]

# 台灣用語標準化（順序重要，先處理專詞與複合詞）
_TW_TERMS = [
    (re.compile(r"作弊碼（秘籍）"), "秘技"),
    (re.compile(r"作弊碼"), "秘技"),
    (re.compile(r"秘籍"), "秘技"),
    (re.compile(r"飛車兄弟\s*(?:APP|App|app)"), "滑機兄弟 App"),
    (re.compile(r"飛車兄弟"), "滑機兄弟"),
    (re.compile(r"僵立停"), "喪必斯"),
    (re.compile(r"圖標"), "圖示"),
    (re.compile(r"(?<!水上)摩托車"), "機車"),
    (re.compile(r"手柄"), "手把"),
    (re.compile(r"鎖屏"), "鎖定螢幕"),
    (re.compile(r"公交車"), "公車"),
    (re.compile(r"公交"), "公車"),
    (re.compile(r"便利店"), "便利商店"),
    (re.compile(r"視頻"), "影片"),
    (re.compile(r"通關(?!密語)"), "破關"),
    (re.compile(r"等一會兒?"), "等一下"),
    (re.compile(r"過一會兒?"), "過一陣子"),
    (re.compile(r"一會兒"), "一下"),
    (re.compile(r"趕緊"), "趕快"),
    (re.compile(r"立馬"), "馬上"),
    (re.compile(r"掉幀"), "掉格"),
    (re.compile(r"緩存"), "快取"),
    (re.compile(r"默認"), "預設"),
    (re.compile(r"菜單"), "選單"),
    (re.compile(r"界面"), "介面"),
    (re.compile(r"信息"), "資訊"),
    (re.compile(r"屏幕"), "螢幕"),
    (re.compile(r"軟件"), "軟體"),
    (re.compile(r"硬件"), "硬體"),
    (re.compile(r"數據"), "資料"),
    (re.compile(r"鏈接"), "連結"),
    (re.compile(r"聯繫"), "聯絡"),
    (re.compile(r"拉滿"), "衝滿"),
    (re.compile(r"網絡"), "網路"),
    (re.compile(r"聯網"), "連網"),
    (re.compile(r"路書"), "攻略"),
    (re.compile(r"任務【([^】]+)】"), r"任務〈\1〉"),
    (re.compile(r"獎盃【([^】]+)】"), r"獎盃〈\1〉"),
    (re.compile(r"【([^】]+)】"), r"〈\1〉"),
]

_PUNCT_CLEAN = [
    (re.compile(r"[（(]\s*[）)]"), ""),
    (re.compile(r"〔\s*〕"), ""),
    (re.compile(r"〈\s*〉"), ""),
    (re.compile(r"\*\*\s*\*\*"), ""),
    (re.compile(r"[，、；]{2,}"), "，"),
    (re.compile(r"。\s*[，、；]"), "。"),
    (re.compile(r"[，、；]\s*。"), "。"),
    (re.compile(r"。\s*。+"), "。"),
    (re.compile(r"：\s*。"), "。"),
    (re.compile(r"\s{2,}"), " "),
]

_DROP_NOTE_HEADINGS = re.compile(r"^(?:資料來源|來源|出處|參考資料)$")
_DROP_NOTE_PARA = re.compile(
    r"^\s*(?:下面的金額大多只有|地點是文字描述，|「先從哪種車下手」參考|金額都是.*範圍|這頁整理 Rockstar 繁中官網|"
    r"80 項的條件與數字都有|地圖地點卡上的截圖取自|海德島、外星人、Capri.*來源|"
    r"只有一家寫、或只有地圖投稿|解鎖條件說法不同的已寫|本攻略任務攻略|這頁依一支實玩影片整理|"
    r"玩家最常卡住的小事，一題一句答案|項目名照英文意思寫|場地名保留英文|射擊場、店名|選單名稱附上英文|任務名用英文原名|郡名的繁中)"
)


def _balance_bold(s: str) -> str:
    """確保字串中的 ** 成對（若清理過程誤刪單側 **，安全移除孤立標記）。"""
    if s.count("**") % 2 == 0:
        return s
    i = s.rfind("**")
    return s[:i] + s[i + 2:]


def clean_text(s: str) -> str:
    if not isinstance(s, str) or not s:
        return s
    s = _TEMP_TRANS_RE.sub(r"（\1）", s)
    s = _BARE_TEMP_RE.sub("", s)
    for _ in range(2):
        s = _SITE_BRACKET_RE.sub("", s)
        s = _SITE_PAREN_RE.sub("", s)
        s = _SITE_ANGLE_RE.sub("", s)
    for rx, rep in _INLINE_REWRITES:
        s = rx.sub(rep, s)
    for rx, rep in _TW_TERMS:
        s = rx.sub(rep, s)
    for rx, rep in _PUNCT_CLEAN:
        s = rx.sub(rep, s)
    s = s.strip(" ；，、")
    s = _balance_bold(s)
    return s.strip()


# ───────────────────────── 4. 無回頭點、保險箱密碼與防雷分級 ─────────────────────────

# 各章無回頭點（Point of No Return）：對應任務卡自動顯示醒目存檔提醒
CHAPTER_PONR = {
    1: {"m": "p-tourist-trap",
        "note": "開〈遊客陷阱〉會一路連打至〈出院時間〉並清空身上現金與支票帳戶（只留 BuckMe 家庭儲蓄上限 $5,000），開打前請先手動存檔並確認第 1 章必做清單。"},
    2: {"m": "p-checking-out",
        "note": "開〈辦理退房〉會觸發槍戰並永久鎖住初星汽車旅館房間；開打前確認旅館收藏、懷曼修車已完成，支票／現金留足 $15,000 並手動存檔。"},
    3: {"m": "p-the-cartel-heist",
        "note": "開〈搶劫販毒集團〉前確認 3 組前置（〈公司資產〉全貨物、〈電信炸騙〉3 座基地台、〈安全詞〉練開保險箱），並清空公寓兩本雜誌、免費粉紅超跑與兩把第 3 章限定手槍後再手動存檔。"},
    4: {"m": "p-sunset",
        "note": "在 Y 飯店櫃檯開〈日落〉會一路連打至〈從零開始〉並暫時凍結帳戶；進門前務必先清完〈爛駕駛！〉與第 4 章必做清單並手動存檔。"},
    5: {"m": "p-protective-custody",
        "note": "〈保護性拘留〉為最終結局分歧起點！開打前務必另開獨立存檔，確認家庭儲蓄滿 $2,000,000、感情滿級「炙熱相伴」且側寫偏低。"},
}

# 實測確認的保險箱、門鎖與電腦密碼（依章節分組，自動套用防雷上限）
# fixed=1 表示主線固定密碼每人相同；據點與探索密碼若個別存檔偶有變動，note 會指明現場線索位置
SAFE_DOOR_CODES = [
    # 第 1 章
    {"id": "code.c1.lab", "ch": 1, "cat": "主線", "fixed": 1, "code": "0420",
     "name": "月長石精品店製毒室門鎖", "where": "第 1 章・〈實驗室費用〉", "m": "p-lab-fees",
     "note": "任務內店員也會提示密碼"},
    {"id": "code.c1.brian", "ch": 1, "cat": "主線", "fixed": 1, "code": "7700",
     "name": "布萊恩的儲藏庫小巷門鎖", "where": "第 1 章・〈實驗室費用〉／賣沉船毒品", "m": "p-lab-fees",
     "note": "〈唐尼弄丟的貨〉撈回毒品後同樣送這裡賣 $1,200"},
    {"id": "code.c1.crab-pc", "ch": 1, "cat": "探索", "fixed": 0, "code": "CLEAVES",
     "name": "螃蟹研究站客廳電腦密碼", "where": "Pelican Valley 廢棄研究站",
     "note": "先開屋旁電箱通電；密碼刻在臥室木地板上，用完電腦記得按提示躲巨蟹突襲"},
    {"id": "code.c1.crab-safe", "ch": 1, "cat": "探索", "fixed": 0, "code": "0072",
     "name": "螃蟹研究站屋內保險箱", "where": "Pelican Valley 廢棄研究站",
     "note": "電腦提示「成功編號乘以二」，旁邊棚屋實驗紀錄寫 0036 × 2 = 0072"},
    {"id": "code.c1.crab-door", "ch": 1, "cat": "探索", "fixed": 0, "code": "0212",
     "name": "螃蟹研究站木棧道盡頭船屋門鎖", "where": "Pelican Valley 廢棄研究站",
     "note": "開門可免費拿獨特衝鋒槍 Crabshack VF5 ＋ $10,000 贓物袋，門旁開關可開閘門開走水上摩托車"},
    {"id": "code.c1.party-garage", "ch": 1, "cat": "探索", "fixed": 0, "code": "092319",
     "name": "蘭托礁島派對屋車庫門鎖", "where": "蘭托礁島（Key Lento）",
     "note": "自由探索密碼，若個別存檔不同請掃描現場筆記"},
    # 第 2 章
    {"id": "code.c2.delights", "ch": 2, "cat": "主線", "fixed": 1, "code": "2008",
     "name": "Delights 俱樂部辦公室保險箱", "where": "第 2 章・〈午後歡豔〉", "m": "p-afternoon-delight",
     "note": "任務開始後維吉會傳簡訊告知密碼，須推進到此任務才可開啟"},
    {"id": "code.c2.brooks", "ch": 2, "cat": "據點", "fixed": 0, "code": "6823",
     "name": "Brooks Boatworks 船廠保險箱", "where": "蓋爾霍恩港・Kolt & Associates 據點",
     "note": "進大門左轉上樓撞球桌旁；密碼寫在船廠右側辦公室牆上地圖（同張地圖會一次列出保齡球館與旅館密碼）"},
    {"id": "code.c2.kingpin", "ch": 2, "cat": "據點", "fixed": 0, "code": "0300",
     "name": "霸道保齡球館辦公室保險箱", "where": "蓋爾霍恩港・Kingpin Bowling", "m": "p-hit-kingpin-bowling",
     "note": "在儲藏室旁辦公室左後角；注意密碼寫在 Brooks Boatworks 牆上地圖（不在保齡球館內），部分版本亦可能為 0330"},
    {"id": "code.c2.cascara", "ch": 2, "cat": "據點", "fixed": 0, "code": "6969",
     "name": "La Cascara 汽車旅館頂樓保險箱", "where": "蓋爾霍恩港・Kolt & Associates 據點",
     "note": "在頂樓中央小房內；若個別存檔不同可回 Brooks Boatworks 牆上地圖確認"},
    {"id": "code.c2.sunrise", "ch": 2, "cat": "據點", "fixed": 0, "code": "6769",
     "name": "日出露營公園碼頭屋保險箱", "where": "Sunrise RV Park・翠鳥幫據點",
     "note": "據點碼頭建築內；若無效請檢查據點內桌面筆記"},
    {"id": "code.c2.nova", "ch": 2, "cat": "據點", "fixed": 0, "code": "7777",
     "name": "Nova 汽車報廢場車庫保險箱", "where": "哈姆雷特（Hamlet）・M7 據點",
     "note": "廢棄校車旁車庫儲藏室內；密碼印在同車庫內 77 年老爺車車牌上"},
    {"id": "code.c2.farmfix", "ch": 2, "cat": "據點", "fixed": 0, "code": "2121",
     "name": "Farm Fix 製毒廠二樓辦公室保險箱", "where": "貝爾維爾（Belville）・Final Chapter 據點",
     "note": "主廠房二樓天橋辦公室；現場密碼寫在後房發光櫃右側工作台記事本"},
    {"id": "code.c2.cottonmouth", "ch": 2, "cat": "探索", "fixed": 0, "code": "44017",
     "name": "Cottonmouth 湖拖車保險箱", "where": "Cottonmouth Lake",
     "note": "密碼藏在拖車牆上照片堆之間"},
    {"id": "code.c2.vamos", "ch": 2, "cat": "探索", "fixed": 0, "code": "2727",
     "name": "藏有 '74 Vamos 的上鎖車庫", "where": "Grayson",
     "note": "自由探索密碼，開啟可免費開走經典車款"},
    # 第 3 章
    {"id": "code.c3.first", "ch": 3, "cat": "主線", "fixed": 1, "code": "2404",
     "name": "〈第一印象〉開場車庫門鎖", "where": "第 3 章・〈第一印象〉", "m": "p-first-impressions",
     "note": "主線固定密碼"},
    {"id": "code.c3.pawn", "ch": 3, "cat": "主線", "fixed": 1, "code": "1680",
     "name": "Casa de Empeño 當鋪保險箱", "where": "第 3 章・〈亞斯馬尼的珠寶活〉", "m": "p-yasmanis-jewelry-jobs",
     "note": "建議先搶這家可順手拿撬鎖槍；日後自由再搶同一家時密碼可能會重新隨機"},
    {"id": "code.c3.richardson", "ch": 3, "cat": "主線", "fixed": 1, "code": "6815",
     "name": "Richardson 珠寶店保險箱", "where": "第 3 章・〈亞斯馬尼的珠寶活〉", "m": "p-yasmanis-jewelry-jobs",
     "note": "主線搶劫固定密碼"},
    {"id": "code.c3.donovan", "ch": 3, "cat": "主線", "fixed": 1, "code": "0104",
     "name": "Donovan Banks & Co. 珠寶店保險箱", "where": "第 3 章・〈亞斯馬尼的珠寶活〉", "m": "p-yasmanis-jewelry-jobs",
     "note": "主線搶劫固定密碼"},
    {"id": "code.c3.sneaker", "ch": 3, "cat": "據點", "fixed": 0, "code": "4124",
     "name": "非法球鞋交易據點保險箱", "where": "罪惡市・San4San 據點",
     "note": "幫派據點密碼，若個別存檔有變動請查看現場線索"},
    {"id": "code.c3.janjak", "ch": 3, "cat": "據點", "fixed": 0, "code": "4444",
     "name": "Janjak 車庫保險箱", "where": "La Perle・San4San 據點",
     "note": "幫派據點密碼"},
    {"id": "code.c3.guardia", "ch": 3, "cat": "據點", "fixed": 0, "code": "1965",
     "name": "Casa Guardia 保險箱", "where": "小古巴（Little Cuba）・Guardia 兄弟據點",
     "note": "幫派據點密碼"},
    {"id": "code.c3.saber", "ch": 3, "cat": "據點", "fixed": 0, "code": "8046",
     "name": "Saber 貨運場保險箱", "where": "小古巴（Little Cuba）・Guardia 兄弟據點",
     "note": "幫派據點密碼"},
    {"id": "code.c3.auntie", "ch": 3, "cat": "探索", "fixed": 0, "code": "92665",
     "name": "La Perle 隱藏車庫（免費粉紅 Pfister Growler）", "where": "La Perle・Auntie's Place 旁（Del Rio Blvd）", "m": "p-welcome-to-vice-city",
     "note": "需先在海灣公寓 201 解開臥室筆電（走廊照 Muffins ＋ 梳妝台便條正面 Queen ＋ 反面 15）並讀過「Unknown」訊息後才開得動！第 3 章限定，搬家後失效"},
    {"id": "code.c3.marbelle", "ch": 3, "cat": "探索", "fixed": 0, "code": "955214",
     "name": "Marbelle 飯店保險箱（沉默之丘彩蛋）", "where": "Crosstown・NW 8th St",
     "note": "從後門進廢棄飯店上樓觸發異世界驚魂、屋頂舊紙條記著密碼；內含現金與 Crowex Ambassador 'Breakfast' 收藏名錶"},
    {"id": "code.c3.kalaga", "ch": 3, "cat": "探索", "fixed": 0, "code": "69185",
     "name": "卡拉加山國家公園上鎖門", "where": "卡拉加山國家公園（Mount Kalaga）",
     "note": "自由探索門鎖密碼"},
]

# 各篇實用攻略的防雷安全章節（0=開局隨時安全，1~5=該章起安全，6=破關後）
NOTE_META = {
    "controls":      {"minCh": 0},
    "endings-guide": {"minCh": 0},
    "faq":           {"minCh": 0},
    "wanted":        {"minCh": 0},
    "stats":         {"minCh": 0},
    "patches":       {"minCh": 0},
    "rewards":       {"minCh": 0},
    "leonida":       {"minCh": 0},
    "where":         {"minCh": 1},
    "mechanics":     {"minCh": 1},
    "money":         {"minCh": 1},
    "money-glitch":  {"minCh": 1},
    "aircraft":      {"minCh": 1},
    "weapons":       {"minCh": 1},
    "early-weapons": {"minCh": 1},
    "special-eggs":  {"minCh": 1},
    "cars":          {"minCh": 1},
    "collectibles":  {"minCh": 1},
    "ranges":        {"minCh": 1},
    "stuck":         {"minCh": 1, "spoilerNote": "含部分中後期任務卡關排解，請只看自己目前章節"},
    "robberies":     {"minCh": 2},
    "strangers":     {"minCh": 2},
    "events":        {"minCh": 2},
    "romance":       {"minCh": 2, "spoilerNote": "含第 5 章結局分歧條件"},
    "banks":         {"minCh": 3},
    "choices":       {"minCh": 4, "spoilerNote": "涵蓋第 1～5 章重大選擇與後果"},
    "missables":     {"minCh": 5, "spoilerNote": "總覽全 5 章會錯過項目（平時建議改看「清單 → 會錯過」分章檢視）"},
    "endings":       {"minCh": 5, "spoilerNote": "含最終章與結局分歧完整劇透"},
    "challenges":    {"minCh": 6},
    "completion":    {"minCh": 6},
    "cheats":        {"minCh": 6},
}

# 無劇透結局路線條件與互動檢核表（供 #/endings 使用，全程零劇情劇透）
ENDING_GUIDE = {
    "summary": "本作共有 **8 種已確認結局**，並非只看最後一顆按鍵，而是由 **3 項長期數值** 加上最終階段 **2 個關鍵決策點** 共同決定。本頁全程不爆劇情雷，只說明條件、前期加分選項、手動存檔時機與按鍵觸發方式。",
    "pillars": [
        {
            "id": "rel",
            "title": "兩人感情等級（Relationship）",
            "target": "最高級「炙熱相伴（Hot Together）」",
            "check": "按住 ⟦→⟧（十字鍵右）或開啟傑森與露西亞選單即可查看，共 4 級。",
            "tip": "多安排約會、同遊活動、送禮、修繕住處與特定主線加分選項。若長期冷落降到最低，第 5 章最終段開頭會轉入「路線 B（低感情線）」，走完全不同的結局組。",
        },
        {
            "id": "bank",
            "title": "BuckMe 家庭儲蓄（Family Savings）",
            "target": "存滿 $2,000,000（路線 B 另看 $500,000）",
            "check": "在手機 BuckMe App 轉入「家庭儲蓄」，共 6 階（最終階為 $2,000,000）。",
            "tip": "只算轉進帳戶的錢，身上現金進入最終段會清零；錢一轉入無法領出，且開啟金錢秘技會鎖住存檔。存滿 $2,000,000 是「最佳結局」與「好結局」的分水嶺，也會讓部分壞結局解鎖額外片尾段落。",
        },
        {
            "id": "prof",
            "title": "兩人犯罪側寫（Criminal Profile）",
            "target": "兩人都維持「冷靜專業（Professional）」最穩",
            "check": "暫停選單各自角色頁上方顯示，傑森與露西亞獨立計算（共 5 階：冷靜專業 → 鐵石心腸 → 凶狠暴戾 → 心理變態 → 十惡不赦）。",
            "tip": "平時避免屠殺無辜路人、主線能放過就放過。**切忌長期停在「心理變態」**：待太久會永久鎖死「十惡不赦」無法挽回！",
        },
    ],
    "prep": [
        {"id": "end.prep.rel",  "ch": 1, "title": "兩人感情刷到最高級「炙熱相伴（Hot Together）」",
         "note": "多約會、互動、修房子與送禮；維持高感情才能進入路線 A（最佳結局所在路線）"},
        {"id": "end.prep.bank", "ch": 1, "title": "BuckMe 家庭儲蓄存滿 $2,000,000",
         "note": "只有轉進家庭儲蓄的金額算數，存進去領不出來；最終階段未存現金會被清空"},
        {"id": "end.prep.prof", "ch": 1, "title": "傑森與露西亞兩人犯罪側寫都壓在「冷靜專業」",
         "note": "至少避免掉進「凶狠暴戾」以上；停在「心理變態」過久會永久變成「十惡不赦」"},
        {"id": "end.prep.ch1",  "ch": 1, "title": "第 1 章 4 個加分選擇別選反",
         "note": "〈嘿，阿諾！〉放過對方（保側寫＋日後拿 $10,000）、〈海島美夢〉出手救援、〈身陷沼澤〉坦白告知、〈假釋外出〉雙人互動全參加"},
        {"id": "end.prep.ch3",  "ch": 3, "title": "第 3 章〈安全詞〉拒絕額外邀約",
         "note": "選拒絕可保住兩人感情，答應會直接扣感情"},
        {"id": "end.prep.save", "ch": 5, "title": "第 5 章見亞伯前先選「延後（Postpone）」並另存手動存檔格",
         "note": "完成〈野性榮耀行動〉後出現 Meet Abe 標記，門口詢問進行／延後時先選延後補齊 3 項數值，準備好再另存手動格（15 格不會被覆蓋）"},
        {"id": "end.prep.exit", "ch": 5, "title": "目標最佳／好結局：關鍵點 2 選完記得立刻按「Exit」",
         "note": "選完 ⟦△⟧／Y（Swim for It）後緊接著會跳出限時鍵 Exit（⟦△⟧／Y），務必在倒數結束前按下"},
    ],
    "routes": [
        {
            "id": "end.r1", "branch": "A", "tier": "best", "code": "#1",
            "title": "最佳結局（路線 A・完滿條件）",
            "reqs": ["感情：炙熱相伴（滿級）", "家庭儲蓄：$2,000,000", "側寫：兩人皆冷靜專業（低檔）"],
            "trigger": "關鍵點 1（倒數第二關結尾）立刻按 ⟦R2⟧／RT（Shoot）→ 關鍵點 2（最終關結尾）選 ⟦△⟧／Y（Swim for It）→ **務必及時按下接著跳出的限時鍵 ⟦△⟧／Y（Exit）**。",
        },
        {
            "id": "end.r2", "branch": "A", "tier": "good", "code": "#2",
            "title": "好結局（路線 A・存款未滿）",
            "reqs": ["感情：炙熱相伴（滿級）", "家庭儲蓄：未滿 $2,000,000", "側寫：維持低檔（冷靜專業／鐵石心腸）"],
            "trigger": "操作與 #1 最佳結局完全相同（關鍵點 1 選 ⟦R2⟧／RT → 關鍵點 2 選 ⟦△⟧／Y 並按下 ⟦△⟧／Y Exit）。破關後賺滿 $2,000,000 存入再重打最終關，即可直接升級成 #1 最佳結局。",
        },
        {
            "id": "end.r3", "branch": "A", "tier": "bad", "code": "#3",
            "title": "壞結局 A（路線 A・高側寫失控）",
            "reqs": ["感情：高感情路線 A", "側寫：凶狠暴戾／心理變態／十惡不赦", "儲蓄達 $2,000,000 有額外片尾"],
            "trigger": "關鍵點 1 按 ⟦R2⟧／RT → 關鍵點 2 選 ⟦△⟧／Y（Swim for It），並在接著跳出的限時鍵 Exit **不要按、讓倒數跑完**。",
        },
        {
            "id": "end.r4", "branch": "A", "tier": "bad", "code": "#4",
            "title": "壞結局 B（路線 A・硬闖選項）",
            "reqs": ["感情：高感情路線 A", "不限側寫與存款", "儲蓄達 $2,000,000 有額外片尾"],
            "trigger": "關鍵點 1 按 ⟦R2⟧／RT → 關鍵點 2 改選 **⟦R2⟧／RT（No Surrender）**。不論儲蓄與側寫高低，選這項都會固定進入此結局。",
        },
        {
            "id": "end.r5", "branch": "A", "tier": "worst", "code": "#5",
            "title": "最壞結局（路線 A・隱藏選項）",
            "reqs": ["感情：維持高感情（未轉路線 B）", "不進入最終關（直接提早結束）"],
            "trigger": "關鍵點 1（倒數第二關結尾）**不要按 ⟦R2⟧／RT**，耐心等待約 1 分鐘直到螢幕右側浮出隱藏選項 **⟦✕⟧／A（Take Deal）** 並按下。",
        },
        {
            "id": "end.r6", "branch": "B", "tier": "good", "code": "#6",
            "title": "另類好結局（路線 B・低感情高專業）",
            "reqs": ["感情：低落（最終段開頭轉入路線 B）", "側寫：兩人皆冷靜專業", "家庭儲蓄：至少 $500,000（$2,000,000 細節升級）"],
            "trigger": "以低感情狀態進入最終段觸發路線 B 分歧 → 關鍵點 1 **不要開槍、等待約 1 分鐘**，等隱藏選項 **⟦✕⟧／A（Take Deal）** 出現後按下。",
        },
        {
            "id": "end.r7", "branch": "B", "tier": "bad", "code": "#7",
            "title": "壞結局 C（路線 B・終點選項一）",
            "reqs": ["感情：低落（觸發路線 B）", "不限存款"],
            "trigger": "以低感情狀態進入最終段 → 關鍵點 1 按 ⟦R2⟧／RT（Shoot）→ 抵達路線 B 終點二選一時，按下 **⟦R2⟧／RT（第一個選項）**。",
        },
        {
            "id": "end.r8", "branch": "B", "tier": "bad", "code": "#8",
            "title": "壞結局 D（路線 B・終點選項二）",
            "reqs": ["感情：低落（觸發路線 B）", "不限存款"],
            "trigger": "以低感情狀態進入最終段 → 關鍵點 1 按 ⟦R2⟧／RT（Shoot）→ 抵達路線 B 終點二選一時，按下 **⟦□⟧／X（第二個選項）**。",
        },
    ],
    "postgame": [
        "無論走到哪一種結局，跑完製作名單後都會**自動回到最終任務之前**，傑森與露西亞兩人都可繼續自由探索與切換，不會鎖死任何地圖活動或收集。",
        "主線破關獎盃**看過任一種結局就會解鎖**，白金不強迫全收集 8 種結局。",
        "破關後地圖上仍會保留最終任務標記，可隨時重複進去改選不同按鍵看其他結局（若第一次只差存款沒到 $2,000,000，自由探索存滿後重打最終關即可拿到 #1 最佳結局）。",
        "唯有「低感情路線 B（#6～#8）」與「高側寫失控（#3）」在滿好感清白存檔較難反向調整，想一輪看齊全結局可在前期留備份檔，或利用見亞伯前的手動存檔格分頭測試。",
    ],
}

# 新增實用攻略：無劇透版結局路線條件指南（第 1 章開局即可安全閱讀）
ENDINGS_SAFE_NOTE = {
    "slug": "endings-guide",
    "cat": "survive",
    "title": "結局路線條件（無劇透版）",
    "sub": "不爆劇情雷：三大長期數值、前期加分選擇、存檔時機與 8 種結局按鍵對照",
    "badge": "無劇透",
    "minCh": 0,
    "blocks": [
        "本篇**完全不涉及任何劇情發展與結局內容**，開局第 1 章就能安心看。若想邊玩邊勾選準備項目或記錄已看過的結局，請直接開啟互動版「百科 → 結局條件（無劇透）」。",
        {"h": "決定結局的三大長期數值", "l": 2},
        {"ul": [
            "**1. 兩人感情等級（Relationship）**：按住 ⟦→⟧ 查看，共 4 級。最高級「炙熱相伴（Hot Together）」是最佳結局的必要條件；若長期冷落降到最低，第 5 章最終段開頭會走入完全不同的「路線 B」。",
            "**2. BuckMe 家庭儲蓄（Family Savings）**：共 6 階，**$2,000,000** 是最佳結局門檻（路線 B 好結局另看 **$500,000**）。只有轉進帳戶的錢才算，進入最終階段身上現金會清空；轉入後領不出來，且開金錢秘技會鎖存檔。",
            "**3. 兩人犯罪側寫（Criminal Profile）**：傑森與露西亞各自計算，共 5 階（冷靜專業 → 鐵石心腸 → 凶狠暴戾 → 心理變態 → 十惡不赦）。兩人保持「冷靜專業」最安全；**停在「心理變態」太久會永久鎖死「十惡不赦」救不回來**。",
        ]},
        {"h": "前期不暴雷加分選項速查", "l": 2},
        {"tb": [
            ["章節與任務", "建議方向", "影響"],
            ["第 1 章〈嘿，阿諾！〉", "選擇放過", "保持冷靜專業，後續會收到 $10,000"],
            ["第 1 章〈海島美夢〉", "主動出手救援", "正向評價加分"],
            ["第 1 章〈身陷沼澤〉", "坦白告知", "隱瞞會扣感情"],
            ["第 1 章〈假釋外出〉", "雙人互動全參加", "大幅加感情"],
            ["第 3 章〈安全詞〉", "拒絕額外邀約", "答應會扣感情"],
        ], "hd": 1},
        {"h": "最重要的手動存檔點與按鍵陷阱", "l": 2},
        {"ul": [
            "**見亞伯前先選延後＋手動存檔**：第 5 章完成〈野性榮耀行動〉後出現 Meet Abe 標記，門口詢問「進行（Proceed）／延後（Postpone）」時，3 項條件未滿先選**延後**；備齊後務必**另存一格手動存檔**再選進行。",
            "**隱藏選項要等約 1 分鐘**：倒數第二關結尾一開始只會顯示 ⟦R2⟧／RT（Shoot），如果想走隱藏分支，**先別按、靜等約 1 分鐘**才會浮出 ⟦✕⟧／A（Take Deal）。",
            "**最後的限時鍵 Exit 別漏按**：目標最佳或好結局時，最終選完 ⟦△⟧／Y（Swim for It）後緊接著會跳出限時確認鍵 **Exit（⟦△⟧／Y）**，一定要在倒數結束前按下。",
            "**破關後不會鎖檔**：無論看哪個結局都會送回最終任務前、雙主角皆可自由遊玩，破關獎盃任一結局都會跳；若第一次只差存款未滿 $2,000,000，自由探索補滿再重打最終關即可升級成最佳結局。",
        ]},
    ],
}

# 10 大特別互動彩蛋與隱藏玩法（含 2002 Vice City 12 站逐站打勾表，供 #/secrets 使用）
SPECIAL_SECRETS = [
    {
        "id": "sec.vc2002",
        "cat": "時空穿越",
        "ch": 1,
        "title": "穿越回 2002《罪惡都市》時空傳送門",
        "sub": "跑遍全州 12 座變電站輸入經典 PS2 秘技，開啟紫色傳送門直達復古像素版 Malibu Club",
        "reward": "雙主角解鎖湯米藍色夏威夷襯衫 ＋ American Glory 限定機車",
        "warn": "全程禁止快速旅行、叫車（RydeMe）、AI 自動駕駛與切換角色，也不可被捕或死亡；12 座變電站必須嚴格照順序只按指定按鈕／拉桿（別亂撥總開關），錯一步就重置！建議用傑森先手動存檔、開直升機或自駕一口氣跑完。",
        "steps": [
            {"k": "s0",  "t": "【起點】蘭托礁島 Badger R&D 高塔（Nifty Threads 北側）",
             "d": "爬樓梯與梯子到頂端房間 → 牆上電箱拉桿撥到 ON → 按對面機器按鈕（聽到 2002 經典音效、舊電視閃出 Malibu 標誌，牆上兩張海報提示 LPL 變電站與 PS2 秘技 LIFE IS PASSING ME BY）。"},
            {"k": "s1",  "t": "【第 1 站・L】罪惡市市中心（Downtown Vice City）→ 按 D",
             "d": "進變電站主門往左找門口標著「L」的建築，入內按標示「Press D」的按鈕。"},
            {"k": "s2",  "t": "【第 2 站・iF】巴爾塞羅西區（West Balsero）→ 按 D",
             "d": "翻過圍欄進門旁標著「iF」的建築，入內左轉按「Press D」。"},
            {"k": "s3",  "t": "【第 3 站・Ei】蘭托礁島東北（North-east Key Lento）→ 按 •（圓點）",
             "d": "翻牆到主建築找牆上標著「Ei」的門，進門右側按「Press •」。"},
            {"k": "s4",  "t": "【第 4 站・S】華盛頓海灘北端・彭馬奇島（North Penmarch Isle）→ 按 A",
             "d": "翻過圍欄找門旁標「S」的小屋，進門左側按「Press A」。"},
            {"k": "s5",  "t": "【第 5 站・P】罪惡市跨城區／海灣側（Crosstown / Bayside）→ 拉 •（圓點）",
             "d": "翻牆繞到建築側面找標「P」的牆面，拉下標示「Press •」的拉桿。"},
            {"k": "s6",  "t": "【第 6 站・A】蓋爾霍恩港（Port Gellhorn）→ 拉 A",
             "d": "翻圍欄往右找牆上標「A」的建築，拉下標示「Press A」的拉桿。"},
            {"k": "s7",  "t": "【第 7 站・Ss】哈姆雷特東（East Hamlet）→ 按 A",
             "d": "找側牆標著「Ss」的建築（白天外面會有員工，小心別驚動報警），入內按「Press A」。"},
            {"k": "s8",  "t": "【第 8 站・iN】格洛里亞納礁（Gloriana Key）→ 按 A",
             "d": "進入大型變電設施找牆上標「iN」的建築，入內按「Press A」。"},
            {"k": "s9",  "t": "【第 9 站・G】哈姆雷特西（West Hamlet）→ 拉 •（圓點）",
             "d": "翻牆找標著「G」的建築，繞到建築背面拉下「Press •」拉桿。"},
            {"k": "s10", "t": "【第 10 站・Me】蓋爾霍恩港最南端（South Port Gellhorn）→ 拉 W",
             "d": "到蓋爾霍恩港最底部找牆上標「Me」的建築，拉下字母正下方的「Press W」拉桿。"},
            {"k": "s11", "t": "【第 11 站・B】哈姆雷特南（South Hamlet）→ 拉 D",
             "d": "找牆上標「B」的小屋，拉下「Press D」拉桿。"},
            {"k": "s12", "t": "【第 12 站・Y】北馬里亞納郡／北綠茵河（North Mariana County）→ 拉 W",
             "d": "找牆上標「Y」的小屋，拉下旁邊的「Press W」拉桿（12 鍵完整順序對應原版秘技 D, D, •, A, •, A, A, A, •, W, D, W）。"},
            {"k": "s13", "t": "【開啟傳送門】19:00～06:00 前往 T.H. 發電廠 2 號反應爐",
             "d": "第 12 站完成會收到未知簡訊「U-235 REACTOR2 19-06」。於晚上 7 點至早上 6 點潛入守備森嚴的 Turtle Head 發電廠 2 號反應爐，拉下紫色傳送門旁的拉桿即可穿越至 PS2 像素版 2002 Malibu Club！離開傳送門後雙主角皆永久解鎖湯米襯衫，並務必把 American Glory 機車開去改車廠登記或停進自家車庫才不會消失。"},
        ],
    },
    {
        "id": "sec.backrooms",
        "cat": "異空間",
        "ch": 1,
        "title": "米爾港貨櫃「後室（Backrooms）」異空間迷宮",
        "sub": "走進工地橘色貨櫃跌入漂浮貨櫃與淹水隧道組成的異次元跑酷空間",
        "reward": "當下操作角色永久提升耐力",
        "steps": [
            {"k": "s1", "t": "前往米爾港北側工地（序章後即可去）",
             "d": "位於拉莫克斯郡米爾港北邊、塔拉洛可湖東南岸工地，找到敞開的橘色貨櫃。"},
            {"k": "s2", "t": "拿取桌上標示「???」的物件觸發傳送",
             "d": "走到橘色貨櫃最深處，調查桌上神秘物品即進入貨櫃構成的後室迷宮。"},
            {"k": "s3", "t": "攀爬漂浮貨櫃並穿過淹水隧道",
             "d": "一路沿漂浮貨櫃與雜物跳躍前進；中段會經過一段全淹水隧道，這裡水下不會缺氧放心游過去。"},
            {"k": "s4", "t": "看到「往下跳」提示直接躍下",
             "d": "跳落後會直接回到現實世界，當下操作角色獲得永久耐力提升。"},
        ],
    },
    {
        "id": "sec.ufo",
        "cat": "隱藏任務",
        "ch": 2,
        "title": "外星人三部曲（UFO 綁架 → 飛船惡夢 → 地下營救）",
        "sub": "系列史上最完整的外星人連續隱藏支線：先被綁架、夢中解謎，再去沼澤地下基地救出外星人",
        "reward": "雙主角生命、耐力、專注力全數永久強化 ＋ 獎盃〈真相就在眼前〉",
        "warn": "夢境裡牆上橫線代表的 4 位數門鎖密碼每個存檔皆隨機不同，千萬別照抄網路數字，務必在夢中自己數清楚記下來！",
        "steps": [
            {"k": "s1", "t": "階段一：凌晨 02:00 後單人觸發 UFO 綁架",
             "d": "第 2 章起於凌晨 2 點後，單人開往凱利郡初星汽車旅館附近暗路（蓋爾霍恩港東側、北凱利郡鄉間路），找到車門大開閃雙黃燈的空車；沿路邊衣物走進樹林互動即被 UFO 綁架（過場跳三天並跳獎盃；沒刷出就離開重來）。"},
            {"k": "s2", "t": "階段二：用被綁架的主角回家反覆睡覺進入惡夢",
             "d": "必須用剛被綁架的那位角色持續睡覺，直到夢見自己醒在白色外星太空船內。"},
            {"k": "s3", "t": "夢中記下地球儀位置與專屬 4 碼門鎖密碼",
             "d": "潛行繞過外星蛋房，調查太陽系地球儀記下地圖建築；看到密碼鎖時數鍵盤上方的橫線（幾條線就是數字幾，例如兩條線＝2）記下你的專屬 4 碼密碼。"},
            {"k": "s4", "t": "解開四燈控制台與三房間機關",
             "d": "4 顆燈狀態為 滅→紅→藍（鈕 1 控燈 1、鈕 2 控 1+2、鈕 3 控 2+3、鈕 4 控 3+4）；從全滅依序按 **4 → 3 → 4 → 3 → 1**（或先把全部點成紅燈，再按鈕 2 與鈕 4）即可全變藍燈。開門後去左房拿「牛奶」放進右房機器（別走中間毒氣房）。"},
            {"k": "s5", "t": "階段三：前往 Pelican Valley 沼澤廢棄工地翻牆潛入",
             "d": "地點在哈姆雷特南方沼澤、從蘭托礁島北上跨過 Shoeless Keys 主路西側。大門鎖死，開大型貨車或廂型車到建築後方當踏板翻過鐵絲網，輸夢中 4 碼密碼搭電梯下樓。"},
            {"k": "s6", "t": "重解機關並扛出外星人逃離毒氣",
             "d": "樓下再解一次四燈與牛奶機關，膠囊打開出現真正的外星人！立刻扛著牠衝回地面，UFO 會現身接回同伴、幫你把追來的警車全部轟掉，還用摩斯密碼閃「THANK YOU」，雙主角三圍永久強化！"},
        ],
    },
    {
        "id": "sec.satan",
        "cat": "隱藏任務",
        "ch": 2,
        "title": "蓋爾霍恩港「下地獄打撒旦」隱藏 Boss 戰",
        "sub": "深夜混進重金屬邪教車庫喝一杯、坐上廂型車凝視營火，直墜地獄單挑撒旦",
        "reward": "傳奇獨特霰彈槍 Hellspawn Comshot 12 ＋ 地獄上衣 ＋ 限定刺青",
        "steps": [
            {"k": "s1", "t": "第 2 章起於 00:00～04:00 前往蓋爾霍恩港北側「Hellhole」轉角屋",
             "d": "找外牆紅漆寫著「Welcome to the Hellhole」的轉角屋，確認車庫門大開、內部亮紅光並播放重金屬音樂（沒開就開遠繞一圈或等到午夜後再回來）。"},
            {"k": "s2", "t": "與車庫兩名金屬樂迷友善互動",
             "d": "按 ⟦L2⟧／LT 鎖定 Beelzebub 與 Dave 對話，務必選友善正向回答（如「玩得開心嗎？」「不錯」、答應對撒旦感興趣），千萬別挑釁他們。"},
            {"k": "s3", "t": "搭上朋友開來的廂型車出發",
             "d": "聊一陣子後他們的朋友 Steve 會開車停到屋前，跟著兩人走出門按 ⟦△⟧／Y 爬上後車廂。"},
            {"k": "s4", "t": "在森林營火按住 ⟦L2⟧／LT「凝視火焰」",
             "d": "抵達樹林營地後，走到熊熊營火旁出現提示時按住 ⟦L2⟧／LT 凝視火焰，角色會直接墜入地獄競技場。"},
            {"k": "s5", "t": "擊敗撒旦並帶走全部獎勵",
             "d": "打倒撒旦後記得在王座旁領取傳奇獨特霰彈槍 **Hellspawn Comshot 12**，同時解鎖「Circles of Hell」上衣與限定刺青。"},
        ],
    },
    {
        "id": "sec.arcade",
        "cat": "內建電玩",
        "ch": 1,
        "title": "4 款內建可遊玩遊戲機／街機（含《Tenebrae Lux》雙結局）",
        "sub": "遊戲裡真的能玩 4 款完整小遊戲：各開一次計入 100%，全破任一款跳獎盃〈Stick Fiddler〉",
        "reward": "獎盃〈Stick Fiddler〉＋ 100% 完成度必要項目",
        "steps": [
            {"k": "s1", "t": "家裡電視主機 ①：《Street Trash III: Dezombifier》",
             "d": "第 1 章與第 3 章起（第 2 章暫離住處不可玩）在客廳 JoySystem 主機開玩；俯視角殭屍射擊，蒐集 6 個齒輪上屋頂搭直升機撤離，陣亡重來。"},
            {"k": "s2", "t": "家裡電視主機 ②：《Time Jackers: Rewind》",
             "d": "同樣在家中客廳 JoySystem 主機選單開玩；時空倒轉主題復古動作小遊戲。"},
            {"k": "s3", "t": "世界機台 ③：《Bang For Your Buck》",
             "d": "唯一不在家裡主機的街機，可到世界各地機台遊玩（例如蓋爾霍恩港的「Bargain World」服飾店門口）。"},
            {"k": "s4", "t": "家裡電視主機 ④：《Tenebrae Lux》普通結局（4 大隨機謎題）",
             "d": "極具深度的黑白第一人稱獨立解謎：① 海灘順時針解 3 處木屋金字塔推箱面板開地堡（按 ⟦△⟧／Y 可重置）→ ② 地堡循環 6 個十月日期找房間裡唯一變化的數字（羅馬柱、唱片數字相加、鐘面夾角相加、摩斯燈號等），依日期先後排成 6 碼撥電話按 **#** → ③ 廢墟把 7 座拱門符號對應下方物品，照詩詞出場順序走過橋 → ④ 燈塔永遠走「離路人最遠」的門即破關。"},
            {"k": "s5", "t": "《Tenebrae Lux》真正隱藏結局（11 張筆記＋22 分鐘速通）",
             "d": "開海灘 2 個可選面板門收齊前 9 張筆記 → 回地堡開另一門在床上拿第 10 張並解日曆電話碼 → 依前 10 張順序再解一組電話碼 → 到橋上拿第 11 張解碼開海灘秘門 → 最後重開一輪普通結局並在 **22 分鐘內破關**！"},
        ],
    },
    {
        "id": "sec.radio",
        "cat": "隱藏電台",
        "ch": 1,
        "title": "2 個隱藏解鎖電台（WAiNK 掃海報・計入 100%）",
        "sub": "開局電台表上看不到！用手機 WAiNK 掃描指定海報後，開車與戴耳機都能永久收聽",
        "reward": "永久解鎖《The Vault》與《The Sniper of La Perle》（22 首）雙隱藏電台",
        "steps": [
            {"k": "s0", "t": "掃描方法：長按 ⟦↑⟧ 開 WAiNK 相機對準海報按 ⟦R1⟧／RB",
             "d": "成功後可在「進度 → 收藏 → 探索 → Unique Playlists」確認，解鎖曲目出現在電台 On Demand 與耳機裡。"},
            {"k": "s1", "t": "《The Vault》電台（只要 1 張）：罪惡市市中心 The Vault 夜店",
             "d": "位於 Jack of Hearts 南邊、NINE1NINE 西邊；走進夜店入口上樓梯，掃描售票亭與 ATM 左側牆上的紅粉海報立刻解鎖（地下浩室／電子，DJ Pretzel）。"},
            {"k": "s2", "t": "《The Sniper of La Perle》海報 1/4：Aunt Zola's Soul Food（La Perle）",
             "d": "走進店門立刻往左看，海報釘在收銀檯與 ATM 旁的軟木板上。"},
            {"k": "s3", "t": "《The Sniper of La Perle》海報 2/4：TWA Ponya Tattoo（La Perle）",
             "d": "進刺青店門立刻右轉，海報放在入口旁的小桌上。"},
            {"k": "s4", "t": "《The Sniper of La Perle》海報 3/4：Drip Drops 服飾店（La Perle）",
             "d": "走到結帳櫃檯，海報平放在店員旁邊的檯面上。"},
            {"k": "s5", "t": "《The Sniper of La Perle》海報 4/4：Jack of Hearts 二樓錄音室（Crosstown・第 3 章起）",
             "d": "第 3 章開放進入 Jack of Hearts 後上二樓進錄音室，穿過大廳到控制室，海報就在桌扇旁；掃完 4 張立刻解鎖 Kodak Black 主持的 22 首專屬電台！"},
        ],
    },
    {
        "id": "sec.hyde",
        "cat": "恐怖生存",
        "ch": 1,
        "title": "海德島《奪魂鋸》炸彈項圈獵殺生存戰",
        "sub": "上島被吹箭迷昏、沒收全部裝備並戴上炸彈項圈，在島上反殺裝甲獵人逃出生天",
        "reward": "獨特狙擊槍 Island Poacher FF-50 ＋ 現金獎金（$10,000 起）",
        "warn": "上島前務必先手動另存一格！被迷昏後武器會暫時全數沒收，硬跑離島會讓項圈引爆。",
        "steps": [
            {"k": "s1", "t": "單人前往北拉莫克斯郡外海的海德島（Hyde Island）",
             "d": "直接開船登島（或在城中隨機事件幫女子搬沙發上貨車）會被麻醉針迷昏關進貨櫃，開始強制生存遊戲。"},
            {"k": "s2", "t": "出貨櫃立刻搶拿手槍與高塔霰彈槍",
             "d": "出門先拿前方箱子裡的手槍，接著馬上衝過哨站到後方高塔撿霰彈槍。"},
            {"k": "s3", "t": "沿島上亮燈據點蒐集 5～6 發霰彈與腎上腺素",
             "d": "所有補給點都有燈光指引；裝甲獵人會帶著獵犬 Caesar 巡邏，看到藍色夜視鏡光點或開專注就能提前察覺他的輪廓。"},
            {"k": "s4", "t": "先打獵犬、卡掩體開專注爆頭連轟擊殺獵人",
             "d": "躲在貨櫃或斷牆全掩體後等獵人靠近，開專注連開數槍朝頭部狂轟（他倒地後繼續補槍直到徹底死亡）。"},
            {"k": "s5", "t": "先撿限定狙擊槍，再去西側船屋解項圈領獎金",
             "d": "務必先從獵人身上撿起獨特狙擊槍 **Island Poacher FF-50**（撿起自動入庫），再去西側船屋與行李袋互動拆項圈、拿回裝備與高額現金！"},
        ],
    },
    {
        "id": "sec.marbelle",
        "cat": "恐怖生存",
        "ch": 3,
        "title": "Marbelle 飯店《沉默之丘》濃霧驚魂與保險箱",
        "sub": "廢棄飯店裡的靈異熄燈、血紅符號與籠罩整座罪惡市的詭異濃霧",
        "reward": "稀有收藏名錶 Crowex Ambassador 'Breakfast' ＋ 現金",
        "codes": ["955214"],
        "steps": [
            {"k": "s1", "t": "前往罪惡市 Crosstown 南側 NW 8th St 廢棄飯店",
             "d": "位在 Nine1Nine 夜店附近、Pawn & Gun 東側一個街區，外觀為木板封窗並掛著出售牌；前門鎖死，**繞到後方從後門進入**。"},
            {"k": "s2", "t": "略過一樓保險箱直接上樓觸發異象",
             "d": "上樓探索直到遇見一扇自動打開的房門，走進去觸發燈光閃爍全暗、牆壁與天花板浮現紅字與低語。"},
            {"k": "s3", "t": "踹開天台門看濃霧罪惡市並撿舊紙條",
             "d": "異象結束後踹門上屋頂，整座城市會被濃霧包圍；地上舊紙條圈著保險箱密碼 **955214**。"},
            {"k": "s4", "t": "回一樓輸入 955214 開啟保險箱",
             "d": "領走現金與稀有收藏名錶 **Crowex Ambassador 'Breakfast'**（若只想直接領獎也可不爬樓直接輸入 955214）。"},
        ],
    },
    {
        "id": "sec.crab",
        "cat": "解謎神裝",
        "ch": 1,
        "title": "巨型變種螃蟹突襲與研究站三連密碼",
        "sub": "致敬經典遊戲迷因的巨蟹 Jump Scare，加上前期最超值的免費衝鋒槍與萬元現金",
        "reward": "獨特軍用衝鋒槍 Crabshack VF5 ＋ 近 $10,000 現金",
        "codes": ["CLEAVES", "0072", "0212"],
        "steps": [
            {"k": "s1", "t": "第 1 章即可前往 Pelican Valley 西南廢棄螃蟹研究站通電",
             "d": "開船或涉水抵達研究站，先拉開屋外的配電箱恢復電力。"},
            {"k": "s2", "t": "客廳電腦輸入 CLEAVES 並迎戰巨型變種螃蟹",
             "d": "後房地板下有字條線索，回客廳電腦輸入 **CLEAVES** 查閱日誌；退出電腦畫面立刻觸發巨蟹突襲過場，擊退牠！"},
            {"k": "s3", "t": "開啟電腦旁保險箱（0072）",
             "d": "輸入 **0072** 領現金與船屋門密碼。"},
            {"k": "s4", "t": "沿木棧道到盡頭船屋輸 0212 帶走神裝",
             "d": "開門撿起獨特軍用衝鋒槍 **Crabshack VF5**（永久入庫）與大筆現金贓物袋。"},
        ],
    },
    {
        "id": "sec.fun",
        "cat": "詭異互動",
        "ch": 1,
        "title": "必玩腦洞互動彩蛋合集（瑪利歐方塊・酷狗島・邪教・電動車）",
        "sub": "散落雷奧尼達各地的趣味可互動機關與隱藏過場",
        "reward": "瑪利歐＆路易吉雙帽、酷狗島墨鏡＋$1,218、趣味過場",
        "steps": [
            {"k": "s1", "t": "水車小屋《超級瑪利歐》跳撞方塊拿雙帽",
             "d": "拉莫克斯郡東部破舊水車小屋（附近有冥想點）：先吸屋內桌上的大麻產生幻覺，牆上高處會浮現方塊，爬牆跳撞方塊就會掉出瑪利歐與路易吉兩頂帽子！"},
            {"k": "s2", "t": "水上摩托車酷狗（Cool Dog）秘密狗狗島",
             "d": "在罪惡市外海偶遇戴護目鏡與救生衣、騎水上摩托車的酷狗向你搭訕；上車後**別中途跳船**，牠會載你到秘密狗狗島挖出 $1,218 錢包，翻覆小船旁盒子裡還有墨鏡。"},
            {"k": "s3", "t": "Capri 倉庫邪教五芒星復活儀式",
             "d": "凱利郡 Capri 倉庫內有五芒星與祭壇：在屋外打昏一名路人扛進來放在五芒星中央 → 聽完二樓同伴聲音回一樓時，祭品會渾身是血復活攻擊，用瓦礫堆旁的燃燒瓶燒掉牠才結束！"},
            {"k": "s4", "t": "罪惡戴爾郡最高電塔頂端的「真正復活節彩蛋」",
             "d": "花約 7 分鐘爬上最高電塔頂端，鳥巢裡真的放著彩繪復活節彩蛋；撿起來往樓下全力砸出去會觸發爆笑過場，現場還附設跳傘定點讓你帥氣飛下來。"},
            {"k": "s5", "t": "偷 Coil 電動車反被鎖車送警局",
             "d": "路邊偷開 Coil 牌電動車時，自動駕駛會把車門反鎖直接載你去最近警局（或原地鎖死等警察），想逃只能硬打破車窗爬出去！"},
        ],
    },
]

# 新增實用攻略：特別互動彩蛋與隱藏玩法總覽（與 #/secrets 互補）
SPECIAL_EGGS_NOTE = {
    "slug": "special-eggs",
    "cat": "ref",
    "title": "特別互動彩蛋與隱藏玩法精選",
    "sub": "2002 罪惡都市時空傳送門、後室迷宮、外星人三部曲、下地獄打撒旦、內建 4 款電玩與隱藏電台",
    "badge": "精選",
    "minCh": 1,
    "blocks": [
        "GTA 6 除了 60 多處地圖彩蛋之外，還藏了許多**真正可以進去玩、解謎、打 Boss 甚至穿越異空間**的超狂彩蛋功能！建議直接到「百科 → 特別彩蛋玩法」使用互動清單（可逐站打勾 12 座變電站與海報位置）。",
        {"h": "穿越與異空間系", "l": 2},
        {"ul": [
            "**穿越回 2002《罪惡都市》時空傳送門**：從蘭托礁島 Badger R&D 高塔啟動，不靠快傳／叫車依序走完 12 座 LPL 變電站拼出經典秘技 **LIFE IS PASSING ME BY**（按鍵序 **D, D, •, A, •, A, A, A, •, W, D, W**），收到簡訊「U-235 REACTOR2 19-06」後於 19:00～06:00 到 T.H. 發電廠 2 號反應爐拉桿，即可穿越進 PS2 像素版 Malibu Club，雙主角永久解鎖湯米藍色夏威夷襯衫 ＋ American Glory 機車（記得去改車廠登記或停自家車庫）。",
            "**米爾港貨櫃「後室（Backrooms）」迷宮**：序章後就能去拉莫克斯郡米爾港北邊工地，走進敞開橘色貨櫃碰桌上「???」跌進漂浮貨櫃與無缺氧淹水隧道，破關永久加耐力。",
            "**外星人三部曲（UFO 綁架 → 夢境 → 營救外星人）**：第 2 章起凌晨 2 點後單人去凱利郡暗路找開門閃燈空車被綁架 → 該主角回家狂睡進飛船惡夢記下專屬隨機 4 碼密碼 → 去 Pelican Valley 沼澤廢棄工地翻牆救出外星人，雙主角生命、耐力、專注全數永久強化！",
            "**蓋爾霍恩港「下地獄打撒旦」**：第 2 章起午夜 00:00～04:00 找北側「Welcome to the Hellhole」亮紅燈車庫，跟兩名金屬樂迷友善聊天、上廂型車並按住 ⟦L2⟧ 凝視營火直墜地獄打撒旦，拿傳奇霰彈槍 **Hellspawn Comshot 12**、上衣與刺青。",
        ]},
        {"h": "內建電玩、隱藏電台與恐怖逃生", "l": 2},
        {"ul": [
            "**4 款內建可玩遊戲（獎盃〈Stick Fiddler〉＋100%）**：客廳電視 JoySystem 有《Tenebrae Lux》（完整 4 關黑白獨立解謎＋11 張筆記 22 分鐘速通隱藏結局）、《Street Trash III》與《Time Jackers: Rewind》，街頭機台有《Bang For Your Buck》。",
            "**2 個隱藏電台（計入 100%）**：用手機 WAiNK 掃描海報解鎖《The Vault》（市中心夜店 1 張）與 Kodak Black 主持的《The Sniper of La Perle》（La Perle 3 間店＋第 3 章 Jack of Hearts 二樓錄音室共 4 張）。",
            "**海德島《奪魂鋸》獵殺生存戰**：單人上北拉莫克斯郡海德島被套炸彈項圈，撿霰彈槍開專注反殺裝甲獵人，拿獨特狙擊槍 **Island Poacher FF-50** 與高額現金。",
            "**Marbelle 飯店《沉默之丘》驚魂**：從罪惡市 Crosstown 廢棄飯店後門入內上樓看全城濃霧，屋頂拿密碼 **955214** 開一樓保險箱拿稀有 Crowex 名錶。",
            "**巨型變種螃蟹研究站**：第 1 章就能去 Pelican Valley 通電、電腦輸 **CLEAVES**、擊退巨蟹開 **0072** 與 **0212**，免費帶走獨特衝鋒槍 **Crabshack VF5** 與近 $10,000。",
        ]},
    ],
}

# 新增實用攻略：各章免費獨特武器與開荒神裝（整合自實測攻略與影片）
EARLY_WEAPONS_NOTE = {
    "slug": "early-weapons",
    "cat": "farm",
    "title": "免費獨特武器與開荒神裝",
    "sub": "免花冤枉錢買槍：撿起即永久解鎖，隨時可在武裝國度武器櫃免費領回",
    "badge": "實用",
    "minCh": 1,
    "blocks": [
        "遊戲裡的**獨特／傳奇武器**只要撿過一次就會永久解鎖，之後就算丟掉或換章，隨時都能在武裝國度（Ammu-Nation）的武器櫃免費取回，開荒期非常值得先繞去撿齊。",
        {"h": "第 1 章就能免費撿的開荒神裝", "l": 2},
        {"ul": [
            "**Assassin Nipper .38（消音手槍）**：從蘭托礁島開船往西南到 Permit Keys 最東南狹長小島，爬上擱淺木船開啟甲板中央艙門取得。有消音器，建議第一個去撿，打據點超好用。",
            "**Smuggler Gorse 425（霰彈槍）**：順路往北開到 Permit Keys 最北端小島岸邊，在傾斜走私船旁的沙地上直接撿起（晚上開手電筒比較好找）。",
            "**Swamp Bait Akulus 左輪 ＋ Cruel Huntsman's SM-69 狙擊槍**：開船到 Pelican Valley 沼澤中的廢棄木屋，血跡地板上拿左輪、後廊拿狙擊槍與子彈（小心沼澤鱷魚）。",
            "**Crabshack VF5 軍用衝鋒槍 ＋ $10,000**：Pelican Valley 西南廢棄螃蟹研究站。屋旁電箱通電 → 客廳電腦輸 **CLEAVES**（逃過巨蟹突襲）→ 保險箱輸 **0072** → 木棧道盡頭船屋門輸 **0212**，免費帶走獨特衝鋒槍與 $10,000 贓物袋。",
            "**Conspiracist Type 9 衝鋒手槍 ＋ 免費火箭筒**：完成〈打造新生活〉後，到 Balsero 廢車場找滿是天線與衛星盤的露營車，開地板暗門下地下碉堡，一次拿獨特衝鋒手槍、**Hauners H-AT 火箭筒（附 4 發火箭）**與手榴彈。",
            "**Kingfishers W-22（消音瞄鏡步槍）**：濕人灣（Wetman Bay）中島釣魚棚屋翠鳥幫據點（高警戒，建議開船並帶消音手槍），清完敵人後在靠水小屋桌上的武器箱取得。",
            "**Drug Mule KZ-59（突擊步槍）**：Riquezas Keys 北岸水面找漂浮毒品袋，潛入水底沉沒快艇下方撿起。",
            "**Turnt Nipper .38（獨特手槍）**：瑪麗安娜郡卡普里島 Bobcat Bight 岸邊松樹上掛著一台墜毀動力傘，開槍打斷繩索等它掉下來撿（無戰鬥）。",
            "**Donnie's H&L .38（會錯過！）**：第 1 章任務〈消失的老唐〉要你銷毀唐尼的車之前，務必先開後車廂拿走這把左輪，炸掉車就拿不回來了。",
        ]},
        {"h": "第 2 章推薦免費獨特武器", "l": 2},
        {"ul": [
            "**Hunter's Laird 350（獵用狙擊槍＋3% 專注）**：哈姆雷特（Hamlet）南方靠近草河沼澤的土路遇到兩名獵人，幫他們找回皮卡並送傷患去醫院即可免費獲得（無戰鬥）。",
            "**Marabunta Grande Hobo（霰彈槍＋現金）**：哈姆雷特南方靠近公路的工業倉庫，聽到尖叫聲進去搜房間武器箱，順便拿桌與工具箱現金。",
            "**Killtelligence SM-69（打獵狙擊槍）**：完成〈咖啡時間〉後用傑森看簡訊找布雷特（Bret）接打獵任務免費拿到，打獵拿完美毛皮極好用。",
            "**Hellspawn Comshot 12（傳奇霰彈槍）**：午夜 00:00～04:00 到蓋爾霍恩港北側「Welcome to the Hellhole」亮紅燈車庫跟金屬樂迷進隱藏地獄 Boss 戰擊敗撒旦取得。",
        ]},
        {"h": "第 3 章任務限定（會錯過！）獨特手槍", "l": 2},
        {"ul": [
            "**Gil's Kalinga .50（獨特手槍＋$1,500・會錯過！）**：第 3 章任務〈安全詞〉結尾露西亞練習開保險箱時**切勿提早退出**，依序完成鑽孔→導線→拉開門三步驟即可在保險箱內取得。",
            "**Monty's 1992 Pistol（金色獨特手槍・會錯過！）**：第 3 章任務〈失落環節〉露西亞於槍戰擊倒第一個敵人後，**立刻轉身回原本拍照的房間地板撿取**，推進下去即無法回頭拿。",
        ]},
    ],
}


def _clean_deep(obj, skip_keys=("id", "slug", "url", "i", "map", "href", "tick", "imgBase", "builtOn", "sourceUpdated", "cat", "ch", "m", "see", "covers", "aliases", "code")):
    if isinstance(obj, str):
        return clean_text(obj)
    if isinstance(obj, list):
        out = []
        for item in obj:
            c = _clean_deep(item, skip_keys)
            if isinstance(c, str) and not c:
                continue
            out.append(c)
        return out
    if isinstance(obj, dict):
        return {k: (v if k in skip_keys else _clean_deep(v, skip_keys)) for k, v in obj.items()}
    return obj


def _strip_note_meta_sections(blocks):
    """裁掉筆記尾端的「資料來源」整個區塊、空標題區塊，以及純屬站方編目說明的廢話段落。"""
    out = []
    skipping_level = None
    for b in blocks:
        if isinstance(b, dict) and "h" in b:
            h_txt = b["h"].strip()
            lvl = b.get("l", 2)
            if _DROP_NOTE_HEADINGS.match(h_txt) or re.match(r"^(?:PowerPyx|Game8|GamesRadar).{0,6}的$", h_txt, re.I):
                skipping_level = lvl
                continue
            if skipping_level is not None and lvl <= skipping_level:
                skipping_level = None
        if skipping_level is not None:
            continue
        if isinstance(b, str) and _DROP_NOTE_PARA.search(b):
            continue
        out.append(b)
    return out


def _patch_notes(notes):
    """將實測查證後的結論更新到對應系統筆記，裁掉資料來源尾段，補上防雷分級與推薦設定。"""
    for n in notes:
        n["blocks"] = _strip_note_meta_sections(n.get("blocks", []))
        n.pop("stamp", None)
    by_slug = {n["slug"]: n for n in notes}
    if "endings-guide" not in by_slug:
        idx = next((i + 1 for i, n in enumerate(notes) if n["slug"] == "controls"), 0)
        notes.insert(idx, dict(ENDINGS_SAFE_NOTE))
        by_slug["endings-guide"] = notes[idx]
    if "early-weapons" not in by_slug:
        idx = next((i + 1 for i, n in enumerate(notes) if n["slug"] == "weapons"), len(notes))
        notes.insert(idx, dict(EARLY_WEAPONS_NOTE))
        by_slug["early-weapons"] = notes[idx]
    if "special-eggs" not in by_slug:
        idx = next((i for i, n in enumerate(notes) if n["slug"] == "events"), len(notes))
        notes.insert(idx, dict(SPECIAL_EGGS_NOTE))
        by_slug["special-eggs"] = notes[idx]
    if "controls" in by_slug:
        by_slug["controls"]["blocks"].insert(0, {"ul": [
            "**畫面防暈**：把動態模糊（Motion Blur）調為 **0**、鏡頭晃動（Camera Shake）關掉、鏡頭微晃（Camera Bob）調在 **3～5**，長時間玩舒服很多。",
            "**射擊手感**：鎖定模式選**部分鎖定（Partial Targeting）**、瞄準輔助強度調 **4**，兼顧鎖敵效率與微調爆頭。",
            "**叫出介面**：畫面預設動態隱藏血條與錢，**短按十字鍵下**就會馬上叫出左上三條、小地圖與現金。",
        ]})
        by_slug["controls"]["blocks"].insert(0, {"h": "開局先改這幾項設定（PS5／Xbox）", "l": 2})
    if "money" in by_slug:
        by_slug["money"]["sub"] = "各階段實用賺錢路線、搶劫收益與資金規劃"
    if "endings" in by_slug:
        by_slug["endings"]["sub"] = "最終章結局分歧條件與分歧點存檔說明"
        by_slug["endings"]["blocks"].insert(0,
            "**最好結局實測確認條件**：BuckMe 家庭儲蓄達 **$2,000,000** ＋ 兩人感情滿級「炙熱相伴」 ＋ 兩人犯罪側寫維持低檔（冷靜專業或鐵石心腸） ＋ 拒絕門德茲交易 ＋ 最終選擇「游過去」並及時按下撤離。若感情過低會在〈保護性拘留〉開頭觸發分手路線。")
    if "romance" in by_slug:
        by_slug["romance"]["blocks"].insert(0,
            "**感情會影響結局分支**：保持互動、約會與送禮可把感情升到最高級「炙熱相伴」（最好結局必要條件）；若長期冷落使感情過低，會在第 5 章〈保護性拘留〉開頭觸發分手路線。")
    if "cheats" in by_slug:
        by_slug["cheats"]["title"] = "秘技一覽"
        by_slug["cheats"]["sub"] = "主線破關後才可用，61 組（含立刻拿 $250,000 與切換天氣）"
    if "stats" in by_slug:
        by_slug["stats"]["blocks"].insert(0,
            "**補血規則**：自然回血只會補到血條白線；按住 ⟦L1⟧＋⟦□⟧（Xbox：LB＋X）吃**喪必斯**可越過白線繼續回血（最多帶 5 瓶，短時間連吃效果會暫時減弱）。粉紅愛心食物補血、橘色愛心食物暫時加血量上限、睡覺補滿。")
    if "events" in by_slug:
        for b in by_slug["events"]["blocks"]:
            if isinstance(b, dict) and b.get("h") == "本站還沒核對的":
                b["h"] = "其他罕見隨機事件"
    for n in notes:
        meta = NOTE_META.get(n["slug"], {"minCh": 1})
        n["minCh"] = meta["minCh"]
        if meta.get("spoilerNote"):
            n["spoilerNote"] = meta["spoilerNote"]


def _patch_codex(codex):
    """修訂圖鑑、彩蛋與 HUD 中已查證的項目，並清理分類名稱成台灣用語。"""
    for g in codex.get("groups", []):
        for c in g.get("cats", []):
            if c.get("slug") == "cheat":
                c["name"] = "秘技"
    for grp in codex.get("hud", []):
        for it in grp.get("items", []):
            if "喪必斯" in it.get("n", "") or "愛心條" in it.get("n", ""):
                it["do"] = "躲掩體會自動回血到白線；越過白線要按住 ⟦L1⟧ 再按 ⟦□⟧（Xbox：LB＋X）吃喪必斯（最多帶 5 瓶，連吃效果會暫時減弱），或吃粉紅愛心食物、回家睡覺回滿。"
            if it.get("tag") and "還沒確認" in it["tag"]:
                it.pop("tag", None)
    # 補齊已查證的重大互動彩蛋（2002 罪惡都市傳送門、撒旦 Boss 戰、沉默之丘飯店與 2 個隱藏電台）
    existing_egg_ids = set()
    for grp in codex.get("eggs", []):
        for it in grp.get("items", []):
            existing_egg_ids.add(it.get("id"))
            eid = it.get("id")
            if eid == "egg.vice-city-portal":
                it["gift"] = "湯米藍色夏威夷襯衫（雙主角）＋ American Glory 限定機車"
                it["a"] = (
                    "用傑森從蘭托礁島 Badger R&D 高塔頂端撥電源桿並按按鈕啟動 → 全程禁止快傳／叫車／切換角色／死亡被捕，依序造訪 12 座 LPL 變電站輸入 PS2 經典秘技 LIFE IS PASSING ME BY（依序 L:D → iF:D → Ei:• → S:A → P:• → A:A → Ss:A → iN:A → G:• → Me:W → B:D → Y:W）→ 收到簡訊「U-235 REACTOR2 19-06」後，於 19:00～06:00 到 Turtle Head 電廠 2 號反應爐拉桿進入 PS2 像素版 2002 Malibu Club！詳細 12 站位置與逐站打勾清單見「百科 → 特別彩蛋玩法」。"
                )
            elif eid == "egg.malibu-club-tv":
                it["a"] = "這就是「回到 2002 年罪惡都市傳送門」的起點（Badger R&D 高塔頂端）：把牆上電源撥到 ON 再按對面按鈕，舊電視會閃現 Malibu Club 標誌並響起 2002 經典音效，接著即可依序跑 12 座 LPL 變電站開啟傳送門。"
            elif eid == "egg.satan-hell":
                it["gift"] = "獨特霰彈槍 Hellspawn Comshot 12 ＋ 地獄上衣 ＋ 限定刺青"
                it["a"] = "第 2 章起於午夜 00:00～04:00 前往蓋爾霍恩港北側紅漆寫著「Welcome to the Hellhole」的轉角屋；車庫敞開亮紅光放重金屬時，按 ⟦L2⟧／LT 與 Beelzebub、Dave 友善對話 → 搭朋友的廂型車到林間營火 → 按住 ⟦L2⟧／LT「凝視火焰」墜入地獄擊敗撒旦，領取獨特霰彈槍 Hellspawn Comshot 12、Circles of Hell 上衣與刺青。"
            elif eid == "egg.marbelle-hotel":
                it["n"] = "Marbelle 飯店的沉默之丘彩蛋"
                it["gift"] = "Crowex Ambassador 'Breakfast' 收藏名錶＋現金"
                it["a"] = "罪惡市 Crosstown 南側 NW 8th St 廢棄飯店，從後門進入。一樓保險箱先略過，上樓進自動打開的房門觸發熄燈、血紅符號與詭異低語；踹門上屋頂可看見整座罪惡市籠罩濃霧，地上舊紙條圈著保險箱密碼 **955214**，回一樓開啟拿名錶與現金。"
    for grp in codex.get("eggs", []):
        if "電台" in grp.get("region", ""):
            if "egg.radio-vault" not in existing_egg_ids:
                grp["items"].append({
                    "n": "隱藏電台《The Vault》（地下浩室／電子）",
                    "id": "egg.radio-vault",
                    "en": "Secret Radio Station: The Vault",
                    "cat": "隱藏地點",
                    "gift": "永久解鎖電台（計入 100%）",
                    "a": "到罪惡市市中心 The Vault 夜店入口上樓梯，長按 ⟦↑⟧ 開手機 WAiNK 相機對準售票亭與 ATM 左側的紅粉海報按 ⟦R1⟧／RB 掃描即可解鎖，車上與耳機皆可播。",
                })
            if "egg.radio-laperle" not in existing_egg_ids:
                grp["items"].append({
                    "n": "隱藏電台《The Sniper of La Perle》（22 首精選）",
                    "id": "egg.radio-laperle",
                    "en": "Secret Radio Station: The Sniper of La Perle",
                    "cat": "隱藏地點",
                    "gift": "永久解鎖 Kodak Black 電台（計入 100%）",
                    "a": "用手機 WAiNK 掃描 4 張海報：La Perle 的 Aunt Zola's Soul Food（收銀檯旁軟木板）、TWA Ponya Tattoo（門口右轉小桌）、Drip Drops 服飾店（結帳櫃檯），以及第 3 章 Crosstown 的 Jack of Hearts 二樓錄音室控制室桌扇旁；掃齊後於電台 On Demand 與耳機永久解鎖。",
                })
            break


def process_guide(guide: dict) -> dict:
    """套用查證修訂、移除外站日記／作者公告、注入各章無回頭點／密碼速查／必做清單／無劇透結局與特別彩蛋，並全量轉為台灣用語。"""
    guide["intro"] = []
    guide["notices"] = []
    guide["sources"] = []

    ponr_ids = {v["m"] for v in CHAPTER_PONR.values()}
    for ch in guide.get("chapters", []):
        if ch["no"] in CHAPTER_PONR:
            ch["ponr"] = dict(CHAPTER_PONR[ch["no"]])
        for m in ch.get("missions", []):
            ov = MISSION_OVERRIDES.get(m["id"])
            if ov:
                for k, v in ov.items():
                    m[k] = list(v) if isinstance(v, list) else v
            m.pop("aka", None)
            if m["id"] in MISSION_TODOS:
                m["todo"] = list(MISSION_TODOS[m["id"]])
            if m["id"] in ponr_ids:
                m["ponr"] = 1

        for sec in ch.get("info", []):
            for r in sec.get("rows", []):
                if r.get("n") == "搭好的整套衣服可以存起來嗎" or "Saved Outfits" in r.get("a", ""):
                    r["a"] = "可以，在住處衣櫃「Saved Outfits」按 ⟦△⟧（Xbox：Y）最多存 10 套；個人車後車廂可放 5 套。"

    _patch_notes(guide.get("notes", []))
    guide["checklists"] = CHAPTER_CHECKLISTS
    guide["codes"] = SAFE_DOOR_CODES
    guide["endingGuide"] = ENDING_GUIDE
    guide["secrets"] = SPECIAL_SECRETS
    guide = _clean_deep(guide)
    return guide


def process_codex(codex: dict) -> dict:
    """清理圖鑑、彩蛋、HUD 與更新紀錄的外站字眼並標準化為台灣用語。"""
    _patch_codex(codex)
    codex_skip = ("id", "slug", "url", "i", "map", "href", "tick", "imgBase", "builtOn", "sourceUpdated", "ch", "m", "see", "covers", "aliases", "code")
    codex = _clean_deep(codex, skip_keys=codex_skip)
    return codex
