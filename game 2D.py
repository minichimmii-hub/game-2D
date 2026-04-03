import pygame, random, math, sys

pygame.init()
WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pixel Shooter Python")

clock = pygame.time.Clock()

# ================== UTIL ==================
def rand(a,b): return random.uniform(a,b)

def aabb(a,b):
    return a.x < b.x+b.w and a.x+a.w > b.x and a.y < b.y+b.h and a.y+a.h > b.y

# ================== CLASSES ==================
class Bullet:
    def __init__(self,x,y,vx,vy,owner):
        self.x,self.y=x,y
        self.vx,self.vy=vx,vy
        self.w,self.h=4,8
        self.owner=owner
    def update(self): self.x+=self.vx; self.y+=self.vy
    def draw(self):
        color=(0,255,255) if self.owner=="player" else (255,136,0)
        pygame.draw.rect(screen,color,(self.x,self.y,self.w,self.h))

class Particle:
    def __init__(self,x,y,color):
        self.x,self.y=x,y
        self.vx,self.vy=rand(-2,2),rand(-2,2)
        self.life=60
        self.color=color
    def update(self): self.x+=self.vx; self.y+=self.vy; self.life-=1
    def draw(self): pygame.draw.rect(screen,self.color,(self.x,self.y,2,2))

class Player:
    def __init__(self):
        self.x,self.y=WIDTH//2-16,HEIGHT-80
        self.w,self.h=32,32
        self.hp=3; self.lives=3
        self.cooldown=0; self.rapid=False
        self.shield=False; self.shieldTimer=0
    def update(self,keys):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: self.x-=5
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.x+=5
        if keys[pygame.K_UP] or keys[pygame.K_w]: self.y-=5
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: self.y+=5
        self.x=max(0,min(WIDTH-self.w,self.x))
        self.y=max(0,min(HEIGHT-self.h,self.y))
        if keys[pygame.K_SPACE] and self.cooldown<=0:
            bullets.append(Bullet(self.x+self.w//2-2,self.y,0,-8,"player"))
            if self.rapid: bullets.append(Bullet(self.x+self.w//2-10,self.y,0,-8,"player"))
            self.cooldown=5 if self.rapid else 15
        if self.cooldown>0: self.cooldown-=1
        if self.shield:
            self.shieldTimer-=1
            if self.shieldTimer<=0: self.shield=False
    def draw(self):
        pygame.draw.rect(screen,(0,255,255),(self.x,self.y,self.w,self.h))
        if self.shield:
            pygame.draw.rect(screen,(255,68,255),(self.x-4,self.y-4,self.w+8,self.h+8),2)
        # HP bar
        pygame.draw.rect(screen,(255,0,0),(self.x,self.y-8,self.w,4))
        pygame.draw.rect(screen,(0,255,0),(self.x,self.y-8,self.w*(self.hp/3),4))

class Enemy:
    def __init__(self,type):
        self.type=type
        self.w,self.h=32,32
        self.x=rand(0,WIDTH-32); self.y=-32
        self.hp=type["hp"]; self.speed=type["speed"]
        self.points=type["points"]; self.pattern=type["pattern"]
        self.cooldown=60
    def update(self):
        if self.pattern=="straight": self.y+=self.speed
        if self.pattern=="zigzag": self.y+=self.speed; self.x+=math.sin(self.y/20)*3
        if self.pattern=="drop":
            self.y+=self.speed
            if self.cooldown<=0:
                bullets.append(Bullet(self.x+16,self.y+32,0,4,"enemy"))
                self.cooldown=90
        if self.pattern=="snipe":
            self.y+=self.speed
            if self.cooldown<=0:
                dx,dy=player.x-self.x,player.y-self.y
                mag=math.hypot(dx,dy)
                bullets.append(Bullet(self.x+16,self.y+32,dx/mag*4,dy/mag*4,"enemy"))
                self.cooldown=120
        if self.pattern=="kamikaze":
            dx,dy=player.x-self.x,player.y-self.y
            mag=math.hypot(dx,dy)
            self.x+=dx/mag*self.speed; self.y+=dy/mag*self.speed
        self.cooldown-=1
    def draw(self):
        pygame.draw.rect(screen,(255,136,0),(self.x,self.y,self.w,self.h))
        pygame.draw.rect(screen,(255,0,0),(self.x,self.y-6,self.w,3))
        pygame.draw.rect(screen,(0,255,0),(self.x,self.y-6,self.w*(self.hp/self.type["hp"]),3))

class Boss:
    def __init__(self):
        self.x,self.y=WIDTH//2-40,-80
        self.w,self.h=80,60
        self.hp=20; self.phase=0; self.cooldown=0
    def update(self):
        if self.y<50: self.y+=2
        self.cooldown-=1
        if self.cooldown<=0:
            if self.phase==0:
                for i in range(-2,3): bullets.append(Bullet(self.x+40,self.y+60,i*2,4,"enemy"))
                self.cooldown=60
            elif self.phase==1:
                bullets.append(Bullet(self.x,self.y+60,-3,4,"enemy"))
                bullets.append(Bullet(self.x+80,self.y+60,3,4,"enemy"))
                self.cooldown=40
            else:
                for i in range(8):
                    angle=i*(math.pi/4)
                    bullets.append(Bullet(self.x+40,self.y+30,math.cos(angle)*3,math.sin(angle)*3,"enemy"))
                self.cooldown=90
            self.phase=(self.phase+1)%3
    def draw(self):
        pygame.draw.rect(screen,(255,68,255),(self.x,self.y,self.w,self.h))
        pygame.draw.rect(screen,(255,0,0),(self.x,self.y-8,self.w,6))
        pygame.draw.rect(screen,(0,255,0),(self.x,self.y-8,self.w*(self.hp/20),6))

# ================== GAME STATE ==================
player=Player()
bullets=[]; enemies=[]; particles=[]
boss=None; score=0; wave=1
stars=[ [rand(0,WIDTH),rand(0,HEIGHT),rand(1,3)] for _ in range(100)]
gameOver=False

enemyTypes=[
  {"name":"Basic","hp":1,"speed":2,"pattern":"straight","points":10},
  {"name":"Fast","hp":1,"speed":4,"pattern":"zigzag","points":20},
  {"name":"Tank","hp":3,"speed":1,"pattern":"drop","points":50},
  {"name":"Sniper","hp":1,"speed":2,"pattern":"snipe","points":30},
  {"name":"Kamikaze","hp":1,"speed":6,"pattern":"kamikaze","points":40}
]

# ================== LOOP ==================
while True:
    keys=pygame.key.get_pressed()
    for event in pygame.event.get():
        if event.type==pygame.QUIT: pygame.quit(); sys.exit()
        if event.type==pygame.KEYDOWN:
            if event.key==pygame.K_r: score=0; player=Player(); bullets=[]; enemies=[]; boss=None; gameOver=False

    if not gameOver:
        player.update(keys)
        for b in bullets: b.update()
        for e in enemies: e.update()
        if boss: boss.update()
        for p in particles: p.update()

        # Collision bullets vs enemies
        for b in bullets[:]:
            if b.owner=="player":
                for e in enemies[:]:
                    if aabb(b,e):
                        e.hp-=1; bullets.remove(b)
                        if e.hp<=0:
                            score+=e.points; enemies.remove(e)
                            for _ in range(20): particles.append(Particle(e.x+16,e.y+16,(255,136,0)))
                if boss and aabb(b,boss):
                    boss.hp-=1; bullets.remove(b)
                    if boss.hp<=0:
                        score+=500; boss=None
                        for _ in range(50): particles.append(Particle(WIDTH//2,80,(255,68,Mantap, kita ubah konsep game HTML5 Canvas tadi menjadi **Python dengan Pygame**. Jadi kamu bisa langsung jalankan di desktop. Struktur gameplay tetap sama: spaceship, 5 tipe musuh, power-up, boss setiap 1000 skor, efek partikel, skor/lives/wave, dll.

Berikut contoh **file tunggal `game.py`**:

```python
import pygame, random, math, sys

pygame.init()
WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pixel Shooter Python")
clock = pygame.time.Clock()

# ================== UTIL ==================
def rand(a,b): return random.uniform(a,b)
def aabb(a,b): return a.x < b.x+b.w and a.x+a.w > b.x and a.y < b.y+b.h and a.y+a.h > b.y

# ================== CLASSES ==================
class Bullet:
    def __init__(self,x,y,vx,vy,owner):
        self.x,self.y=x,y; self.vx,self.vy=vx,vy
        self.w,self.h=4,8; self.owner=owner
    def update(self): self.x+=self.vx; self.y+=self.vy
    def draw(self):
        color=(0,255,255) if self.owner=="player" else (255,136,0)
        pygame.draw.rect(screen,color,(self.x,self.y,self.w,self.h))

class Particle:
    def __init__(self,x,y,color):
        self.x,self.y=x,y; self.vx,self.vy=rand(-2,2),rand(-2,2)
        self.life=60; self.color=color
    def update(self): self.x+=self.vx; self.y+=self.vy; self.life-=1
    def draw(self): pygame.draw.rect(screen,self.color,(self.x,self.y,2,2))

class Player:
    def __init__(self):
        self.x,self.y=WIDTH//2-16,HEIGHT-80; self.w,self.h=32,32
        self.hp=3; self.lives=3; self.cooldown=0
        self.rapid=False; self.shield=False; self.shieldTimer=0
    def update(self,keys):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: self.x-=5
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.x+=5
        if keys[pygame.K_UP] or keys[pygame.K_w]: self.y-=5
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: self.y+=5
        self.x=max(0,min(WIDTH-self.w,self.x)); self.y=max(0,min(HEIGHT-self.h,self.y))
        if keys[pygame.K_SPACE] and self.cooldown<=0:
            bullets.append(Bullet(self.x+self.w//2-2,self.y,0,-8,"player"))
            if self.rapid: bullets.append(Bullet(self.x+self.w//2-10,self.y,0,-8,"player"))
            self.cooldown=5 if self.rapid else 15
        if self.cooldown>0: self.cooldown-=1
        if self.shield:
            self.shieldTimer-=1
            if self.shieldTimer<=0: self.shield=False
    def draw(self):
        pygame.draw.rect(screen,(0,255,255),(self.x,self.y,self.w,self.h))
        if self.shield: pygame.draw.rect(screen,(255,68,255),(self.x-4,self.y-4,self.w+8,self.h+8),2)
        pygame.draw.rect(screen,(255,0,0),(self.x,self.y-8,self.w,4))
        pygame.draw.rect(screen,(0,255,0),(self.x,self.y-8,self.w*(self.hp/3),4))

class Enemy:
    def __init__(self,type):
        self.type=type; self.w,self.h=32,32
        self.x=rand(0,WIDTH-32); self.y=-32
        self.hp=type["hp"]; self.speed=type["speed"]
        self.points=type["points"]; self.pattern=type["pattern"]
        self.cooldown=60
    def update(self):
        if self.pattern=="straight": self.y+=self.speed
        if self.pattern=="zigzag": self.y+=self.speed; self.x+=math.sin(self.y/20)*3
        if self.pattern=="drop":
            self.y+=self.speed
            if self.cooldown<=0:
                bullets.append(Bullet(self.x+16,self.y+32,0,4,"enemy")); self.cooldown=90
        if self.pattern=="snipe":
            self.y+=self.speed
            if self.cooldown<=0:
                dx,dy=player.x-self.x,player.y-self.y; mag=math.hypot(dx,dy)
                bullets.append(Bullet(self.x+16,self.y+32,dx/mag*4,dy/mag*4,"enemy")); self.cooldown=120
        if self.pattern=="kamikaze":
            dx,dy=player.x-self.x,player.y-self.y; mag=math.hypot(dx,dy)
            self.x+=dx/mag*self.speed; self.y+=dy/mag*self.speed
        self.cooldown-=1
    def draw(self):
        pygame.draw.rect(screen,(255,136,0),(self.x,self.y,self.w,self.h))
        pygame.draw.rect(screen,(255,0,0),(self.x,self.y-6,self.w,3))
        pygame.draw.rect(screen,(0,255,0),(self.x,self.y-6,self.w*(self.hp/self.type["hp"]),3))

class Boss:
    def __init__(self):
        self.x,self.y=WIDTH//2-40,-80; self.w,self.h=80,60
        self.hp=20; self.phase=0; self.cooldown=0
    def update(self):
        if self.y<50: self.y+=2
        self.cooldown-=1
        if self.cooldown<=0:
            if self.phase==0:
                for i in range(-2,3): bullets.append(Bullet(self.x+40,self.y+60,i*2,4,"enemy")); self.cooldown=60
            elif self.phase==1:
                bullets.append(Bullet(self.x,self.y+60,-3,4,"enemy"))
                bullets.append(Bullet(self.x+80,self.y+60,3,4,"enemy")); self.cooldown=40
            else:
                for i in range(8):
                    angle=i*(math.pi/4)
                    bullets.append(Bullet(self.x+40,self.y+30,math.cos(angle)*3,math.sin(angle)*3,"enemy"))
                self.cooldown=90
            self.phase=(self.phase+1)%3
    def draw(self):
        pygame.draw.rect(screen,(255,68,255),(self.x,self.y,self.w,self.h))
        pygame.draw.rect(screen,(255,0,0),(self.x,self.y-8,self.w,6))
        pygame.draw.rect(screen,(0,255,0),(self.x,self.y-8,self.w*(self.hp/20),6))

# ================== GAME STATE ==================
player=Player()
bullets=[]; enemies=[]; particles=[]
boss=None; score=0; wave=1
stars=[ [rand(0,WIDTH),rand(0,HEIGHT),rand(1,3)] for _ in range(100)]
gameOver=False

enemyTypes=[
  {"name":"Basic","hp":1,"speed":2,"pattern":"straight","points":10},
  {"name":"Fast","hp":1,"speed":4,"pattern":"zigzag","points":20},
  {"name":"Tank","hp":3,"speed":1,"pattern":"drop","points":50},
  {"name":"Sniper","hp":1,"speed":2,"pattern":"snipe","points":30},
  {"name":"Kamikaze","hp":1,"speed":6,"pattern":"kamikaze","points":40}
]

# ================== LOOP ==================
while True:
    keys=pygame.key.get_pressed()
    for event in pygame.event.get():
        if event.type==pygame.QUIT: pygame.quit(); sys.exit()
        if event.type==pygame.KEYDOWN and event.key==pygame.K_r:
            score=0; player=Player(); bullets=[]; enemies=[]; boss=None; gameOver=False

    if not gameOver:
        player.update(keys)
        for b in bullets: b.update()
        for e in enemies: e.update()
        if boss: boss.update()
        for p in particles: p.update()

        # Spawn enemies
        if random.random()<0.02 and not boss:
            enemies.append(Enemy(random.choice(enemyTypes)))
        # Boss spawn
        if score>0 and score%1000==0 and not boss:
            boss=Boss()

        # Collision bullets vs enemies
        for b in bullets[:]:
            if b.owner=="player":
                for e in enemies[:]:
                    if aabb(b,e):
                        e.hp-=1; bullets.remove(b)
                        if e.hp<=0:
                            score+=e.points; enemies.remove(e)
                            for _ in range(20): particles.append(Particle(e.x+16,e.y+16,(255,136,0)))
                if boss and aabb(b,boss):
                    boss.hp-=1; bullets.remove(b)
                    if boss.hp<=0:
                        score+=500; boss=None
                        for _ in range(50): particles.append(Particle(WIDTH//2,80,(255,68,255)))
            else:
               