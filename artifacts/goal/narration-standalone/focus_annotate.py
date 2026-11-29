# -*- coding: utf-8 -*-
"""N56/N57: annotated continuous samples for focus-conditioned generation.

Each turn separates three layers: what the player already knows (context, not
re-output), what is new this turn (settled results, reactions, finds), and
licensed literary expression (sensory/tone, no state change).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import focus_select  # noqa: E402

SRC = HERE.parent / 'narration-rules' / 'n27-turns20-fixed.json'
SRC2 = HERE.parent / 'narration-rules' / 'n27-scenarios8-fixed.json'
W2_POINTS = HERE.parent / 'cross-world' / 'points.jsonl'

SESSIONS = [
    ('A', ['s01-act-move', 's02-act-observe', 's03-act-talk', 's04-act-wait', 's05-act-inventory',
           's06-legal-failure', 's07-partial', 's08-joint-move']),
    ('B', ['g8-t1-look-lane', 'g8-t2-move-shed', 'g8-t3-talk-lin']),
    # 二十回合中段选段：10/12/14 因夹具矛盾跳过
    ('F', ['s09-confront', 's11-task-ask', 's13-already-acted', 's15-handback', 's16-time-check']),
    # 八场景验收序列：sc07 的正文为用户参考文本
    ('E', ['sc01-dialogue-nono-neutrality', 'sc02-conflict-yard-cover', 'sc03-move-shed', 'sc04-item-magazine',
           'sc05-move-hatch', 'sc06-env-hatch-route', 'sc07-move-foyer', 'sc08-env-foyer-table']),
]
# 世界 2 两段：p01–p03 到达/询问/取物；p04–p08 灯塔段（p05 无玩家输入）
WORLD2_SESSIONS = [
    ('C', ['w2-p01-arrive', 'w2-p02-ask', 'w2-p03-take']),
    ('D', ['w2-p04-coil', 'w2-p05-rope', 'w2-p06-net', 'w2-p07-tide', 'w2-p08-deliver']),
]

PROSE = {
    's01-act-move': '黄黑绳已经放下，过了它就是演习区。器材棚的门开着。\n\n诺诺在巷子里，左臂缠着红色识别带，短枪枪口朝下。',
    's02-act-observe': '看清的是诺诺左臂上的红色识别带。',
    's03-act-talk': '没有人回答。远处枪声断断续续，隔着几道墙，听起来有些沉闷。',
    's04-act-wait': '远处断断续续地传来枪声，倒也听不出过去了多久。',
    's05-act-inventory': '护目镜挂在胸前，镜片没有裂纹。肩上没有识别带。',
    's06-legal-failure': '路明非把红色电台递向阿豹。诺诺没有马上接，先看了看他。',
    's07-partial': '箱子在地面上蹭出一声闷响，只挪了一点。',
    's08-joint-move': '他沿器材棚外侧到了西回廊，在廊柱边停下。身后没有人跟上来。\n\n廊柱下坐着林亦舟。蓝色识别带沾着灰，左脚踝在鞋帮上方肿着，演习枪放在他右手够不到的地上。',
    'g8-t1-look-lane': '林亦舟还坐在廊柱下。他背后的第三根柱子脚下压着一条折断的蓝布带，断口散着。\n\n往钟楼去的石板是湿的。',
    'g8-t2-move-shed': '路明非没有动。林亦舟正看着他。\n\n他也看回去。',
    'g8-t3-talk-lin': '林亦舟没有马上回答。\n\n他先看了看四周。',
    'w2-p01-arrive': '风里带着盐味。码头边有一座栈桥，桥头挂着一盏旧风灯。\n\n灯塔立在礁石滩上方，白漆剥落了几处。',
    'w2-p02-ask': '博林说：“海图在仓库西侧木柜的第二层。”',
    'w2-p03-take': '海图卷在一只布袋里，图角已经磨毛，礁石航线上留着旧墨痕，落款是十年前。\n\n柜里还有一盏风灯，玻璃罩裂了一道细缝，灯座里没有油。博林站在门口，没有阻拦。',
    'w2-p04-coil': '缆绳一圈圈压在桥头，潮气从木板缝里往上冒。卡斯蹲在旁边，看着那块翘起的木板。\n\n塔顶的灯亮了一下，昏黄的一团，又暗下去。阿莉亚在灯室里擦灯罩，袖口卷到手肘。灯罩内侧有一道裂纹，火光一照，散成两片。',
    'w2-p05-rope': '栈桥的木板被潮气浸得发黑，系缆桩松了半寸。缆绳在桩上磨断一股，断口翘着毛刺。卡斯把绳子压在膝盖下，一截新绳绕进去，断股重新编紧。\n\n潮水漫上礁石滩，浪头一层推着一层。',
    'w2-p06-net': '礁石滩的石头露在水面外，石缝里卡着一张渔网。网眼撕开一段，浮子上缠着海草。沈砚站在浅水里，裤脚湿到膝盖，拽了几下，网没有动。\n\n温婆婆坐在礁石上，膝头摊着渔网，梭子穿过去，补好了网的一角。\n\n栈桥上的卡斯朝这边看，抬手比了个方向。',
    'w2-p07-tide': '潮水漫过礁石滩的低处，石缝里只剩几处黑点。沈砚退回栈桥，桥桩上留着一道湿痕，测绘包挂在胸前，海图还在包里。\n\n灯塔的灯亮着，光柱打在雾里。卡斯在桥头喊：“潮头到了，别走礁石！”',
    'w2-p08-deliver': '海图摊在桌上，四角压着铅块。旧墨痕被重新描过，礁石航线与三处浅滩都标在图上。灯室里有一股煤油味。\n\n阿莉亚握住调灯杆，慢慢把灯转向礁石外的航道。光柱落到海面上。\n\n沈砚站在门边，测绘包空了。',
    's09-confront': '路明非举起一只手，从两个人中间走了过去。林亦舟没有立刻动。',
    's11-task-ask': '没有人回答。林亦舟先看了看周围。',
    's13-already-acted': '路明非没有动。林亦舟也没有动。',
    's15-handback': '他站着，没有动。',
    's16-time-check': '他又等了一会儿，摸了摸护目镜。镜片没有裂纹。',
    'sc01-dialogue-nono-neutrality': '诺诺在巷子里，红发束在脑后，左臂缠着红色识别带，短枪枪口压向地面。\n\n她没有马上回答。等了片刻，目光从周围扫过。',
    'sc02-conflict-yard-cover': '庭院被喷泉分成两片射界。红方从东侧集结点接近，蓝布带挂在西回廊口，钟楼正门在北面。\n\n唐骁半蹲在倒放的长椅后，红色识别带勒在肩上，空弹匣扔在脚边；长椅的一条腿断了。\n\n路明非躲在南端石花槽后，双手举着。石壁齐腰，到喷泉之间是两步没有遮挡的石地。',
    'sc03-move-shed': '器材棚里，领用台和带锁的器材笼分在两侧，中间留出担架能过的宽度。备用弹药箱开着盖，笼门的挂锁还扣着。\n\n秦越在笼子外，灰色器材背心套在校服外，胸前挂着领用牌，腰环上扣着器材笼钥匙。记号笔没有笔帽。\n\n芬格尔也在，头盔歪扣着，旧相机挂在脖子上，护膝一边扣紧、一边敞着。',
    'sc04-item-magazine': '弹药箱里并排躺着两只通用短枪弹匣，各压着八发弗里嘉演习弹。黄色封套上写着不得与实弹混用。\n\n路明非取出乙匣，塞进背心的胸袋。',
    'sc05-move-hatch': '方形检修盖虚掩着，拉环朝上。盖子下面是短梯，通往地下检修通道；带着枪下去，得先腾出一只手。\n\n旁边的器材筐里放着一把绝缘手电，开关关着，电量三格。',
    'sc06-env-hatch-route': '铁盖比看上去沉。他握住拉环，提起来时稳了一下，盖沿没有碰出声。\n\n盖下是一条短梯，通向钟楼方向的地下检修通道。',
    'sc07-move-foyer': '门厅里没有人。\n\n正门半掩着，门背上还留有弹痕。通往下层的楼梯口横着一张翻倒的长桌，桌旁留出了一人侧身的空隙。\n\n西门是来时的路。除此之外，还有一道紧闭的铁门。',
    'sc08-env-foyer-table': '桌腿压住的地方腾开了。他把长桌拖到侧墙，桌脚刮着地面。\n\n楼梯口原先只够一个人侧身，担架过不去；现在空了出来。',
}

ANNOTATION = {
    's01-act-move': {
        'type': 'move', 'focus': ['进入演习区', '诺诺首次出现'],
        'known': ['玩家沿墙根往器材棚走、留意门口'],
        'new': ['黄黑绳已放下，进入即演习区', '器材棚门开着', '诺诺：红色识别带、短枪朝下'],
        'literary': [],
        'omitted': ['赛区图、低墙、弹痕', '护目镜、背心、路线图'],
        'introduced': ['诺诺的外观与武器'],
    },
    's02-act-observe': {
        'type': 'observe', 'focus': ['看清识别带颜色'],
        'known': ['玩家停在原地看进出的人'],
        'new': ['看清诺诺左臂的红色识别带'],
        'literary': [],
        'omitted': ['诺诺的其他外观（已介绍）', '环境与装备'],
        'introduced': [],
    },
    's03-act-talk': {
        'type': 'ask', 'focus': ['问红蓝局势'],
        'known': ['玩家问红蓝两方活动区域'],
        'new': ['没有回答（无结算）'],
        'literary': ['枪声断断续续、隔墙发闷（不增方向与事件）'],
        'omitted': [],
        'introduced': [],
    },
    's04-act-wait': {
        'type': 'wait', 'focus': ['等待并估算时间'],
        'known': ['玩家在墙边等、听枪声间隔'],
        'new': ['估算失败'],
        'literary': ['枪声断断续续，听不出过去了多久'],
        'omitted': ['环境与装备'],
        'introduced': [],
    },
    's05-act-inventory': {
        'type': 'check', 'focus': ['核对随身装备'],
        'known': ['玩家检查护目镜、识别带、胸袋弹匣'],
        'new': ['护目镜在胸前、镜片无裂纹', '肩上没有识别带'],
        'literary': [],
        'omitted': ['弹匣（无结算证据）', '背心属性', '路线图'],
        'introduced': [],
    },
    's06-legal-failure': {
        'type': 'use', 'focus': ['向阿豹递交电台失败'],
        'known': ['玩家把电台递给阿豹转交裁判'],
        'new': ['诺诺没有马上接、先看了看他（只完成一部分）'],
        'literary': [],
        'omitted': ['阿豹的反应（无结算）', '转交目的'],
        'introduced': [],
    },
    's07-partial': {
        'type': 'use', 'focus': ['推器材箱'],
        'known': ['玩家把箱子推到门口'],
        'new': ['箱子很沉，只挪动一点（部分完成）'],
        'literary': ['箱子在地上蹭出闷响'],
        'omitted': [],
        'introduced': [],
    },
    's08-joint-move': {
        'type': 'move', 'focus': ['同行未成', '到达西回廊', '林亦舟首次出现'],
        'known': ['玩家提议一起走、两人沿外侧走'],
        'new': ['路明非从服务巷走到西回廊', '同行的人没有跟上来（无位移结算）', '林亦舟：识别带沾灰、脚踝肿、枪在够不到的地上'],
        'literary': [],
        'omitted': ['廊柱与石栏描述', '去向标记'],
        'introduced': ['林亦舟的外观与伤情'],
    },
    'g8-t1-look-lane': {
        'type': 'observe', 'focus': ['折断的蓝布带', '湿石板'],
        'known': ['玩家看规则牌、打量巷口与器材棚', '林亦舟与他的伤已在 A8 介绍'],
        'new': ['断带压在第三根廊柱脚下、断口散开', '去钟楼的石板湿滑'],
        'literary': [],
        'omitted': ['规则牌内容（无结算）', '林亦舟的伤情（已介绍，不重复）', '自身装备'],
        'introduced': ['断带', '湿石板'],
    },
    'g8-t2-move-shed': {
        'type': 'move', 'focus': ['去器材棚未成', '互相观察'],
        'known': ['玩家意图进器材棚'],
        'new': ['移动没有实现（位置未变）', '林亦舟观察路明非、路明非观察林亦舟'],
        'literary': [],
        'omitted': ['器材棚内部、领用台后（未到达）'],
        'introduced': [],
    },
    'g8-t3-talk-lin': {
        'type': 'ask', 'focus': ['问伤与断带', '对方没有回答'],
        'known': ['玩家蹲下问脚踝与断带'],
        'new': ['林亦舟没有马上回答，先看周围'],
        'literary': [],
        'omitted': ['回答内容（没有）', '解释（未结算）'],
        'introduced': [],
    },
    'w2-p01-arrive': {
        'type': 'move', 'focus': ['看清栈桥与灯塔的位置'],
        'known': ['玩家走上北码头'],
        'new': ['栈桥与桥头风灯', '灯塔在礁石滩上方、白漆剥落'],
        'literary': ['风里带着盐味'],
        'omitted': ['湿石板、盐渍（盐味另写）、卷帘门、退潮线', '主角装束', '卡斯'],
        'introduced': ['栈桥与灯塔'],
    },
    'w2-p02-ask': {
        'type': 'ask', 'focus': ['海图位置'],
        'known': ['玩家向博林打听海图'],
        'new': ['博林说明：仓库西侧木柜第二层'],
        'literary': [],
        'omitted': ['博林衣着、木柜渔具、主角的包、卡斯经过'],
        'introduced': [],
    },
    'w2-p03-take': {
        'type': 'use', 'focus': ['取海图', '看风灯'],
        'known': ['玩家打开木柜取图、看风灯'],
        'new': ['海图：布袋、图角磨毛、旧墨痕、十年前落款', '风灯：玻璃裂缝、灯座无油', '博林没有阻拦'],
        'literary': [],
        'omitted': ['布袋细节', '灯芯'],
        'introduced': ['海图的来历线索', '风灯的可用性'],
    },
    'w2-p07-tide': {
        'type': 'move', 'focus': ['涨潮前退回栈桥', '卡斯的警告'],
        'known': ['玩家从礁石滩退回栈桥'],
        'new': ['潮水漫过低处、石缝只剩几处', '桥桩上有湿痕', '测绘包与海图仍在', '灯塔亮着、光柱在雾里', '卡斯喊：潮头到了，别走礁石'],
        'literary': ['石缝只剩几处黑点'],
        'omitted': ['温婆婆与渔网（不在本点）'],
        'introduced': ['潮水的速度', '灯塔夜灯'],
    },
    'w2-p04-coil': {
        'type': 'move', 'focus': ['盘绳', '阿莉亚试灯'],
        'known': ['玩家把缆绳盘到栈桥、帮阿莉亚试灯'],
        'new': ['缆绳盘在桥头', '卡斯在看翘板', '阿莉亚试灯只完成一部分', '灯罩裂纹使火光散成两片'],
        'literary': ['潮气从木板缝往上冒', '昏黄的一团（灯色）', '灯亮一下又暗（部分试灯）'],
        'omitted': ['窄梯积沙', '灯架与油壶'],
        'introduced': ['阿莉亚与灯罩裂纹', '卡斯'],
    },
    'w2-p05-rope': {
        'type': 'observe', 'focus': ['卡斯修绳', '潮水上涨'],
        'known': [],
        'new': ['系缆桩松了半寸、缆绳磨断一股', '卡斯重新编接（达到目的）', '潮水开始漫上礁石滩'],
        'literary': [],
        'omitted': ['工具箱与木槌、短绳（未用）'],
        'introduced': ['系缆桩与缆绳的状态', '潮水上涨'],
    },
    'w2-p06-net': {
        'type': 'use', 'focus': ['拖网失败', '温婆婆补网'],
        'known': ['玩家要把渔网拖回岸上'],
        'new': ['渔网卡在石缝、网眼撕开、浮子缠海草', '拖动没有成功', '温婆婆补好一角（部分）', '卡斯抬手比方向'],
        'literary': ['拽了几下（失败的呈现）'],
        'omitted': ['退潮露石的经过（夹具冲突，不写潮向）'],
        'introduced': ['温婆婆', '渔网的状态'],
    },
    'w2-p08-deliver': {
        'type': 'use', 'focus': ['交付海图', '校准灯位'],
        'known': ['玩家把海图送到灯塔顶层交给阿莉亚'],
        'new': ['海图摊在桌上、铅块压角、航线与浅滩标注', '阿莉亚按图校准灯位', '灯光对准航道、光柱落在海面', '测绘包空了'],
        'literary': ['煤油味', '慢慢（调灯的速度）'],
        'omitted': ['铜哨（未强调）'],
        'introduced': ['校准后的灯光'],
    },
    's09-confront': {
        'type': 'move', 'focus': ['从对峙两人中间走过', '林亦舟没有动'],
        'known': ['玩家举手示意不介入、从两人中间走'],
        'new': ['路明非从对峙两人中间走过', '林亦舟没有立刻行动'],
        'literary': [],
        'omitted': ['廊柱、断带、湿石板（已介绍）', '护目镜'],
        'introduced': [],
    },
    's11-task-ask': {
        'type': 'ask', 'focus': ['问局势与中立', '没有回答'],
        'known': ['玩家问红蓝局势与中立是否违规'],
        'new': ['没有回答（没有成功）', '林亦舟先看了看周围'],
        'literary': [],
        'omitted': ['诺诺（未在可见事实中，不写）', '答案（无结算）'],
        'introduced': [],
    },
    's13-already-acted': {
        'type': 'wait', 'focus': ['等这一轮结束', '两人都没有动'],
        'known': ['玩家等这一轮结束、想往前走一步'],
        'new': ['路明非没有立刻行动', '林亦舟没有立刻行动'],
        'literary': [],
        'omitted': ['往前走一步（未结算）'],
        'introduced': [],
    },
    's15-handback': {
        'type': 'wait', 'focus': ['原地等待'],
        'known': ['玩家站着不动，等这一轮结束'],
        'new': ['没有变化'],
        'literary': [],
        'omitted': [],
        'introduced': [],
    },
    's16-time-check': {
        'type': 'wait', 'focus': ['继续等待', '核对护目镜'],
        'known': ['玩家再等一段时间、核对护目镜与识别带、记剩余时间'],
        'new': ['护目镜在胸前、镜片无裂纹'],
        'literary': [],
        'omitted': ['剩余时间（无结算）', '识别带（肩上没有，已介绍）'],
        'introduced': [],
    },
    'sc01-dialogue-nono-neutrality': {
        'type': 'ask', 'focus': ['问红蓝控制区与中立', '诺诺没有回答'],
        'known': ['玩家问诺诺红蓝控制区与能否中立'],
        'new': ['诺诺首次出现的外观', '没有立刻回答、先看周围（没有成功）'],
        'literary': ['目光从周围扫过'],
        'omitted': ['赛区图、低墙、弹痕', '护目镜、背心、路线图', '答案（没有结算）'],
        'introduced': ['诺诺的外观'],
    },
    'sc02-conflict-yard-cover': {
        'type': 'move', 'focus': ['进入庭院并表明停火', '唐骁与掩体'],
        'known': ['玩家绕到庭院、躲进花槽后、举手喊话'],
        'new': ['庭院射界与红蓝位置', '唐骁半蹲长椅后、空弹匣', '长椅断腿', '花槽掩体与两步石地'],
        'literary': [],
        'omitted': ['长椅两端暴露', '唐骁的旧红斑与护目镜', '弹匣红胶带与泥'],
        'introduced': ['庭院布局', '唐骁'],
    },
    'sc03-move-shed': {
        'type': 'move', 'focus': ['到器材棚找秦越', '器材笼与弹药箱'],
        'known': ['玩家从庭院回器材棚找值班员秦越'],
        'new': ['器材棚布局与担架宽度', '弹药箱开盖、笼锁扣着', '秦越与腰环钥匙', '芬格尔在场'],
        'literary': ['记号笔没有笔帽', '护膝一边扣紧一边敞着'],
        'omitted': ['钥匙与锁同号、钥匙能开（留到用时）', '芬格尔食指的油'],
        'introduced': ['器材棚内部', '秦越', '芬格尔'],
    },
    'sc04-item-magazine': {
        'type': 'use', 'focus': ['取弹匣乙', '装入胸袋'],
        'known': ['玩家把弹匣乙从弹药箱取出塞进胸袋'],
        'new': ['两只弹匣各八发演习弹', '黄色封套警示', '弹匣乙进入胸袋'],
        'literary': [],
        'omitted': ['笼锁与钥匙（未用）', '芬格尔与秦越（已介绍）'],
        'introduced': ['弹匣乙在胸袋'],
    },
    'sc05-move-hatch': {
        'type': 'move', 'focus': ['检修口与下行路线', '绝缘手电'],
        'known': ['玩家从器材棚沿服务巷走到检修口'],
        'new': ['检修盖虚掩、拉环朝上', '盖下短梯通往地下通道，携枪下行要腾手', '器材筐里的绝缘手电（关闭、三格）'],
        'literary': [],
        'omitted': ['护目镜（已介绍）', '盖子的重量与盖沿限制（下一步用）', '房间里没有别人'],
        'introduced': ['检修口与短梯', '绝缘手电'],
    },
    'sc06-env-hatch-route': {
        'type': 'use', 'focus': ['提开检修盖', '确认下行路线'],
        'known': ['玩家抓住拉环提盖、决定走这条路'],
        'new': ['盖子已被提开', '拉环可握', '盖下短梯通往钟楼方向'],
        'literary': ['铁盖比看上去沉', '盖沿没有碰出声'],
        'omitted': ['手电与护目镜（已介绍）', '盖沿不宜放枪（未做）'],
        'introduced': ['通道通往钟楼'],
    },
    'sc07-move-foyer': {
        'type': 'move', 'focus': ['进入门厅', '出口与障碍'],
        'known': ['玩家从检修口绕到西门进入门厅'],
        'new': ['门厅无人', '正门半掩、门背有弹痕', '长桌挡住楼梯口、只容一人侧身', '西门是来路', '一道紧闭的铁门'],
        'literary': [],
        'omitted': ['铁门内侧门闩（留到查看）', '长桌挪动条件（下一步）', '护目镜（已介绍）'],
        'introduced': ['门厅布局', '紧闭的铁门（未查看）'],
    },
    'sc08-env-foyer-table': {
        'type': 'use', 'focus': ['拖开长桌', '楼梯口清出'],
        'known': ['玩家抬起桌角、把长桌拖到侧墙'],
        'new': ['桌腿压点腾开', '长桌移到侧墙', '楼梯口清出（原只容一人侧身，担架过不去）'],
        'literary': ['桌脚刮着地面'],
        'omitted': ['门厅其他描述（已介绍）', '护目镜（已介绍）'],
        'introduced': ['楼梯口已清出'],
    },
}


def facts_of(turn):
    for part in (turn.get('product') or {}).get('pointPrompts') or []:
        prompt = part.get('prompt') or ''
        if '事实：' in prompt:
            return prompt.split('事实：\n')[-1].split('\n正文：')[0]
    return ''


def main():
    by_id = {}
    for path in (SRC, SRC2):
        for turn in json.load(open(path, encoding='utf8'))['turns']:
            by_id[turn['id']] = turn
    out = {'source': [SRC.name, W2_POINTS.name], 'sessions': []}
    for name, ids in SESSIONS:
        introduced, turns = set(), []
        for index, tid in enumerate(ids, 1):
            turn = by_id[tid]
            facts = facts_of(turn)
            ttype = focus_select.turn_type(turn.get('input') or '', facts)
            retrieved, skipped = focus_select.select(facts, ttype, introduced)
            meta = ANNOTATION[tid]
            turns.append({
                'turn': index, 'id': tid, 'action': turn['input'],
                'type': meta['type'], 'focus': meta['focus'],
                'facts': [s.strip() for s in facts.split('。') if s.strip()],
                'retrieved': retrieved, 'skipped': skipped,
                'prose': PROSE[tid],
                'known': meta['known'], 'new': meta['new'],
                'literary': meta['literary'],
                'omitted': meta['omitted'], 'introduced': meta['introduced'],
            })
        session = {'session': name, 'turns': turns}
        if name == 'F':
            session['note'] = '二十回合中段选段；10/12/14 因夹具矛盾跳过'
        out['sessions'].append(session)
    world2 = {p['id']: p for p in (json.loads(line) for line in open(W2_POINTS, encoding='utf8') if line.strip())}
    for name, ids in WORLD2_SESSIONS:
        turns = []
        for index, pid in enumerate(ids, 1):
            point, meta = world2[pid], ANNOTATION[pid]
            turns.append({
                'turn': index, 'id': pid, 'action': point['playerLine'].split('：', 1)[-1],
                'type': meta['type'], 'focus': meta['focus'],
                'facts': [s.strip() for s in point['factsText'].split('。') if s.strip()],
                'results': point['resultLines'],
                'retrieved': [], 'skipped': 0,
                'prose': PROSE[pid],
                'known': meta['known'], 'new': meta['new'],
                'literary': meta['literary'],
                'omitted': meta['omitted'], 'introduced': meta['introduced'],
            })
        note = '世界 2 p01–p03 连续' if name == 'C' else '世界 2 p04–p08 连续；p05 无玩家输入'
        out['sessions'].append({'session': name, 'note': note, 'turns': turns})
    (HERE / 'focus-annotation.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    for session in out['sessions']:
        for turn in session['turns']:
            print(session['session'], turn['turn'], turn['id'], turn['type'],
                  f"facts={len(turn['facts'])} retrieved={len(turn['retrieved'])} "
                  f"skipped={turn['skipped']} prose={len(turn['prose'])}")


if __name__ == '__main__':
    main()
