"""Five-slide CampusBite business case for Swiggy Food for Thought 2.0."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

INK = RGBColor(0x14, 0x11, 0x0F)
PAPER = RGBColor(0xF4, 0xEF, 0xE6)
EMBER = RGBColor(0xE8, 0x5D, 0x04)
WHITE = RGBColor(0xFF, 0xFA, 0xF3)
LEAF = RGBColor(0x2D, 0x6A, 0x4F)
MUTED = RGBColor(0x5C, 0x4F, 0x45)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "presentation" / "CampusBite_Business_Case.pptx"


def add_bg(slide, color):
    fill = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    fill.line.fill.background()
    fill.fill.solid()
    fill.fill.fore_color.rgb = color
    spTree = slide.shapes._spTree
    sp = fill._element
    spTree.remove(sp)
    spTree.insert(2, sp)


def bar(slide, color=EMBER):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), Inches(7.5))
    shape.line.fill.background()
    shape.fill.solid()
    shape.fill.fore_color.rgb = color


def textbox(slide, l, t, w, h, text, size=18, bold=False, color=INK, font="Calibri", align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    return box


def bullets(slide, l, t, w, h, items, size=16, color=INK):
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.size = Pt(size)
        p.font.color.rgb = color
        p.font.name = "Calibri"
        p.space_after = Pt(8)
    return box


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # 1
    s = prs.slides.add_slide(blank)
    add_bg(s, PAPER)
    bar(s)
    textbox(s, 0.6, 0.28, 12, 0.35, "CAMPUSBITE  ·  SWIGGY FOOD FOR THOUGHT 2.0", 12, True, EMBER)
    textbox(s, 0.6, 0.7, 12, 1.1, "Campus Insight", 40, True, INK, "Georgia")
    textbox(
        s,
        0.6,
        1.7,
        12,
        0.8,
        "Hostel students already want the same Swiggy order. The drop-off is coordination, not cuisine.",
        20,
        False,
        MUTED,
    )
    bullets(
        s,
        0.6,
        2.6,
        6.2,
        4.2,
        [
            "Problem: group dinners stall on veg rules, unequal wallets, and who pays delivery.",
            "Behaviour: chat threads try to split a cart; solo orders pay the fee five times.",
            "Primary research: survey live in-product. Findings are not invented.",
            "Ordering frequency — awaiting campus survey.",
            "Average budget — awaiting campus survey.",
            "Group habit & coordination pain — awaiting campus survey.",
            "Interest in CampusBite — awaiting campus survey.",
        ],
        16,
    )
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.3), Inches(2.6), Inches(5.3), Inches(3.8))
    box.fill.solid()
    box.fill.fore_color.rgb = INK
    box.line.fill.background()
    textbox(s, 7.55, 2.85, 4.9, 0.4, "Do not fabricate stats", 14, True, EMBER)
    textbox(
        s,
        7.55,
        3.35,
        4.9,
        2.7,
        "Until fieldwork is complete, this slide must show placeholders. "
        "The prototype stores real survey rows in SQLite. Replace this panel with counts only after N is honest.",
        16,
        False,
        WHITE,
    )

    # 2
    s = prs.slides.add_slide(blank)
    add_bg(s, PAPER)
    bar(s)
    textbox(s, 0.6, 0.28, 12, 0.35, "PROPOSED SOLUTION", 12, True, EMBER)
    textbox(s, 0.6, 0.7, 12, 1, "CampusBite + Budget Fairness Engine", 34, True, INK, "Georgia")
    textbox(
        s,
        0.6,
        1.7,
        12,
        0.7,
        "A student-group layer that complements Swiggy Food MCP — not a competing delivery network.",
        18,
        False,
        MUTED,
    )
    bullets(
        s,
        0.6,
        2.5,
        6,
        4.4,
        [
            "Room codes for hostel groups; each student declares a hard cap.",
            "One restaurant per cart (Swiggy constraint), shared delivery.",
            "Engine: split delivery → reserve GST → fill plates under each cap.",
            "Conflicts are named. Over-budget requires explicit confirmation.",
            "Official tools only: search_restaurants, menus, cart, coupons, place_food_order, track_food_order.",
            "OAuth 2.1 + PKCE. Simulated mode is labelled until a real token exists.",
        ],
        16,
    )
    bullets(
        s,
        7.1,
        2.5,
        5.5,
        4.4,
        [
            "Why it is unique",
            "Optimises contribution fairness, not just dish ranking.",
            "Transparent steps a student can audit.",
            "Protects the poorest wallet in the room so the order still happens.",
            "Turns abandoned WhatsApp carts into one Swiggy checkout.",
        ],
        16,
    )

    # 3
    s = prs.slides.add_slide(blank)
    add_bg(s, PAPER)
    bar(s)
    textbox(s, 0.6, 0.28, 12, 0.35, "USER JOURNEY", 12, True, EMBER)
    textbox(s, 0.6, 0.7, 12, 0.9, "From room code to hostel gate", 34, True, INK, "Georgia")
    steps = [
        ("01", "Create", "Host names hostel + group. Unique 6-character room code."),
        ("02", "Join", "Friends enter their own budget and veg preference."),
        ("03", "Discover", "Browse sample or live MCP restaurants and menus."),
        ("04", "Optimise", "AI recommends a feasible combination and explains why."),
        ("05", "Confirm", "Each student accepts their rupee split. Then simulated or live place."),
        ("06", "Track", "Timeline is labelled simulated unless track_food_order is authorised."),
    ]
    for i, (num, title, body) in enumerate(steps):
        col = i % 3
        row = i // 3
        left = 0.6 + col * 4.2
        top = 1.9 + row * 2.5
        card = s.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(3.9), Inches(2.2)
        )
        card.fill.solid()
        card.fill.fore_color.rgb = WHITE
        card.line.color.rgb = RGBColor(0xE6, 0xDC, 0xCC)
        textbox(s, left + 0.2, top + 0.15, 3.5, 0.35, num, 14, True, EMBER)
        textbox(s, left + 0.2, top + 0.5, 3.5, 0.4, title, 20, True, INK)
        textbox(s, left + 0.2, top + 1.0, 3.5, 0.9, body, 14, False, MUTED)

    # 4
    s = prs.slides.add_slide(blank)
    add_bg(s, PAPER)
    bar(s)
    textbox(s, 0.6, 0.28, 12, 0.35, "BUSINESS IMPACT  ·  ASSUMPTIONS LABELLED", 12, True, EMBER)
    textbox(s, 0.6, 0.7, 12, 0.9, "Why this grows Swiggy, not a clone", 32, True, INK, "Georgia")
    bullets(
        s,
        0.6,
        1.8,
        12,
        5.2,
        [
            "Assumption A: a share of hostel group chats fail to convert. CampusBite recovers those checkouts (directionally positive for transactions; magnitude unknown until pilot).",
            "Assumption B: one shared delivery replaces several solo fees → students more willing to order (frequency). Not a promise of +X%.",
            "Assumption C: fairness raises completed basket vs the lowest wallet dropping out → potential increase in group order value vs abandoned carts.",
            "Retention: room codes and repeat hostel graphs are high-frequency dinner networks. KPI is 7-day reorder in the same PG, not vanity MAU.",
            "Engagement: CampusBite AI is a Swiggy Food MCP client. Swiggy keeps logistics, restaurants, and payment; CampusBite feeds organised carts.",
            "Projection policy: no invented GMV. Pilot should report conversion from ‘group created’ → ‘order locked’ before any national model.",
        ],
        16,
    )

    # 5
    s = prs.slides.add_slide(blank)
    add_bg(s, PAPER)
    bar(s)
    textbox(s, 0.6, 0.28, 12, 0.35, "EXECUTION PLAN", 12, True, EMBER)
    textbox(s, 0.6, 0.7, 12, 0.9, "Pilot, cost, risk, KPIs", 34, True, INK, "Georgia")
    bullets(
        s,
        0.6,
        1.7,
        6.2,
        5.3,
        [
            "Weeks 1–2: 2 hostels, 30 survey responses, prototype walkthroughs.",
            "Weeks 3–4: allowlist redirect URI; supervised live MCP on a test account.",
            "Weeks 5–8: 5 campuses, RA intern + designer, measure conversion.",
            "Estimated pilot cost (assumption): ₹1.5–2.5L (hosting, intern stipend, research incentives, legal review). Not a funded budget.",
            "Implementation: FastAPI + SQLite now; Postgres + Swiggy OAuth in pilot.",
        ],
        15,
    )
    bullets(
        s,
        7.0,
        1.7,
        5.6,
        5.3,
        [
            "Risks: OAuth allowlisting delay; one-restaurant cart constraint; payment collection still on Swiggy; SQLite not for scale.",
            "KPIs: group→confirm rate; % carts within all caps; delivery saving vs solo; time-to-lock vs WhatsApp; zero fake-success incidents; live MCP error rate.",
            "Success: students finish a fair group order they would have abandoned.",
        ],
        15,
    )
    textbox(s, 0.6, 6.9, 12, 0.35, "CampusBite  ·  complements Swiggy Food MCP  ·  mcp.swiggy.com/builders/docs", 12, False, MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
