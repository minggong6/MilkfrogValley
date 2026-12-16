"""Two-player copy-the-pose challenge and field reactions."""
import math
import random

import pygame as pg

from .title_valley import actor, landscape, petals
from .villagers import VILLAGERS, portrait
from .wood import panel, text, button, CREAM, INK, RED, LEAF
from .settings import P1_KEYS, P2_KEYS, TILE
from .player_profiles import model_index, short_name

MOVES = ("wave","belly","dance","shock","dab","sleep","heart","squat","spin")
SHOUTS = ("隔壁的韭菜，早上好！","这一亩，种我肚子里了。","锄头放下，胯先上班。",
          "谁把今天调成周一了？","我给太阳指个下班的方向。","我躺这儿，算轮耕。",
          "长这么大，头一次心动。","我先蹲下，骗萝卜出来。","转一圈，假装来过风。")
TITLES = ("招财小手","拍肚验瓜","扭胯插秧","当场石化","斜指夕阳","原地休耕",
          "隔空比心","蛙式深蹲","地头陀螺")
PADS = ((pg.K_a,pg.K_w,pg.K_s,pg.K_d),(pg.K_LEFT,pg.K_UP,pg.K_DOWN,pg.K_RIGHT))
POSES = ("belly","shock","squat","dance")
READY = pg.Rect(493,522,294,62)
BACK = pg.Rect(530,623,220,47)
ROUNDS = 12
LAUGH_RANGE = 16


def arrow(s, x, y, k, color):
    points=[(0,-24),(23,-2),(10,-2),(10,20),(-10,20),(-10,-2),(-23,-2)]
    angle=(-90,0,180,90)[k]
    pg.draw.polygon(s,color,[pg.Vector2(p).rotate(angle)+(x,y) for p in points])


