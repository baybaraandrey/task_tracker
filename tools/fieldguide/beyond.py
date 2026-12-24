"""Original vector drawings for the ten fictional biomes. No external assets."""
import ctypes as c
from io import BytesIO
import json
import math
from random import Random

from PIL import Image

from images import ART, DATA, SIZES, digest, sheet

# Each column is an anatomical family, each row a new environment.
NAMES = """
Glasswing drifter|Chime rosette|Helix ray|Cloudstep runner|Pearl lantern|Spindle wyrm|Morning oracle|Velvet parachute|Whistle prow|Heliotrope scout
Beryl kite|Tuning star|Frost corkscrew|Crater stilt|Prism anemone|Ribbon prospector|Salt sentinel|Blue umbrella|Rime hopper|Lattice crab
Brass glider|Cinder wheel|Furnace ribbon|Coalstrider|Magma lily|Kiln serpent|Ember choir|Smoke veil|Obsidian dart|Bellows miner
Veinwing|Pulse coral|Moss braid|Canopy knocker|Fruit beacon|Coil sprout|Amber listener|Falling grove|Thorn pilot|Spore harvester
Mirage skipper|Compass bloom|Twin dune eel|Glass hoof|Vapor cistern|Sand stitcher|Dusk watcher|Parasol float|Sun prowler|Aurora grazer
Storm pennant|Cobalt vortex|Static ribbon|Thunder stilts|Arc buoy|Clasp lightning|Horizon keeper|Rain bell|Gale cutter|Fulcrum tick
Silkwing rover|Cavern iris|Echo streamer|Flint stalker|Grotto lamp|Thread borer|Blind archivist|Quiet canopy|Sound arrow|Crystal picker
Opal fan|Brine compass|Foam helix|Reef walker|Tide pearl|Undertow coil|Current reader|Abyss mantle|Ripple spear|Pool custodian
Halo moth|Gravity flower|Satellite braid|Dust shepherd|Comet pod|Orbit stitch|Silver augur|Vacuum bell|Meteor skater|Eclipse sifter
Dawn sail|Quasar iris|Plasma skein|Night stepper|Nova chalice|Nebula dragon|Void witness|Aether sailer|Star weaver|Alien
"""
BIOMES = [
    'the pearl clouds of Iona', 'the salt spires of Vey', 'basalt vents on Orun',
    'the floating forests of Tava', 'the glass dunes of Neris', 'the storm belts of Rhun',
    'the singing caves of Kiro', 'the opal seas of Iru', 'the rings of Solen', 'the Far Veil']
PALETTES = ['62e7f4 4281bc fdb598','bfdbff 9079d7 85fff1','ffc66c d44450 ffe9a2',
            'b6eb78 188b88 f297ad','fed787 b85a69 77f4ea','58f9dc 3958de ff8eb4',
            'edaffe 614abb f8d593','8cfff2 1375a4 ffa2a6','ffe9af 9986cc c3fcff',
            '77edd9 4764b7 f4bc71']


def render(svg):
    """Rasterize trusted local markup with the system librsvg and Cairo."""
    r = c.CDLL('librsvg-2.so.2')
    cairo = c.CDLL('libcairo.so.2')
    g = c.CDLL('libgobject-2.0.so.0')
    ptr = c.c_void_p
    r.rsvg_handle_new_from_data.restype = ptr
    handle = ptr(r.rsvg_handle_new_from_data(svg, c.c_size_t(len(svg)), None))
    if not handle:
        raise ValueError('Invalid vector')
    cairo.cairo_image_surface_create.restype = cairo.cairo_create.restype = ptr
    surface = ptr(cairo.cairo_image_surface_create(0, 768, 768))
    ctx = ptr(cairo.cairo_create(surface))
    out = BytesIO()

    @c.CFUNCTYPE(c.c_int, ptr, ptr, c.c_uint)
    def sink(_, data, length):
        out.write(c.string_at(data, length))
        return 0

    try:
        if not r.rsvg_handle_render_cairo(handle, ctx) or cairo.cairo_surface_write_to_png_stream(surface, sink, None):
            raise ValueError('Could not draw vector')
    finally:
        cairo.cairo_destroy(ctx)
        cairo.cairo_surface_destroy(surface)
        g.g_object_unref(handle)
    return Image.open(out).convert('RGB')


