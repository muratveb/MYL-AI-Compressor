from dataclasses import dataclass

from PySide6.QtGui import QColor, QPalette


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    hue: int
    light: str
    dark: str
    secondary: str


THEMES = (
    Theme("iris", "İris", 251, "#5738cc", "#ab99ff", "#58dbe0"),
    Theme("ocean", "Okyanus", 220, "#105dc8", "#7bb2ff", "#6ce3e7"),
    Theme("lagoon", "Lagün", 184, "#006e76", "#58dfdd", "#83a5ff"),
    Theme("forest", "Orman", 145, "#137143", "#6ce6a6", "#c1e47a"),
    Theme("olive", "Zeytin", 78, "#546b10", "#bbdf68", "#7ae9bc"),
    Theme("ember", "Kor", 22, "#a9490f", "#ffa276", "#ffe19b"),
    Theme("sunset", "Gün Batımı", 353, "#b23153", "#ff93b3", "#f9be78"),
    Theme("orchid", "Orkide", 301, "#9335a6", "#eea0f2", "#98a7fb"),
    Theme("glacier", "Buzul", 205, "#125981", "#9ad5f6", "#d0f9fc"),
    Theme("graphite", "Grafit", 231, "#4b526b", "#bec7e3", "#83ddc9"),
)
THEMES_BY_KEY = {theme.key: theme for theme in THEMES}


def colors(theme: Theme, dark: bool) -> dict[str, str]:
    def shade(saturation, lightness):
        return QColor.fromHsl(theme.hue, saturation, lightness).name()

    banner = dict(banner_start=shade(158, 112), banner_mid=shade(144, 83), banner_end=shade(115, 48))
    if dark:
        return dict(**banner, bg=shade(56, 13), panel=shade(48, 20), raised=shade(49, 25),
                    line=shade(48, 40), text="#f4f3ff", muted=shade(58, 172), dim=shade(60, 146),
                    strong=theme.dark, ink=shade(78, 20), hero=shade(78, 35), hero_end=shade(94, 55),
                    hover=shade(62, 35), selected=shade(72, 46), success="#75eac0",
                    danger="#ffa2ad", danger_bg="#432334", warning="#f2c583",
                    toast=shade(62, 28), secondary=theme.secondary, chip=shade(65, 33))
    return dict(**banner, bg=shade(96, 248), panel="#ffffff", raised=shade(114, 246),
                line=shade(62, 224), text=shade(86, 28), muted=shade(50, 92), dim=shade(40, 104),
                strong=theme.light, ink="#ffffff", hero=shade(110, 247), hero_end=shade(124, 234),
                hover=shade(124, 243), selected=shade(147, 235), success="#09654f",
                danger="#a32645", danger_bg="#fde8ec", warning="#865418",
                toast="#ffffff", secondary=theme.light, chip=shade(133, 238))


def palette(c: dict[str, str]) -> QPalette:
    p = QPalette()
    for role, key in (
        (QPalette.Window, "bg"), (QPalette.WindowText, "text"),
        (QPalette.Base, "panel"), (QPalette.AlternateBase, "raised"),
        (QPalette.Text, "text"), (QPalette.Button, "raised"), (QPalette.ButtonText, "text"),
        (QPalette.Highlight, "selected"), (QPalette.HighlightedText, "text"),
        (QPalette.PlaceholderText, "dim"), (QPalette.ToolTipBase, "panel"),
        (QPalette.ToolTipText, "text"), (QPalette.Link, "strong"),
    ):
        p.setColor(role, QColor(c[key]))
    return p


