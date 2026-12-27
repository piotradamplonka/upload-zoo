"""Original, font-free sprites for Upload Zoo's synthetic test data."""

from PIL import Image, ImageDraw

INK = "#1c2025"
PALETTE = {
    "x": INK,
    "o": "#ff8727",
    "t": "#e9591c",
    "w": "#fff9e6",
    "p": "#ff8884",
    "b": "#67afed",
    "u": "#356bd3",
    "y": "#ffcf24",
    "g": "#75d542",
    "v": "#21964b",
    "r": "#f64a3f",
    "m": "#b893eb",
    "a": "#575575",
    "h": "#9b6036",
}

SPRITES = {
    "tiger": """
...xxx........xxx...
..xooox......xooox..
.xowwoxxxxxxxxowwox.
.xowxoooxxxoooxowox.
.xoxooxoxxxoxoooxox.
..xooxxooxooxxooox..
..xxxooooooooooxxx..
..xoooxxooooxxooox..
.xxxooxxooooxxooxxx.
.xooooowwwwwwooooox.
.xxppwwwwxxwwwwppxx.
.xoowwwwwxxwwwwwoox.
..xowwwxxwwxxwwwox..
...xxwwwwwwwwwwxx...
.....xxxxxxxxxx.....
""",
    "frog": """
....xxxx....xxxx....
...xggggx..xggggx...
..xgwwwwgxxgwwwwgx..
..xgwxxwggggwxxwgx..
..xgwxxwggggwxxwgx..
.xxggggggggggggggxx.
.xggppggggggggppggx.
.xggggxggggggxggggx.
..xggggxxxxxxggggx..
...xxggwwwwwwggxx...
..xggxwwwwwwwwxggx..
.xgggxwwwwwwwwxgggx.
.xvgxgxwwwwwwxgxgvx.
..xxgvgxxxxxxgvgxx..
...xxxx......xxxx...
""",
    "penguin": """
.......xxxxxx.......
......xxxxxxxx......
.....xxxxxxxxxx.....
....xxxwwxxwwxxx....
....xxwwwwwwwwxx....
....xxwxwwwwxwxx....
....xxwxwyywxwxx....
....xxwwoyyowwxx....
...xxxwpwwwwpwxxx...
..xxxwwwwwwwwwwxxx..
.xxxxwwwwwwwwwwxxxx.
.xx.xwwwwwwwwwwx.xx.
....xwwwwwwwwwwx....
.....xwwwwwwwwx.....
......xxxxxxxx......
.....xoooxxooox.....
.....xxxx..xxxx.....
""",
    "crab": """
..xx............xx..
.xrx.x........x.xrx.
xrrxxrx......xrxxrrx
xrrrrrx......xrrrrrx
.xrrrx..x..x..xrrrx.
..xxrx.xwxxwx.xrxx..
...xrxxwxxwxxwxrx...
....xxwwxxwxxwxx....
...xrrrrrrrrrrrrx...
.xxrrpprrrrrrpprrxx.
xrrxrrrrxxxxrrrrxrrx
.xxrxrrrrrrrrrrxrxx.
xrrxrxrrrrrrrrxrxrrx
.xxrrxxxxxxxxxxrrxx.
..xrx..........xrx..
..xx............xx..
""",
    "rabbit": """
.....xx......xx.....
....xwwx....xwwx....
....xppx....xppx....
....xppx....xppx....
....xppx....xppx....
....xwwxxxxxxwwx....
...xwwwwwwwwwwwwx...
..xwwwwwwwwwwwwwwx..
..xwwxxwwwwwwxxwwx..
.xwwwxxwwwwwwxxwwwx.
.xwppwwwwoowwwwppwx.
.xwwwwwwwxxwwwwwwwx.
..xwwwwxxwwxxwwwwx..
...xxwwwwwwwwwwxx...
.....xxxxxxxxxx.....
""",
    "bee": """
.....xxx....xxx.....
....xwwwx..xwwwx....
....xwwwxxxxwwwx....
.....xxxyyyxxxx.....
...xxyyyxxyyxxoxx...
..xyyyyyxxyyxxooxx..
.xywwyyyxxyyxxooox..
.xyxxyyyxxyyxxoooxx.
.xyyyyyyxxyyxxoooxxx
.xyppyoyxxyyxxooox..
..xyyoyoxxyyxxoox...
...xxoooxxooxxxx....
.....xxxxxxxxx......
""",
    "whale": """
.........b..b.......
......b.b.bb.b......
.......b.bbb........
.........bb.........
.......xxxxxxx......
.....xxbbbbbbbxx....
....xbbbbbbbbbbbx...
...xbbbbbbbbbbbbbx..
.x.xbbbbbbbbwbwbbx..
xbxxbbbbbbbbxbxbbbx.
xbbbbbbbbbbbbbbbbbx.
.xbbbbbbbbbbppbbbxx.
..xxbbbbbbwwwwwwwx..
....xxbbwwwwwwwxx...
......xxxxxxxxx.....
""",
    "bear": """
...xxx........xxx...
..xhhhx......xhhhx..
.xhwwhxxxxxxxxhwwhx.
.xhwhhhhhhhhhhhhwhx.
..xhhhhhhhhhhhhhhx..
..xhhhhhhoohhhhhhx..
.xhhhhhhhhhhhhhhhhx.
.xhhhxxhhhhhhxxhhhx.
.xhhhxxhwwwwhxxhhhx.
.xhpphwwwxxwwwhpphx.
.xhhhhwwwxxwwwhhhhx.
..xhhhwwxwwxwwhhhx..
...xxhhwwwwwwhhxx...
.....xxxxxxxxxx.....
""",
}


def animal(name, background, size=(480, 320), offset=(0, 0), scale=None):
    """Render a sprite on a new raster, using only axis-aligned integer pixels."""
    rows = SPRITES[name].strip().splitlines()
    width, height = size
    step = scale or max(1, min(width // 26, height // 22))
    image = Image.new("RGBA" if background is None else "RGB", size, background)
    draw = ImageDraw.Draw(image)
    x0 = (width - 20 * step) // 2 + offset[0]
    y0 = (height - len(rows) * step) // 2 + offset[1]
    for j, row in enumerate(rows):
        assert len(row) == 20, (name, row)
        for i, symbol in enumerate(row):
            if symbol != ".":
                x, y = x0 + step * i, y0 + step * j
                draw.rectangle((x, y, x + step - 1, y + step - 1), PALETTE[symbol])
    return image