class Drawing:
    def __init__(self, n):
        self.n = n
        self.region, self.body = divmod(n-901, 10)
        self.rng = Random(n)
        self.parts = []
        p = PALETTES[(self.region+self.body*3) % 10]
        if n in (950, 999, 1000):
            p = PALETTES[9]
        self.light, self.deep, self.gold = ['#'+v for v in p.split()]
        self.shell, self.membrane = 'url(#shell)', 'url(#silk)'
        self.ink = '#09152d'
        self.add(f"""<svg xmlns="http://www.w3.org/2000/svg" width="768" height="768" viewBox="0 0 400 400">
        <defs><radialGradient id="space" cy=".38" r=".72"><stop stop-color="{self.deep}" stop-opacity=".6"/>
        <stop offset="1" stop-color="#050b20"/></radialGradient>
        <radialGradient id="shell" cx=".34" cy=".22" r=".84"><stop stop-color="#fffde4"/>
        <stop offset=".28" stop-color="{self.light}"/><stop offset=".7" stop-color="{self.deep}"/>
        <stop offset="1" stop-color="#0b1735"/></radialGradient>
        <linearGradient id="silk" x2=".3" y2="1"><stop stop-color="{self.light}" stop-opacity=".86"/>
        <stop offset=".69" stop-color="{self.deep}" stop-opacity=".45"/>
        <stop offset="1" stop-color="{self.gold}" stop-opacity=".72"/></linearGradient></defs>
        <rect width="400" height="400" fill="{self.ink}"/><rect width="400" height="400" fill="url(#space)"/>""")
        for _ in range(84):
            self.oval(self.rng.randrange(400), self.rng.randrange(400), self.rng.random()*1.7, fill='#fff', opacity=.42)
        self.landscape()

    def add(self, data):
        self.parts.append(data)

    def oval(self, x, y, rx, ry=None, fill=None, opacity=1):
        self.add(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry or rx}" fill="{fill or self.shell}" opacity="{opacity}"/>')

    def path(self, d, fill='none', color=None, w=2, opacity=1):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{color or self.light}" stroke-width="{w}" opacity="{opacity}" stroke-linecap="round" stroke-linejoin="round"/>')

    def start(self, transform):
        self.add(f'<g transform="{transform}">')

    def end(self):
        self.add('</g>')

    def eye(self, x, y, r):
        self.oval(x,y,r*1.25,fill=self.gold)
        self.oval(x,y,r,fill=self.ink)
        self.oval(x-r*.22,y-r*.34,r*.28,fill='white')

    def landscape(self):
        k = self.region
        if self.n == 950:
            for i in range(45):
                self.path(f'M{i*10} 0l-28 {50+28*math.sin(i/7)}',w=12,opacity=.18)
        elif k in (0,5,8,9):
            x = self.rng.randint(62,340)
            self.oval(x,84,46,fill=self.membrane,opacity=.38)
            if k == 8:
                self.start(f'rotate(-24 {x} 84)')
                self.path(f'M{x-100} 84a100 12 0 1 1 200 0a100 12 0 1 1 -200 0',opacity=.35)
                self.end()
        if k in (8,9):
            return
        for i in range(3):
            ridge = 'M-5 400'
            for x in range(-5,431,20 if k in (1,2,3,6) else 50):
                y = 310+i*28+self.rng.randint(-50,24)
                ridge += f'L{x} {y}'
            self.path(ridge+'V405Z',self.ink,w=1,opacity=.44+i*.2)

    def tendrils(self, count, length, spread, y=0):
        for i in range(count):
            x = (i-(count-1)/2)*spread
            h = length*self.rng.uniform(.55,1.05)
            u = self.rng.randint(-36,36)
            self.path(f'M{x/3} {y} C{x-u} {y+h*.38} {x+u} {y+h*.68} {x} {y+h}',
                      color=self.gold if i%2 else self.light,w=1+i%4)
            self.oval(x,y+h,2+i%4,fill=self.gold)

    def wing(self, width, height, bend, ribs):
        self.start(f'scale({width/140} {height/110})')
        self.path(f'M0 0 Q42 {-bend} 140 -110 Q{125-bend/3} 66 0 40Z',self.membrane)
        for i in range(1,ribs):
            t = i/ribs
            x = 140*(1-t)**2+2*(1-t)*t*(125-bend/3)
            y = -110*(1-t)**2+132*t*(1-t)+40*t*t
            self.path(f'M0 12 Q{x*.45} {y-13} {x} {y}',w=1,opacity=.8)
            if i%2:
                self.oval(x-5,y,3,fill=self.gold)
        self.end()

    def radial(self, arms, k):
        self.start('translate(200 200)')
        for j in range(arms):
            self.start(f'rotate({360*j/arms})')
            if self.n == 999:
                for a in range(-2,3):
                    self.path(f'M0 0 Q{60+a*16} -87 {a*8} -157 Q-68 -118 0 -55',
                              color=self.light if a else self.gold,w=1.4)
                self.oval(0,-157,5)
            else:
                w = 17+6*(k%5)
                self.path(f'M0 0 Q{-w} -108 {k*5} -153 Q{w} -55 0 0Z',self.membrane)
                self.path(f'M0 -20 Q0 -100 {k*5} -153',color=self.gold)
                self.oval(k*5,-153,4+k%4)
                if k%2:
                    self.oval(0,-82,12,23)
            self.end()
        for j in range(arms):
            self.start(f'rotate({360*(j+.5)/arms})')
            self.oval(0,-40,13,23)
            self.end()
        self.eye(0,0,21+k)
        self.end()
        return f'{arms} radial '+('filament loops' if self.n == 999 else 'sensory petals')

    def flyer(self, k):
        sails = 1+k%4 if k < 8 else 5 if k == 8 else 2
        self.start(f'translate(200 192) rotate({(k%3-1)*14})')
        self.tendrils(2+k%5,138,18,18)
        if k == 9:
            self.oval(0,-54,97,92,self.membrane)
            self.oval(0,-54,78,78,self.ink)

        for side in [-1,1]:
            self.start(f'scale({side} 1)')
            for i in reversed(range(sails)):
                self.start(f'rotate({i*28-7})')
                self.wing(136-i*12,110-k*6,40+k*12,9)
                self.end()
            self.path(f'M6 -25 Q28 -116 {32+6*k} -129',color=self.gold)
            self.oval(32+6*k,-129,5)
            self.end()
        self.oval(0,0,20+k,52+k*2)
        self.eye(0,-26,12)
        self.end()
        return 'translucent sail-like fins' if not k else f'{sails} pairs of ribbed wings and {2+k%5} trailing feelers'

    def coil(self, k):
        flat = self.body == 2
        self.start(f'translate(200 200) scale(.88) rotate({self.rng.randint(-32,32)})')
        for i in range(115):
            t = i/114
            a = t*math.pi*(2+k%4)+k*.39
            x = math.sin(a)*(48+k*4) if flat else math.cos(a)*(110-54*t)
            y = 145-t*261 if flat else math.sin(a)*99+28-90*t
            r = 5+t*(20+k)
            if i:
                self.path(f'M{px} {py} L{x} {y}',color=self.deep,w=r)
            px, py = x, y
            if i%3 and i<114:
                continue
            if i%9 == 0:
                u = 35+math.cos(a)*22
                for side in [-1,1]:
                    if flat:
                        self.path(f'M{x} {y} l{u*side} 34 l{-u*side} -10Z',self.membrane)
                    else:
                        self.path(f'M{x} {y}q{side*u} -12 {side*u} -36',color=self.gold)
            self.oval(x,y,r,r*.84)
            self.oval(x,y-r*.32,r*.32,fill=self.gold)
        self.eye(x,y,r*.55)
        self.end()
        return ('paired fins on a winding ribbon' if flat else 'a curling spine with hooked feelers') + f' and a {2+k%4}-bend resting pose'

    def tendrils_at_center(self):
        self.start('translate(200 176)')
        self.tendrils(14,170,16)
        self.end()

    def walker(self, k):
        grazer = self.n == 950
        crab = self.body == 9
        pairs = 2+k%4
        self.start(f'translate(200 200) rotate({[0,-16,12,-7,0,18,-23,8,-11,3][k]}) scale(.9) translate(-200 -200)')
        width = (74 if crab else 38)+k*3
        if k in (1,5,8):
            # Resonance discs, pinnae and long curving horns.
            for side in [-1,1]:
                self.start(f'translate(200 185) scale({side} 1)')
                if k == 1:
                    self.oval(74,-53,54,63,self.membrane)
                    self.oval(74,-53,36,47)
                elif k == 5:
                    self.wing(148,130,122,14)
                else:
                    self.path('M14 -12 Q180 -36 112 -151 Q128 -75 41 -73Z',self.shell)
                self.end()
        if k == 7:
            self.tendrils_at_center()

        for side in [-1,1]:
            self.start(f'translate(200 190) scale({side} 1)')
            for i in range(pairs):
                x = 138-88*i/pairs
                knee = [-18,25,57,-48,0,15,-65,24,-40,39][k]+(18 if k%2 else 29)*i
                h = 152-i*8 if self.body == 3 else 97-i*7
                d = f'M0 15L{x} {knee} L{x-26} {h}l16 6'
                self.path(d,color=self.ink,w=13)
                self.path(d,color=self.gold,w=6)
                self.oval(x,knee,10)
                self.oval(x-22,h,13,6)
            self.end()
        if grazer:
            self.oval(190,186,90,48)
            self.path('M202 181Q234 93 174 82Q250 65 247 175Z',self.shell)
            self.oval(190,87,44,23)
            for x in [153,164,175,186]:
                self.path(f'M{x} 74q-12 -12 -6 -34',color=self.gold,w=4)
            self.eye(199,82,8)
            self.end()
            return 'four ice brushes that feed beneath luminous ice'
        if crab:
            for side in [-1,1]:
                self.start(f'translate(200 190) scale({side} 1)')
                self.path(f'M50 5 Q139 -6 128 -102 L110 {-62+k*4} L85 -94 Q103 -35 50 5Z',self.shell)
                self.end()
        if k in (2,6,9):
            self.path(f'M{200-width} 184L200 {34+9*k} L{200+width} 184L200 {267+5*k}Z',self.shell)
        if k in (3,7):
            self.oval(200,132,width+20,78,self.membrane)
            self.eye(200,104,24)
        if k == 6:
            for side in [-1,1]:
                self.start(f'translate(200 210) scale({side} 1)')
                self.wing(126,66,-28,6)
                self.end()
        self.oval(200,191,width,44 if crab else 69)
        for i in range(3+k%5):
            x = (i/(2+k%5)-.5)*width*1.5
            self.path(f'M{200+x} 173l{x*.28} {-54-k*6}',w=5)
            self.oval(200+x*1.28,119-k*6,6+k%5)
        for x in [-1,1]:
            self.eye(200+x*width*.48,190,15)
        self.path('M184 217Q200 224 216 217',color=self.ink,w=3)
        self.end()
        return f'{pairs} pairs of hinged '+('digging limbs' if crab else 'stilt legs')+f' and {3+k%5} crown rods'

    def float(self, k):
        cap = self.body == 7
        self.start(f'translate(200 180) rotate({self.rng.randint(-16,16)})')
        self.tendrils(5+k,159,14)
        if cap:
            w = 80+7*k
            self.path(f'M{-w} 0Q0 {-244+10*k} {w} 0Q0 94 {-w} 0Z',self.membrane)
            for i in range(2+k):
                x = (i/(1+k)-.5)*w*2
                self.path(f'M0 {-122+5*k}Q{x} -27 {x} 0')
                self.oval(x,0,8)
        else:
            for i in range(5+k):
                self.start(f'rotate({(i/(4+k)-.5)*218})')
                self.oval(0,-74,18+k%4*5,62,self.membrane)
                self.oval(0,-119,8,fill=self.gold)
                self.end()
        if cap and k%3 == 1:
            self.oval(0,-80,20+k*3,44)
        if cap and k%3 == 2:
            for side in [-1,1]:
                self.oval(side*60,-45,25,58,self.membrane)
        self.oval(0,0,44,48)
        self.eye(0,0,19)
        self.end()
        return f'{5+k} luminous threads under '+('a pleated canopy' if cap else 'a fan of nectar bulbs')

    def mask(self, k):
        self.start(f'translate(200 198) rotate({k*4-15})')
        for side in [-1,1]:
            self.start(f'scale({side} 1)')
            for i in range(2+k%4):
                self.start(f'rotate({-34+i*22})')
                self.wing(132-i*9,32+5*k,71,5)
                self.end()
            self.end()
        self.tendrils(2+k%5,79,19,85)
        self.path(f'M0 -126 Q{114+k*5} -90 0 152 Q{-114-k*5} -90 0 -126Z',self.shell)
        for j in range(1+k%4):
            self.eye(0,-62+j*39,16-j*2)
        self.end()
        return f'a diamond-shaped head with {1+k%4} central lenses and {2+k%4} pairs of vanes'

    def dart(self, k):
        self.start(f'translate(206 200) rotate({-34+k*7})')
        for side in [-1,1]:
            self.start(f'scale(1 {side})')
            for j in range(1+k%4):
                self.start(f'translate({20-j*26} 0) rotate({-j*11})')
                self.path(f'M50 0 Q-26 {-75-k*6} {-124+k*9} {-84-k*4} Q-42 -16 -89 0Z', self.membrane)
                self.path(f'M20 0 L{-124+k*9} {-84-k*4}',color=self.gold)
                self.end()
            self.path(f'M-80 0 L-151 {-32-k*4} L-125 0Z',self.shell)
            self.end()
        self.path(f'M-128 0Q-12 {-50-k*6} 144 0 Q32 {94-k*4} -128 0Z',self.shell)
        for i in range(k+3):
            self.oval(-79+10*i,0,3,5+i%5,self.ink)
        self.eye(65,-2,11+k%4)
        self.end()
        return f'a forked steering tail and {k+3} gill slits behind a pointed snout'

    def alien(self):
        self.path('M40 400 Q48 351 128 328 L159 263 H241 L272 328 Q352 351 360 400',self.shell)
        for i in range(8):
            self.path(f'M{128-i*8} {328+i*5} Q200 {405+i*5} {272+i*8} {328+i*5}',color=self.ink,w=6)
        for x,y,r in [(58,111,12),(107,70,10),(148,82,9),(221,46,19),(272,70,13),(335,74,10),(354,131,7)]:
            self.path(f'M200 181Q{x} {y+72} {x} {y}',color=self.deep,w=16)
            self.path(f'M200 181Q{x-5} {y+72} {x} {y}',w=4)
            self.eye(x,y,r)
        self.path('M200 85C42 82 69 203 103 230C132 264 137 321 200 327C263 321 268 264 297 230C331 203 358 82 200 85Z',self.shell)
        for side in [-1,1]:
            self.start(f'translate(200 192) scale({side} 1)')
            self.path('M16 41Q22 -22 96 -26Q111 51 16 41Z',self.ink,self.gold,3)
            self.eye(54,11,16)
            for i in range(6):
                self.oval(12+i*14,-15-i*7,2+i*.5,fill=self.gold)
                self.path(f'M{23+i*8} {96-i*5} q14 0 17 -17',color=self.ink,w=3)
            self.end()
        self.path('M176 281Q200 290 224 281',color=self.ink,w=4)
        self.oval(200,147,10,29,fill=self.gold)
        return 'an asymmetric crown of seven sensory eyes above a gold forehead shield'

    def draw(self):
        k = self.region
        if self.n == 1000:
            trait = self.alien()
        elif self.n == 999 or self.body == 1:
            trait = self.radial(13 if self.n == 999 else 4+k,k)
        elif self.body == 8:
            trait = self.dart(k)
        elif self.body == 0:
            trait = self.flyer(k)
        elif self.body in (2,5):
            trait = self.coil(k)
        elif self.body in (3,9):
            trait = self.walker(k)
        elif self.body in (4,7):
            trait = self.float(k)
        else:
            trait = self.mask(k)
        return (''.join(self.parts)+'</svg>').encode(), trait


