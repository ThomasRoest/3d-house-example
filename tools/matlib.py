"""One material table for both the Cycles bake and the Three.js runtime (exported to assets/materials.json)."""
import json, os
M = {}
def m(name, tex=None, size=1.0, col=(255, 255, 255), rough=1.0, metal=0.0, nrm=1.0, **k): M[name] = dict(tex=tex, size=size if isinstance(size, (list, tuple)) else [size, size], col=list(col), rough=rough, metal=metal, nrm=nrm, **k)
# tiled woods (planks run along U)
m('wood_panel', 'wood_panel', 2.24, (208, 224, 226)); m('wood_ceiling', 'wood_ceiling', 2.0, (212, 226, 206)); m('wood_floor', 'wood_floor', 2.64); m('wood_deck', 'wood_deck', 2.4); m('wood_clad', 'wood_clad', 2.4, (225, 212, 208)); m('parquet', 'parquet', 2.4)
m('cherry', 'cherry', 2.0, (170, 186, 182)); m('teak', 'teak', 2.0, (216, 220, 212)); m('oldoak', 'oldoak', 2.0); m('doorwood', 'doorwood', 1.2); m('walnut', 'teak', 2.0, (150, 122, 112)); m('frame', 'teak', 2.0, (118, 76, 56), 1.1); m('frame_red', 'cherry', 2.0, (170, 118, 98)); m('counterwood', 'cherry', 2.0, (216, 224, 216))
# stone etc
m('sandrock', 'sandrock', 1.6, (222, 232, 238), nrm=1.25); m('sandslab', 'sandrock', 1.6, (204, 200, 200), nrm=.7); m('mortar', 'mortar', 1.0); m('sandflags', 'sandflags', 3.2, nrm=1.1); m('terrace', 'terrace', 3.2); m('slate', 'slate', 3.6); m('setts', 'setts', 2.4, nrm=1.1); m('asphalt', 'asphalt', 4.0); m('walkway', 'asphalt', 4.0, (255, 236, 222))
m('concrete', 'concrete', 1.6); m('granite', 'concrete', 1.6, (232, 224, 214)); m('plaster', 'plaster', 2.0, nrm=.7); m('terrazzo', 'terrazzo', 1.0); m('terrazzo_green', 'terrazzo', 1.0, (206, 206, 160)); m('travertine', 'travertine', 1.6); m('gravel', 'gravel', 1.0); m('poolfloor', 'poolfloor', 2.4); m('soil', 'soil', 1.6); m('lawn', 'lawn', 2.0, (226, 224, 214)); m('verge', 'lawn', 2.0, (238, 208, 158)); m('tile', None, 1, (206, 204, 184), .22, tiles=[.1, .1])
m('blackout', None, 1, (12, 10, 9), 1.0); m('soot', 'mortar', 1.0, (46, 40, 36)); m('logs', 'bark_oak', .8, (150, 110, 84))
# metals
m('steel', 'rawmetal', .5, (50, 43, 40), 1.0, .35); m('zinc', 'rawmetal', .5, (150, 154, 154), 1.15, .6); m('railing', 'rawmetal', .5, (206, 196, 180), .95, .25); m('alu', 'rawmetal', .5, (190, 184, 172), .8, .85); m('chrome', None, 1, (222, 222, 220), .10, 1.0); m('brass', None, 1, (196, 150, 82), .28, 1.0); m('copper', None, 1, (206, 116, 74), .22, 1.0); m('iron', None, 1, (32, 30, 29), .55, .5); m('blacksteel', None, 1, (24, 22, 21), .35, .6)
# cloth, leather
m('linen_curtain', 'linen', .25, (236, 226, 208), trans=.45, double=1); m('linen', 'linen', .25, (238, 230, 216)); m('linen_beige', 'linen', .25, (190, 170, 142)); m('canvas', 'canvas', .3, (246, 236, 222), trans=.35, double=1); m('canvas_plain', 'canvas', .3, (232, 222, 206), double=1); m('rug', 'rug', .8, nrm=1.3); m('velvet_green', 'velvet', 1.0, (86, 98, 46), 1, sheen=[150, 160, 86]); m('velvet_olive', 'velvet', 1.0, (118, 116, 66), 1, sheen=[184, 180, 120]); m('mohair', 'mohair', .5, (178, 66, 40), 1, sheen=[232, 110, 66], double=1); m('leather_tan', 'leather', .6, (164, 88, 46), .95); m('leather_green', 'leather', .6, (92, 104, 50), .82); m('leather_red', 'leather', .6, (124, 28, 30), .9); m('leather_black', 'leather', .6, (38, 34, 32), .9); m('wool_grey', 'rug', .22, (176, 166, 150), nrm=.6); m('towel', 'rug', .16, (206, 178, 160), nrm=.5); m('coir', 'mohair', .2, (164, 116, 68), nrm=1.6)
# small stuff
m('ceramic', 'ceramic', .4); m('glaze', 'ceramic', .4, (255, 255, 255), .45); m('white', None, 1, (232, 228, 218), .35); m('porcelain', None, 1, (238, 236, 230), .12); m('doorpaint', 'plaster', 2.0, (232, 226, 214), .55); m('terracotta', 'terracotta', .8); m('pot_orange', None, 1, (190, 104, 66), .85); m('books', 'books', [1, 1], atlas=1); m('covers', 'covers', [1, 1], rough=.6, atlas=1); m('pages', None, 1, (226, 214, 188), .95); m('news', 'news', [1, 1], atlas=1)
m('art_still', 'art1', [1, 1], atlas=1)
for i in range(1, 6): m(f'art{i}', f'art{i}', [1, 1], atlas=1)
m('mat', None, 1, (236, 230, 216), .95); m('mirror', None, 1, (235, 235, 232), .02, 1.0); m('blackglass', None, 1, (14, 13, 13), .06); m('bread', 'sandrock', .5, (226, 158, 96), nrm=.8); m('plum', None, 1, (52, 26, 44), .38); m('lemon', None, 1, (224, 184, 60), .5); m('rubber', None, 1, (24, 23, 23), .85); m('plastic_black', None, 1, (22, 21, 21), .5); m('cork', 'soil', .4, (240, 200, 160)); m('paint', None, 1, (255, 255, 255), .5); m('stem', None, 1, (96, 110, 58), .8); m('wax', None, 1, (240, 230, 206), .5)
# emitters: shade cloth glows when the lamps are on
m('shade', 'linen', .25, (242, 214, 168), glow=[255, 176, 92], trans=.6, double=1); m('shade_orange', 'linen', .25, (226, 142, 78), glow=[255, 122, 44], trans=.6, double=1); m('shade_glass', None, 1, (240, 176, 84), .15, glow=[255, 162, 62], double=1); m('bulb', None, 1, (255, 236, 200), .3, glow=[255, 190, 110], glowk=6)
m('petal', None, 1, (255, 255, 255), .75, trans=.35, double=1)
# cars
m('badge_blue', None, 1, (30, 84, 150), .2); m('car_cream', None, 1, (226, 212, 178), .30, coat=1); m('car_silver', None, 1, (150, 162, 164), .32, .55, coat=1); m('car_green', None, 1, (22, 44, 42), .30, .2, coat=1); m('car_trim', None, 1, (18, 18, 18), .6); m('lens', None, 1, (214, 218, 216), .06, .55); m('lens_orange', None, 1, (206, 84, 24), .1); m('lens_red', None, 1, (140, 16, 14), .1); m('ivory', None, 1, (226, 208, 158), .3)
# transparent
m('glass', None, 1, (230, 232, 222), .02, glass=1); m('carglass', None, 1, (190, 200, 190), .02, glass=1); m('clearglass', None, 1, (236, 240, 234), .03, glass=1); m('amberglass', None, 1, (150, 44, 16), .04, glass=2)
# foliage (alpha cards)
for k, ts, c in (('oak', .55, (255, 255, 246)), ('beech', .6, (255, 255, 240)), ('maple', .6, (255, 250, 240)), ('pine', .45, (255, 255, 250)), ('spruce', .35, (255, 255, 255)), ('fern', .55, (236, 246, 226)), ('hosta', .5, (236, 244, 226)), ('shrub', .5, (240, 244, 228)), ('ivy', .5, (246, 250, 236)), ('hydrangea', .3, (255, 255, 246)), ('geranium', .3, (255, 255, 255)), ('geraniumleaf', .5, (245, 250, 240)), ('oakleaf', .3, (255, 250, 245)), ('grass', .6, (255, 255, 245))): m('f_' + k, k, [1, 1], c, .62, leaf=ts, double=1)
m('bark_oak', 'bark_oak', 1.6, nrm=1.5); m('bark_pine', 'bark_pine', 1.6, nrm=1.3); m('bark_pinetop', 'bark_pine', 1.6, (255, 206, 160))
def dump():
    json.dump(M, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'materials.json'), 'w'), separators=(',', ':'))
if __name__ == '__main__': dump(); print(len(M))