def stylesheet(c: dict[str, str]) -> str:
    return f"""
    QWidget {{ font-size: 13px; color: {c['text']}; }}
    QLabel {{ background: transparent; }}
    QLabel[role="muted"] {{ color: {c['muted']}; }}
    QLabel[role="small"] {{ color: {c['dim']}; font-size: 12px; }}
    QLabel[role="title"] {{ font-size: 29px; font-weight: 750; }}
    QLabel[role="section"] {{ font-size: 19px; font-weight: 700; }}
    QLabel[role="brand"] {{ font-weight: 700; font-size: 14px; }}
    QLabel[role="metric"] {{ font-size: 22px; font-weight: 750; color: {c['strong']}; }}
    QLabel[role="annotation"] {{ color: {c['strong']}; font-size: 12px; font-weight: 650; }}
    QLabel[role="chip"] {{ color: {c['strong']}; font-weight: 700; background: {c['chip']};
                           border-radius: 11px; padding: 5px 9px; }}
    QFrame#shell {{ background: {c['bg']}; border: 1px solid {c['line']}; border-radius: 17px; }}
    QFrame#shell[maximized="true"] {{ border-radius: 0; }}
    QFrame#titlebar {{ background: transparent; border-bottom: 1px solid {c['line']}; }}
    QFrame#hero {{
        border-radius: 17px;
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {c['banner_start']},
                                    stop:.52 {c['banner_mid']}, stop:1 {c['banner_end']});
    }}
    QFrame#hero QLabel {{ color: #ffffff; }}
    QFrame#hero QLabel[role="muted"] {{ color: #f8f5ff; }}
    QPushButton[role="toolTab"] {{ background: {c['panel']}; color: {c['muted']};
                                    padding: 8px 12px; border-radius: 11px; }}
    QPushButton[role="toolTab"]:hover {{ background: {c['hover']}; }}
    QPushButton[role="toolTab"]:checked {{ background: {c['selected']}; color: {c['strong']};
                                            border: 1px solid {c['strong']}; }}
    QFrame[role="card"] {{ background: {c['panel']}; border: 1px solid {c['line']}; border-radius: 15px; }}
    QFrame[role="drop"] {{ background: {c['raised']}; border: 1px dashed {c['line']}; border-radius: 12px; }}
    QFrame[role="drop"][hovered="true"] {{ background: {c['hover']}; border: 1px dashed {c['strong']}; }}
    QFrame[role="toast"] {{ background: {c['toast']}; border: 1px solid {c['strong']}; border-radius: 14px; }}
    QFrame[role="divider"] {{ background: {c['line']}; max-height: 1px; min-height: 1px; }}
    QPushButton {{ background: {c['raised']}; border: 1px solid {c['line']}; border-radius: 9px;
                   font-weight: 650; min-height: 21px; padding: 6px 12px; }}
    QPushButton:hover {{ background: {c['hover']}; border-color: {c['strong']}; }}
    QPushButton:pressed {{ background: {c['selected']}; }}
    QPushButton:focus {{ border-color: {c['strong']}; }}
    QPushButton:disabled {{ color: {c['dim']}; background: {c['bg']}; border-color: {c['line']}; }}
    QPushButton[role="primary"] {{ background: {c['strong']}; border-color: {c['strong']};
                                  color: {c['ink']}; font-weight: 750; }}
    QPushButton[role="primary"]:hover {{ background: {c['text']}; border-color: {c['text']}; color: {c['bg']}; }}
    QPushButton[role="primary"]:disabled {{ background: {c['raised']}; color: {c['muted']};
                                           border-color: {c['line']}; }}
    QPushButton[role="danger"] {{ background: {c['danger_bg']}; color: {c['danger']};
                                 border-color: {c['danger']}; }}
    QPushButton[role="ghost"], QPushButton[role="control"], QPushButton[role="close"] {{
        background: transparent; border-color: transparent;
    }}
    QPushButton[role="ghost"]:hover, QPushButton[role="control"]:hover {{
        background: {c['hover']}; border-color: {c['line']};
    }}
    QPushButton[role="close"]:hover {{ background: {c['danger_bg']}; border-color: {c['danger']}; }}
    QPushButton[role="choice"] {{ text-align: left; padding: 9px 11px; }}
    QPushButton:checked {{ background: {c['selected']}; border-color: {c['strong']}; }}
    QLineEdit, QComboBox {{ background: {c['raised']}; border: 1px solid {c['line']};
                            padding: 6px; border-radius: 7px; }}
    QComboBox[role="picker"] {{ padding: 4px 28px; border-radius: 9px; color: {c['text']};
                                 font-weight: 650; }}
    QComboBox[role="picker"]:hover, QComboBox[role="picker"]:on,
    QComboBox[role="picker"]:focus {{ border-color: {c['strong']}; background: {c['hover']}; }}
    QComboBox[role="picker"]::drop-down {{ border: 0; width: 26px; background: transparent; }}
    QComboBox[role="picker"]::down-arrow {{ image: none; width: 0; height: 0; }}
    QComboBox[role="picker"] QAbstractItemView {{ border: 1px solid {c['line']}; padding: 4px;
                                                  outline: 0; }}
    QLabel[role="legal"] {{ color: {c['muted']}; font-size: 12px; }}
    QLabel[role="credit"] {{ color: {c['strong']}; font-size: 12px; font-weight: 700; }}
    QLabel[role="legalLink"] {{ color: {c['strong']}; font-size: 12px; }}
    QFrame[role="legalRule"] {{ background: {c['line']}; max-width: 1px; min-width: 1px;
                                 max-height: 12px; min-height: 12px; }}
    QMenu, QAbstractItemView {{ background: {c['panel']}; color: {c['text']};
                                selection-background-color: {c['selected']}; }}
    QTableWidget {{ background: {c['panel']}; alternate-background-color: {c['raised']};
                    border: 0; selection-background-color: {c['selected']}; outline: 0; }}
    QTableWidget::item {{ border: 0; padding: 4px 6px; }}
    QTableWidget::item:selected {{ color: {c['text']}; background: {c['selected']}; }}
    QTableWidget::indicator, QCheckBox::indicator {{
        width: 16px; height: 16px; background: {c['raised']};
        border: 1px solid {c['dim']}; border-radius: 4px;
    }}
    QTableWidget::indicator:checked, QCheckBox::indicator:checked {{
        background: {c['strong']}; border: 4px solid {c['selected']};
    }}
    QHeaderView {{ background: {c['panel']}; }}
    QHeaderView::section {{ background: {c['panel']}; color: {c['muted']};
                           border: 0; border-bottom: 1px solid {c['line']}; padding: 7px 6px;
                           font-size: 12px; font-weight: 650; }}
    QSlider::groove:horizontal {{ height: 5px; background: {c['line']}; border-radius: 2px; }}
    QSlider::sub-page:horizontal {{ background: {c['strong']}; border-radius: 2px; }}
    QSlider::handle:horizontal {{ width: 18px; margin: -7px 0; background: {c['strong']};
                                   border: 2px solid {c['panel']}; border-radius: 9px; }}
    QSlider::handle:focus, QSlider::handle:hover {{ border-color: {c['text']}; }}
    QProgressBar {{ background: {c['line']}; border: 0; border-radius: 2px; max-height: 4px; }}
    QProgressBar::chunk {{ background: {c['strong']}; border-radius: 2px; }}
    QScrollBar:vertical {{ width: 9px; background: transparent; margin: 0; }}
    QScrollBar::handle:vertical {{ min-height: 20px; border-radius: 4px; background: {c['line']}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    QToolTip {{ background: {c['panel']}; color: {c['text']}; border: 1px solid {c['line']}; padding: 4px; }}
    """