if __name__ == '__main__':
    import sys
    fiction = []
    for n, name in enumerate(NAMES.strip().replace('\n','|').split('|'),901):
        vector, trait = Drawing(n).draw()
        habitat = 'the ice ceiling of Neris' if n == 950 else BIOMES[(n-901)//10]
        row = dict(level=n,id=f'veil-{n}',name=name,origin='Fiction',collection='Life beyond Earth · Fiction',
                   habitat=habitat,trait=trait,description=f'In {habitat}, the {name.lower()} has {trait}.',
                   alt=f'Fictional {name} with {trait}',creator='Exercise Tracker',
                   attribution='Exercise Tracker · Original vector illustration',license='CC0 1.0',
                   rights='https://creativecommons.org/publicdomain/zero/1.0/',source='tools/fieldguide/beyond.py',
                   changes='Original vector rendered to WebP',sha256=digest(vector),
                   portrait=f'{n:04}.webp',thumb=f'{n:04}-sm.webp')
        fiction.append(row)
        if '--manifest-only' in sys.argv:
            continue
        if len(sys.argv) == 3 and not int(sys.argv[1]) <= n <= int(sys.argv[2]):
            continue
        im = render(vector)
        for key, size in SIZES.items():
            dest = ART / row[key]
            tmp = dest.with_suffix('.tmp')
            im.resize((size,size), Image.Resampling.LANCZOS).save(tmp,format='WEBP',quality=90)
            tmp.replace(dest)
    if len(sys.argv) == 3:
        sys.exit()
    assert len(fiction) == 100
    sheet(fiction,10)
    catalog = DATA / 'creatures-v1.json'
    earth = json.loads(catalog.read_text())[:900]
    catalog.write_text(json.dumps(earth+fiction,ensure_ascii=False,indent=1)+'\n')