class DanceMixin:
    def _on_reset_dance(self):
        self._show_clock = 0
        self._meme_seq = [0,0]
        self._meme_last = [-10,-10]
        self._combo_until = -1
        self._laugh_hint = ""
        self.high_steps = [0,0]

    def _on_save_dance(self):
        return {"dance_best":self.high_steps}

    def _on_load_dance(self,d):
        self.high_steps=list(d.get("dance_best",[0,0]))
        for i,p in enumerate(self.players):
            # Earlier saves used Nuomi as the second farmer's placeholder.
            if p.name=="Nuomi" and i==1 and not p.appearance.get("custom_name"):
                p.name=self.look[i]["name"]=p.appearance["name"]="Naifen"
            if "naiwa" not in p.appearance:
                self.look[i]["naiwa"]=i
                p.set_appearance(self.look[i],p.name)

    def play_meme(self,idx,name):
        p=self.players[idx]
        p.meme_name=name
        p.meme_t=0.0

    def _on_event_dance(self,event,data):
        if self.net_mode or event!="emote":
            return
        idx=self.players.index(data["p"])
        other=1-idx
        self.play_meme(idx,MOVES[self._meme_seq[idx]])
        self._meme_seq[idx]=(self._meme_seq[idx]+1)%len(MOVES)
        self._meme_last[idx]=self._show_clock
        a,b=self.players
        distance = math.hypot(a.x-b.x, a.y-b.y) / TILE
        if idx == 0:
            self._laugh_hint = self._try_laugh(distance)
        if (distance < 4 and self._show_clock-self._meme_last[other]<.75
                and self._combo_until<self._show_clock):
            self._combo_until=self._show_clock+2.5
            for i,p in enumerate(self.players):
                self.play_meme(i,"dance")
                self.parts.star_burst(p.x,p.y-30,(255,197,62),n=12)
                p.hop(.34)
            self.audio.play("achievement")

    def _try_laugh(self, distance):
        if distance > LAUGH_RANGE:
            return f"相距 {distance:.1f} 格，靠到 {LAUGH_RANGE} 格内再按整活键"
        sound = self.audio.sfx.get("naiwa_laugh")
        if not self.audio.enabled or sound is None:
            return "笑声加载失败，请检查音频设备和游戏文件"
        if not self.audio.master or not self.audio.sfx_vol:
            return "已静音，请调高主音量和音效音量"
        if sound.get_num_channels() or self.audio.play("naiwa_laugh") is not None:
            return "哈哈哈哈！奶蛙笑到捧肚子了！"
        return "音效通道忙，请再按一次"

    def _on_update_dance(self,dt):
        self._show_clock+=dt
        for p in self.players:
            if getattr(p,"meme_name",""):
                p.meme_t+=dt
                if p.meme_t>=2.6:
                    p.meme_name=""

    def _draw_hud_dance(self):
        if self.state!="play":
            return
        line=""
        if (self._laugh_hint and self._show_clock-self._meme_last[0] < 2.5
                and self._meme_last[0] >= self._meme_last[1]):
            line = self._laugh_hint
        elif self._show_clock<self._combo_until:
            line="双人合体！隔壁的秧苗都跟着扭了。"
        else:
            for p in self.players:
                name=getattr(p,"meme_name","")
                if name in MOVES and p.meme_t<2.35:
                    line=SHOUTS[MOVES.index(name)]
        if line:
            panel(self.screen,(414,23,452,52),"active")
            text(self.screen,line,(640,49),20,INK,"center",True)

    def _on_keydown_dance(self,key):
        if key==pg.K_g and not self.net_mode and not any(key in m.values() for m in (P1_KEYS,P2_KEYS)):
            self.start_dance()
            return True
        return False

    def start_dance(self):
        self._dance_origin=self.state
        self.state="dance"
        self._dance_stage="ready"
        self._dance_t=0.
        self._dance_points=[0,0]
        self._dance_cue=0
        self._dance_answer=[None,None]
        self._dance_round=0
        self._dance_remaining=1.
        self._dance_guest=random.choice(VILLAGERS)

    def _cue_dance(self):
        self._dance_round+=1
        self._dance_remaining=1.52-self._dance_round*.05
        self._dance_cue=(self._dance_cue+random.randrange(1,4))%4
        self._dance_answer=[None,None]
        self.audio.play("ui_move")

    def _state_event_dance(self,e):
        click=e.type==pg.MOUSEBUTTONDOWN and e.button==1
        if e.type!=pg.KEYDOWN and not click:
            return
        key=None if click else e.key
        if key==pg.K_ESCAPE or (click and BACK.collidepoint(e.pos)):
            self.state=self._dance_origin
            if self.state=="menu":
                self.menu.sel=0
            return
        if self._dance_stage!="playing":
            if key in (pg.K_SPACE,pg.K_RETURN) or (click and READY.collidepoint(e.pos)):
                self._dance_stage="playing"
                self._dance_round=0
                self._dance_points=[0,0]
                self._cue_dance()
            return
        for i,keys in enumerate(PADS):
            if key in keys and self._dance_answer[i] is None:
                correct=keys.index(key)==self._dance_cue
                self._dance_answer[i]=correct
                if correct:
                    self._dance_points[i]+=1
                self.audio.play("coin" if correct else "error")

    def _state_update_dance(self,dt):
        self._dance_t+=dt
        if self._dance_stage!="playing":
            return
        self._dance_remaining-=dt
        if self._dance_remaining>0:
            return
        if self._dance_round<ROUNDS:
            self._cue_dance()
        else:
            self._dance_stage="done"
            self.high_steps=[max(old,n) for old,n in zip(self.high_steps,self._dance_points)]
            self.audio.play("achievement")

    def _state_draw_dance(self):
        s=self.screen
        t=self._dance_t
        playing=self._dance_stage=="playing"
        done=self._dance_stage=="done"
        s.blit(landscape(),(0,0))
        petals(s,t)
        panel(s,(403,38,474,82),"green")
        text(s,"村 口 斗 舞  大 会",(640,79),34,CREAM,"center",True)
        for i,x in enumerate((288,992)):
            ans=self._dance_answer[i]
            n=self._dance_points[i]
            name=short_name(self.players[i], 138, 25)
            panel(s,(x-133,166,266,60),"paper")
            text(s,f"{name}   {n:02d} 分" if playing or done else f"{name}   P{i+1}",(x,195),25,INK,"center",True)
            if playing:
                act={True:POSES[self._dance_cue],False:"spin",None:"idle"}[ans]
                msg={True:"这腿有自己的想法！",False:"左右脚刚认识",None:"等你出招"}[ans]
            elif done:
                act="heart" if n>=8 else "sleep" if n<3 else "wave"
                msg=("全村的腰都借给你了" if n>=10 else "再练两天能上席" if n>=5 else "主打一个陪伴")
            else:
                act=("dance","wave")[i]
                msg=("A   W   S   D","左   上   下   右")[i]
            actor(s,model_index(self.players[i]),act,t,x,518,285)
            panel(s,(x-140,535,280,50),"dark")
            text(s,msg,(x,560),20,CREAM,"center")
        if playing:
            panel(s,(482,160,316,313),"paper")
            text(s,f"第 {self._dance_round} / {ROUNDS} 拍",(640,200),22,LEAF,"center",True)
            k=self._dance_cue
            rect=pg.Rect(592,230,96,92)
            panel(s,rect,"active")
            arrow(s,640,275,k,INK)
            text(s,TITLES[MOVES.index(POSES[k])],(640,352),24,INK,"center",True)
            text(s,"P1  "+"AWSD"[k]+"       P2  "+"左上下右"[k],(640,398),21,RED,"center")
            pg.draw.rect(s,INK,(512,429,256,16))
            ratio=self._dance_remaining/(1.52-self._dance_round*.05)
            pg.draw.rect(s,"#8bbb4e",(515,432,int(250*ratio),10))

        else:
            panel(s,(438,157,404,321),"paper")
            art=portrait(self._dance_guest.key,122,t,1)
            s.blit(art,art.get_rect(center=(640,254)))
            text(s,self._dance_guest.name+"  ·  本场裁判",(640,332),19,LEAF,"center",True)
            if done:
                n,m=self._dance_points
                line="平手！今晚一起洗碗" if n==m else short_name(self.players[int(n<m)], 130, 20)+"赢了，免洗一天碗！"
                sub=f"个人最高分    {self.high_steps[0]}  /  {self.high_steps[1]}"
            else:
                line="看箭头，按同方向的键！"
                sub="共 12 拍，一人也能练。每拍只算第一次。"
            text(s,line,(640,379),23,INK,"center",True)
            text(s,sub,(640,425),17,INK,"center")
            button(s,READY,"再跳一局" if done else "空格开跳",True,24)
        button(s,BACK,"Esc   返回",False,18)
