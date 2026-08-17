import math, random

TERRAIN_COLORS = {
    '海洋': '#1b4965', '浅海': '#2d6f91', '海岸': '#7aa36a',
    '平原': '#8fbf62', '森林': '#3e7a45', '荒漠': '#d2b35b',
    '高原': '#9c7d4d', '山脉': '#666d73', '雪山': '#dce7ef',
    '湿地': '#4f8c7d', '苔原': '#8da7a2'
}


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(t):
    return t * t * (3 - 2 * t)


def hash2(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xffffffff
    n = (n ^ (n >> 13)) * 1274126177 & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffffff) / 0xffffffff


def value_noise(x, y, seed, scale):
    x /= scale; y /= scale
    x0, y0 = math.floor(x), math.floor(y)
    tx, ty = x - x0, y - y0
    sx, sy = smoothstep(tx), smoothstep(ty)
    a = hash2(x0, y0, seed); b = hash2(x0 + 1, y0, seed)
    c = hash2(x0, y0 + 1, seed); d = hash2(x0 + 1, y0 + 1, seed)
    return lerp(lerp(a, b, sx), lerp(c, d, sx), sy)


def fbm(x, y, seed, base_scale=16.0, octaves=4):
    total = 0.0; amp = 1.0; norm = 0.0; scale = base_scale
    for _ in range(octaves):
        total += value_noise(x, y, seed, scale) * amp
        norm += amp
        amp *= 0.5
        scale *= 0.5
    return total / norm


def generate(seed, width=80, height=50, islandness=0.62):
    rng = random.Random(seed)
    heightmap = [[0.0] * width for _ in range(height)]
    moisture = [[0.0] * width for _ in range(height)]
    terrain = [['海洋'] * width for _ in range(height)]

    # Large continental masses from several seeded Gaussian centers.
    centers = []
    for _ in range(max(5, width // 18)):
        centers.append((rng.uniform(0, width-1), rng.uniform(0, height-1), rng.uniform(0.8, 1.5)))

    for y in range(height):
        for x in range(width):
            continent = 0.0
            for cx, cy, radius in centers:
                dx = (x-cx)/(width*0.22*radius)
                dy = (y-cy)/(height*0.25*radius)
                continent = max(continent, math.exp(-(dx*dx + dy*dy)))
            edge = min(x/(width-1), y/(height-1), (width-1-x)/(width-1), (height-1-y)/(height-1))
            edge_factor = max(0.0, min(1.0, edge * 4.2))
            n = 0.62*fbm(x, y, seed, min(width,height)*0.42, 5) + 0.38*fbm(x, y, seed+9173, min(width,height)*0.16, 4)
            h = 0.50*continent + 0.50*n*edge_factor
            h = h*0.92 + islandness*0.08
            m = fbm(x+100, y-50, seed+12345, min(width,height)*0.24, 4)
            heightmap[y][x] = h
            moisture[y][x] = m

    # Classify land by elevation and moisture.
    for y in range(height):
        for x in range(width):
            h = heightmap[y][x]
            m = moisture[y][x]
            if h < 0.43:
                t = '海洋'
            elif h < 0.47:
                t = '浅海'
            elif h < 0.50:
                t = '海岸'
            elif h > 0.82:
                t = '雪山'
            elif h > 0.70:
                t = '山脉'
            elif h > 0.62:
                t = '高原'
            elif m > 0.78:
                t = '湿地'
            elif m > 0.58:
                t = '森林'
            elif m < 0.24:
                t = '荒漠'
            elif h < 0.57:
                t = '平原'
            else:
                t = '森林'
            terrain[y][x] = t

    # Convert isolated coastal cells into better-looking shorelines.
    for y in range(height):
        for x in range(width):
            if terrain[y][x] == '海洋':
                continue
            water_neighbors = 0
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    if dx == dy == 0: continue
                    xx, yy = x+dx, y+dy
                    if 0 <= xx < width and 0 <= yy < height and terrain[yy][xx] in ('海洋','浅海'):
                        water_neighbors += 1
            if water_neighbors >= 4 and terrain[y][x] not in ('山脉','雪山'):
                terrain[y][x] = '海岸'

    # Rivers begin in highlands and flow downhill toward water.
    rivers = []
    starts = sorted(((heightmap[y][x], x, y) for y in range(height) for x in range(width)
                     if terrain[y][x] in ('山脉','雪山','高原')), reverse=True)
    used = set()
    for _, sx, sy in starts[::max(1, len(starts)//18)][:18]:
        if (sx, sy) in used:
            continue
        path=[]; x,y=sx,sy
        for _ in range(width+height):
            path.append((x,y)); used.add((x,y))
            if terrain[y][x] in ('海洋','浅海'):
                break
            nbr=[]
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    if dx == dy == 0: continue
                    xx, yy=x+dx,y+dy
                    if 0<=xx<width and 0<=yy<height:
                        nbr.append((heightmap[yy][xx],xx,yy))
            nbr.sort(key=lambda q:q[0])
            best=nbr[0]
            if best[0] >= heightmap[y][x] and rng.random() < 0.55:
                break
            x,y=best[1],best[2]
        if len(path) >= 4:
            rivers.append(path)

    return {'width': width, 'height': height, 'terrain': terrain, 'heightmap': heightmap,
            'moisture': moisture, 'rivers': rivers, 'colors': TERRAIN_COLORS}
