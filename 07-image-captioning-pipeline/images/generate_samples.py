"""Run this script once to create the 5 sample PNG images."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent


def make_office_desk():
    img = Image.new("RGB", (640, 480), "#F5F0E8")
    d = ImageDraw.Draw(img)
    d.rectangle([60, 280, 580, 420], fill="#8B6914", outline="#5C4A0E", width=3)
    d.rectangle([120, 160, 420, 280], fill="#2D2D2D", outline="#111", width=2)
    d.rectangle([130, 170, 410, 270], fill="#1A73E8")
    d.ellipse([460, 200, 560, 300], fill="#C0392B")
    d.rectangle([440, 290, 480, 420], fill="#7F8C8D")
    d.rectangle([200, 100, 340, 285], fill="#ECF0F1", outline="#BDC3C7", width=2)
    d.text((210, 110), "OFFICE DESK", fill="#2C3E50")
    d.text((210, 130), "Workspace Setup", fill="#7F8C8D")
    img.save(OUT / "office_desk.png")


def make_street_market():
    img = Image.new("RGB", (640, 480), "#87CEEB")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 320, 640, 480], fill="#8B7355")
    colors = ["#E74C3C", "#F39C12", "#27AE60", "#8E44AD", "#2980B9"]
    for i, color in enumerate(colors):
        x = 20 + i * 120
        d.rectangle([x, 200, x + 110, 320], fill=color)
        d.polygon([(x - 10, 200), (x + 55, 140), (x + 120, 200)], fill=color)
    d.text((220, 60), "STREET MARKET", fill="#2C3E50")
    d.text((210, 85), "Fresh Produce & Goods", fill="#5D4E37")
    for i in range(8):
        d.ellipse([50 + i * 70, 310, 90 + i * 70, 350], fill="#F1C40F")
    img.save(OUT / "street_market.png")


def make_cat_window():
    img = Image.new("RGB", (640, 480), "#D4E8F5")
    d = ImageDraw.Draw(img)
    d.rectangle([50, 60, 590, 420], fill="#F5DEB3", outline="#8B6914", width=8)
    d.line([320, 60, 320, 420], fill="#8B6914", width=6)
    d.line([50, 240, 590, 240], fill="#8B6914", width=6)
    d.rectangle([55, 65, 315, 235], fill="#87CEEB")
    d.ellipse([60, 70, 310, 230], fill="#87CEEB")
    d.ellipse([180, 340, 280, 410], fill="#808080")
    d.polygon([(180, 340), (200, 290), (220, 340)], fill="#808080")
    d.polygon([(240, 340), (260, 290), (280, 340)], fill="#808080")
    d.ellipse([185, 350, 275, 405], fill="#A0A0A0")
    d.ellipse([205, 365, 225, 385], fill="#2C3E50")
    d.ellipse([235, 365, 255, 385], fill="#2C3E50")
    d.rectangle([330, 250, 410, 415], fill="#228B22")
    d.text((400, 70), "CAT", fill="#5D4E37")
    d.text((385, 90), "at Window", fill="#7F8C8D")
    img.save(OUT / "cat_window.png")


def make_chart_data():
    img = Image.new("RGB", (640, 480), "#FFFFFF")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 640, 480], fill="#FAFAFA", outline="#E0E0E0", width=2)
    d.text((200, 20), "QUARTERLY REVENUE CHART", fill="#1A1A2E")
    heights = [180, 240, 200, 290]
    labels = ["Q1", "Q2", "Q3", "Q4"]
    values = ["$1.2M", "$1.6M", "$1.4M", "$2.1M"]
    bar_colors = ["#3498DB", "#2ECC71", "#E67E22", "#9B59B6"]
    base_y = 400
    for i, (h, label, val, color) in enumerate(zip(heights, labels, values, bar_colors)):
        x = 80 + i * 130
        d.rectangle([x, base_y - h, x + 80, base_y], fill=color)
        d.text((x + 25, base_y + 8), label, fill="#333")
        d.text((x + 10, base_y - h - 20), val, fill="#333")
    d.line([60, 40, 60, 410], fill="#333", width=2)
    d.line([60, 410, 600, 410], fill="#333", width=2)
    img.save(OUT / "chart_data.png")


def make_book_cover():
    img = Image.new("RGB", (640, 480), "#1A1A2E")
    d = ImageDraw.Draw(img)
    d.rectangle([80, 40, 560, 440], fill="#16213E", outline="#0F3460", width=4)
    d.rectangle([100, 60, 540, 420], fill="#0F3460")
    d.line([80, 240, 560, 240], fill="#E94560", width=3)
    d.text((150, 100), "AI FUNDAMENTALS", fill="#E94560")
    d.text((170, 135), "A Practical Guide", fill="#FFFFFF")
    d.text((140, 170), "Machine Learning &", fill="#A0AEC0")
    d.text((145, 195), "Deep Learning", fill="#A0AEC0")
    d.ellipse([240, 270, 400, 380], fill="#E94560")
    d.text((260, 305), "2nd", fill="#FFFFFF")
    d.text((248, 330), "Edition", fill="#FFFFFF")
    d.text((180, 390), "TuningFolks Press", fill="#718096")
    img.save(OUT / "book_cover.png")


if __name__ == "__main__":
    make_office_desk()
    make_street_market()
    make_cat_window()
    make_chart_data()
    make_book_cover()
    print("Generated 5 sample images in", OUT)
