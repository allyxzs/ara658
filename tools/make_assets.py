"""Desenha print.png e demo.gif do scanner de mesa com PIL."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
LARG, ALT = 1100, 680


def fonte(tamanho, negrito=False):
    nomes = ["DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf",
             "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"]
    for nome in nomes:
        for base in ("/usr/share/fonts/truetype/dejavu/", ""):
            try:
                return ImageFont.truetype(base + nome, tamanho)
            except OSError:
                continue
    return ImageFont.load_default()


def cena(faixa_y):
    img = Image.new("RGB", (LARG, ALT), (216, 210, 194))
    d = ImageDraw.Draw(img, "RGBA")
    d.text((44, 30), "ARA 658 · OCR em Lote", font=fonte(38, True),
           fill=(43, 43, 38))
    d.text((46, 82), "não faz OCR: organiza texto/hOCR/TSV de quem fez",
           font=fonte(20), fill=(92, 87, 76))
    # tampa aberta em ângulo
    d.polygon([(110, 168), (560, 108), (612, 148), (162, 210)],
              fill=(69, 75, 78))
    d.polygon([(140, 160), (548, 112), (580, 138), (172, 188)],
              fill=(107, 114, 118))
    d.text((292, 136), "TAMPA ABERTA", font=fonte(16), fill=(207, 214, 210))
    # corpo + vidro + página
    d.rounded_rectangle([86, 196, 636, 596], 20, fill=(86, 93, 96))
    d.rectangle([116, 222, 606, 540], fill=(253, 252, 246),
                outline=(51, 56, 59), width=7)
    linhas = ["Ata da reunião ordinaria", "Arquivo morto caixa 12",
              "Responsável Marta Nogueira", "Inventário do arquivo centrai",
              "Pastas de contratos antigos"]
    incertas = {"ordinaria": (179, 58, 43), "morto": (217, 123, 41),
                "Marta": (217, 123, 41), "centrai": (179, 58, 43),
                "antigos": (217, 123, 41)}
    f = fonte(25)
    for i, linha in enumerate(linhas):
        x, y = 146, 252 + i * 56
        for palavra in linha.split():
            largura = d.textlength(palavra + " ", font=f)
            if palavra in incertas:
                d.rectangle([x - 3, y - 2, x + largura - 8, y + 32],
                            outline=incertas[palavra], width=3,
                            fill=(246, 201, 192, 120))
            d.text((x, y), palavra, font=f, fill=(43, 43, 38))
            x += largura
    # faixa de luz varrendo
    d.rectangle([116, faixa_y, 606, faixa_y + 22], fill=(127, 212, 193, 190))
    d.ellipse([586, 560, 604, 578], fill=(127, 212, 193))
    d.text((116, 556), "PRONTO · 127.0.0.1:6580", font=fonte(17),
           fill=(207, 214, 210))
    # painel lateral: histograma + fila
    d.rounded_rectangle([676, 150, 1056, 596], 12, fill=(244, 240, 228),
                        outline=(138, 132, 116), width=3)
    d.text((700, 172), "Painel do lote", font=fonte(27, True),
           fill=(43, 43, 38))
    d.text((700, 214), "31 palavras · média 82.45%", font=fonte(20),
           fill=(43, 43, 38))
    hist = [("<50", 2, (179, 58, 43)), ("50-70", 3, (217, 123, 41)),
            ("70-85", 1, (201, 162, 39)), ("85-95", 6, (93, 138, 74)),
            (">=95", 7, (46, 111, 94))]
    for i, (faixa, n, cor) in enumerate(hist):
        y = 258 + i * 34
        d.text((700, y), faixa, font=fonte(17), fill=(43, 43, 38))
        d.rectangle([770, y + 2, 770 + n * 32, y + 20], fill=cor)
        d.text((780 + n * 32, y), str(n), font=fonte(17), fill=(43, 43, 38))
    d.text((700, 442), "Fila de revisão", font=fonte(24, True),
           fill=(43, 43, 38))
    for i, item in enumerate(["centrai · 38%", "ordinaria · 44%",
                              "Marta · 57.3%", "morto · 62.7%"]):
        d.text((700, 482 + i * 28), item, font=fonte(19),
               fill=(179, 58, 43))
    return img


def main():
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)
    cena(360).save(assets / "print.png")
    quadros = [cena(230 + i * 44) for i in range(8)]
    quadros += list(reversed(quadros))
    quadros[0].save(assets / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=140, loop=0)
    print("assets/print.png e assets/demo.gif gerados")


if __name__ == "__main__":
    main()
