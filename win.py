import re
import html
import sys
import sounddevice as sd
import soundfile as sf
import numpy as np
import time as timelib
from voice import Voice
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QPushButton,
    QVBoxLayout,
    QLabel,
    QHBoxLayout,
    QLineEdit,
    QSystemTrayIcon,
    QMenu,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QTextEdit,
    QToolButton,
    QFileDialog,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
    QPolygon,
    QCursor,
    QTextCursor,
    QGuiApplication,
)
from PySide6.QtCore import (
    Qt,
    QRect,
    Signal,
    QObject,
    QEvent,
    QPoint,
    QSize,
    QTimer,
    QEasingCurve,
    QPropertyAnimation,
    QByteArray,
)
from PySide6.QtSvg import QSvgRenderer
from agent import Agent, WorkerService
from vosk import KaldiRecognizer, Model
import json


ICON_COLOR = "#c4c7c5"
ICON_DIM = "#5f6368"
ICON_ACTIVE = "#a8c7fa"
ACCENT_COLOR = "#a8c7fa"

_SVG = {
    "sparkle": (
        '<path d="M12 2l1.7 6.3L20 10l-6.3 1.7L12 18l-1.7-6.3L4 10l6.3-1.7L12 2z"/>'
        '<path d="M19 2l.6 2.2L22 5l-2.4.8L19 8l-.6-2.2L16 5l2.4-.8L19 2z"/>'
    ),
    "volume_up": (
        '<path d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05'
        'c1.48-.73 2.5-2.25 2.5-4.02zM14 3.23v2.06c2.89.86 5 3.54 5 6.71'
        's-2.11 5.85-5 6.71v2.06c4.01-.91 7-4.49 7-8.77s-2.99-7.86-7-8.77z"/>'
    ),
    "more": (
        '<path d="M12 8c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm0 2c-1.1 0-2 .9-2 2'
        's.9 2 2 2 2-.9 2-2-.9-2-2-2zm0 6c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z"/>'
    ),
    "copy": (
        '<path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14'
        'c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/>'
    ),
    "share": (
        '<path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7'
        's-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 1.66 0 3-1.34 3-3'
        's-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9'
        'c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16'
        'c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92s2.92-1.31 2.92-2.92'
        's-1.31-2.92-2.92-2.92z"/>'
    ),
    "like": (
        '<path d="M1 21h4V9H1v12zm22-11c0-1.1-.9-2-2-2h-6.31l.95-4.57.03-.32'
        'c0-.41-.17-.79-.44-1.06L14.17 1 7.59 7.59C7.22 7.95 7 8.45 7 9v10'
        'c0 1.1.9 2 2 2h9c.83 0 1.54-.5 1.84-1.22l3.02-7.05c.09-.23.14-.47.14-.73v-2z"/>'
    ),
    "dislike": (
        '<path d="M15 3H6c-.83 0-1.54.5-1.84 1.22l-3.02 7.05c-.09.23-.14.47-.14.73v2'
        'c0 1.1.9 2 2 2h6.31l-.95 4.57-.03.32c0 .41.17.79.44 1.06L9.83 23l6.59-6.59'
        'c.36-.36.58-.86.58-1.41V5c0-1.1-.9-2-2-2zm4 0v12h4V3h-4z"/>'
    ),
    "regenerate": (
        '<path d="M12 6v3l4-4-4-4v3c-4.42 0-8 3.58-8 8 0 1.57.46 3.03 1.24 4.26'
        'L6.7 14.8c-.45-.83-.7-1.79-.7-2.8 0-3.31 2.69-6 6-6zm6.76 1.74L17.3 9.2'
        'c.44.84.7 1.79.7 2.8 0 3.31-2.69 6-6 6v-3l-4 4 4 4v-3c4.42 0 8-3.58 8-8'
        '0-1.57-.46-3.03-1.24-4.26z"/>'
    ),
    "report": (
        '<path d="M12 5.99L19.53 19H4.47L12 5.99M12 2L1 21h22L12 2zm1 14h-2v2h2v-2z'
        'm0-6h-2v4h2v-4z"/>'
    ),
    "select": (
        '<path d="M2.5 4v3h5v12h3V7h5V4h-13zm19 12h-9v3h9v-3z"/>'
    ),
}


def svg_icon(name, color=ICON_COLOR, size=20):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'width="{size}" height="{size}" fill="{color}">{_SVG[name]}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


_TOKEN_RE = re.compile(
    r"(?P<comment>#[^\n]*|//[^\n]*|/\*[\s\S]*?\*/)|"
    r"(?P<string>\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')|"
    r"(?P<decorator>@[A-Za-z_]\w*)|"
    r"(?P<number>\b\d+(?:\.\d+)?\b)|"
    r"(?P<keyword>\b(?:def|class|return|if|elif|else|for|while|in|not|and|or|is|import|from|as|"
    r"with|try|except|finally|raise|lambda|yield|async|await|pass|break|continue|global|nonlocal|"
    r"None|True|False|const|let|var|function|new|this|null|undefined|true|false|echo|print|public|"
    r"private|static|void|int|float|str|bool)\b)|"
    r"(?P<func>\b[A-Za-z_]\w*(?=\())",
    re.DOTALL,
)

_CODE_COLORS = {
    "comment": "#7a848f",
    "string": "#98c379",
    "decorator": "#e5c07b",
    "number": "#d19a66",
    "keyword": "#c678dd",
    "func": "#61afef",
}


def escape_html(text):
    return html.escape(text, quote=False)


def highlight_code(code):
    parts = []
    pos = 0
    for match in _TOKEN_RE.finditer(code):
        if match.start() > pos:
            parts.append(escape_html(code[pos : match.start()]))
        kind = match.lastgroup
        style = f"color:{_CODE_COLORS.get(kind, '#d4d4d4')}"
        if kind == "comment":
            style += ";font-style:italic"
        parts.append(f'<span style="{style}">{escape_html(match.group())}</span>')
        pos = match.end()
    parts.append(escape_html(code[pos:]))
    return "".join(parts)


def inline_markdown(text):
    value = escape_html(text)
    stored = []

    def stash(fragment):
        key = f"\x00{len(stored)}\x00"
        stored.append(fragment)
        return key

    value = re.sub(
        r"`([^`]+)`",
        lambda m: stash(
            f'<code style="color:#c3e88d;background-color:#23242a;">'
            f"{escape_html(m.group(1))}</code>"
        ),
        value,
    )
    value = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: (
            f'<a href="{m.group(2)}" style="color:{ACCENT_COLOR};'
            f'text-decoration:underline;">{m.group(1)}</a>'
        ),
        value,
    )
    value = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", value)
    value = re.sub(r"__([^_]+)__", r"<b>\1</b>", value)
    value = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", value)
    value = re.sub(r"(?<!_)_([^_\n]+)_(?!_)", r"<i>\1</i>", value)
    value = re.sub(r"~~([^~]+)~~", r"<s>\1</s>", value)
    for index, fragment in enumerate(stored):
        value = value.replace(f"\x00{index}\x00", fragment)
    return value


def base_direction(text):
    for char in text or "":
        code = ord(char)
        if 0x0590 <= code <= 0x08FF or 0xFB1D <= code <= 0xFEFC or 0x10800 <= code <= 0x10FFF:
            return "rtl"
        if 0x41 <= code <= 0x7A:
            return "ltr"
    return "auto"


def render_markdown(text):
    if not text:
        return ""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    index = 0
    total = len(lines)
    heading_sizes = {1: "18px", 2: "16px", 3: "15px", 4: "14px", 5: "14px", 6: "13px"}

    def is_special(raw, next_line=""):
        stripped = raw.strip()
        if not stripped:
            return False
        if stripped.startswith("```") or stripped.startswith("~~~"):
            return True
        if re.match(r"^#{1,6}\s", stripped) or stripped.startswith(">"):
            return True
        if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", raw):
            return True
        if "|" in stripped and next_line and re.match(r"^\s*\|?[\s:|-]+\|", next_line):
            return True
        return False

    while index < total:
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            index += 1
            continue

        if stripped.startswith("```") or stripped.startswith("~~~"):
            fence = stripped[:3]
            index += 1
            code_lines = []
            while index < total and not lines[index].strip().startswith(fence):
                code_lines.append(lines[index])
                index += 1
            index += 1
            out.append(
                '<pre style="background-color:#1b1c21;color:#d4d4d4;padding:10px 12px;'
                'margin:8px 0;border-radius:8px;"><code style="font-family:monospace;">'
                f"{highlight_code(chr(10).join(code_lines))}</code></pre>"
            )
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            out.append(
                f'<h{level} style="color:#ffffff;font-size:{heading_sizes[level]};'
                f'font-weight:600;margin:10px 0 4px 0;">'
                f"{inline_markdown(heading.group(2))}</h{level}>"
            )
            index += 1
            continue

        if len(stripped) >= 3 and set(stripped) <= set("-*_ "):
            out.append('<hr style="border:none;border-top:1px solid #3a3a46;margin:10px 0;">')
            index += 1
            continue

        if (
            "|" in stripped
            and index + 1 < total
            and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[index + 1])
        ):
            headers = [cell.strip() for cell in stripped.strip("|").split("|")]
            index += 2
            rows = []
            while index < total and "|" in lines[index] and lines[index].strip():
                rows.append([cell.strip() for cell in lines[index].strip().strip("|").split("|")])
                index += 1
            head_html = "".join(
                '<th style="background-color:#23242a;color:#ffffff;border:1px solid #3a3a46;'
                f'padding:6px 10px;">{inline_markdown(cell)}</th>'
                for cell in headers
            )
            body_html = ""
            for row in rows:
                cells = "".join(
                    '<td style="border:1px solid #3a3a46;padding:6px 10px;color:#dfe3ea;">'
                    f"{inline_markdown(cell)}</td>"
                    for cell in row
                )
                body_html += f"<tr>{cells}</tr>"
            out.append(
                '<table border="0" cellspacing="0" cellpadding="0" '
                'style="border-collapse:collapse;margin:8px 0;">'
                f"<tr>{head_html}</tr>{body_html}</table>"
            )
            continue

        if stripped.startswith(">"):
            quote_lines = []
            while index < total and lines[index].strip().startswith(">"):
                quote_lines.append(lines[index].strip()[1:].strip())
                index += 1
            out.append(
                '<blockquote style="color:#b9c7d9;border-left:3px solid #8ab4f8;'
                'padding-left:12px;margin:8px 0;">'
                f"{inline_markdown(chr(1).join(quote_lines)).replace(chr(1), '<br>')}"
                "</blockquote>"
            )
            continue

        if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", line):
            ordered = bool(re.match(r"^\s*\d+[.)]\s+", line))
            items = []
            while index < total:
                item_match = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$", lines[index])
                if not item_match:
                    break
                items.append(inline_markdown(item_match.group(1)))
                index += 1
            tag = "ol" if ordered else "ul"
            list_html = "".join(f'<li style="margin:3px 0;">{item}</li>' for item in items)
            out.append(
                f'<{tag} style="margin:6px 0;padding-left:22px;color:#dfe3ea;">'
                f"{list_html}</{tag}>"
            )
            continue

        paragraph = []
        while index < total and lines[index].strip():
            next_line = lines[index + 1] if index + 1 < total else ""
            if is_special(lines[index], next_line):
                break
            paragraph.append(lines[index].strip())
            index += 1
        if paragraph:
            body = inline_markdown(chr(1).join(paragraph)).replace(chr(1), "<br>")
            out.append(f'<p style="margin:6px 0;color:#dfe3ea;">{body}</p>')

    direction = base_direction(text)
    dir_attr = f' dir="{direction}"' if direction != "auto" else ""
    return f'<div{dir_attr} style="color:#dfe3ea;">{"".join(out)}</div>'


class ActionButton(QToolButton):
    def __init__(self, icon, tooltip, parent=None):
        super().__init__(parent)
        self.setObjectName("ActionButton")
        self.setIcon(icon)
        self.setIconSize(QSize(19, 19))
        self.setToolTip(tooltip)
        self.setFixedSize(34, 34)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))


class MoreMenu(QMenu):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._animation = None

    def showEvent(self, event):
        super().showEvent(event)
        if self._animation is None:
            self._animation = QPropertyAnimation(self, b"windowOpacity")
            self._animation.setDuration(150)
            self._animation.setEasingCurve(QEasingCurve.Type.OutQuad)
        self.setWindowOpacity(0.0)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.start()


class MessageActionBar(QWidget):
    read_aloud = Signal()
    copy_requested = Signal()
    share_requested = Signal()
    liked = Signal(bool)
    disliked = Signal(bool)
    regenerate = Signal()
    report = Signal()
    select_text = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ActionBar")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.read_btn = ActionButton(svg_icon("volume_up"), "قراءة بصوت عالٍ")
        self.copy_btn = ActionButton(svg_icon("copy"), "نسخ النص")
        self.share_btn = ActionButton(svg_icon("share"), "مشاركة الرد")
        self.dislike_btn = ActionButton(svg_icon("dislike"), "رد غير مفيد")
        self.like_btn = ActionButton(svg_icon("like"), "رد مفيد")
        self.more_btn = ActionButton(svg_icon("more"), "خيارات إضافية")

        self.like_btn.setCheckable(True)
        self.dislike_btn.setCheckable(True)

        for button in (
            self.read_btn,
            self.copy_btn,
            self.share_btn,
            self.dislike_btn,
            self.like_btn,
            self.more_btn,
        ):
            layout.addWidget(button)
        layout.addStretch(1)

        self.read_btn.clicked.connect(lambda _=False: self.read_aloud.emit())
        self.copy_btn.clicked.connect(lambda _=False: self.copy_requested.emit())
        self.share_btn.clicked.connect(lambda _=False: self.share_requested.emit())
        self.more_btn.clicked.connect(self._show_more)
        self.like_btn.toggled.connect(self._on_like)
        self.dislike_btn.toggled.connect(self._on_dislike)

    def _on_like(self, checked):
        if checked:
            self.dislike_btn.setChecked(False)
        self.like_btn.setIcon(svg_icon("like", ICON_ACTIVE if checked else ICON_COLOR))
        self.liked.emit(checked)

    def _on_dislike(self, checked):
        if checked:
            self.like_btn.setChecked(False)
        self.dislike_btn.setIcon(svg_icon("dislike", ICON_ACTIVE if checked else ICON_COLOR))
        self.disliked.emit(checked)

    def _show_more(self):
        menu = MoreMenu(self)
        regenerate_action = menu.addAction(svg_icon("regenerate"), "إعادة توليد الرد")
        copy_action = menu.addAction(svg_icon("copy"), "نسخ النص")
        report_action = menu.addAction(svg_icon("report"), "الإبلاغ عن الرد")
        select_action = menu.addAction(svg_icon("select"), "تحديد النص")
        chosen = menu.exec(self.more_btn.mapToGlobal(QPoint(0, self.more_btn.height())))
        if chosen == regenerate_action:
            self.regenerate.emit()
        elif chosen == copy_action:
            self.copy_requested.emit()
        elif chosen == report_action:
            self.report.emit()
        elif chosen == select_action:
            self.select_text.emit()

    def flash(self, button, message):
        previous = button.toolTip()
        button.setToolTip(message)
        QTimer.singleShot(1300, lambda: button.setToolTip(previous))

    def set_busy(self, busy):
        self.read_btn.setEnabled(not busy)
        self.read_btn.setIcon(svg_icon("volume_up", ICON_DIM if busy else ICON_COLOR))


class MessageBubble(QWidget):
    read_aloud = Signal()
    copy_requested = Signal()
    share_requested = Signal()
    liked = Signal(bool)
    disliked = Signal(bool)
    regenerate = Signal()
    report = Signal()
    select_requested = Signal()
    resized = Signal()

    def __init__(self):
        super().__init__()
        self.max_height = 520
        self._raw_text = ""
        self._streaming = False
        self._animations = ()
        self._follow_timer = QTimer(self)
        self._follow_timer.setSingleShot(True)
        self._follow_timer.timeout.connect(self._refit)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 16, 12, 0)
        outer.setSpacing(0)

        card = QFrame(self)
        card.setObjectName("MessageCard")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setColor(QColor(0, 0, 0, 185))
        shadow.setOffset(0, 6)
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 14, 12)
        layout.setSpacing(8)

        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)
        sparkle = QLabel()
        sparkle.setPixmap(svg_icon("sparkle", ACCENT_COLOR, 18).pixmap(18, 18))
        name = QLabel("حمداي")
        name.setObjectName("AssistantName")
        badge = QLabel("AI")
        badge.setObjectName("AssistantBadge")
        self.stream_label = QLabel("...")
        self.stream_label.setObjectName("StreamingLabel")
        self.stream_label.hide()
        header_layout.addWidget(sparkle)
        header_layout.addWidget(name)
        header_layout.addWidget(badge)
        header_layout.addStretch(1)
        header_layout.addWidget(self.stream_label)
        layout.addWidget(header)

        self.modelmessage = QTextEdit()
        self.modelmessage.setObjectName("ModelMessage")
        self.modelmessage.setReadOnly(True)
        self.modelmessage.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction
        )
        self.modelmessage.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.modelmessage.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.modelmessage.document().setDocumentMargin(0)
        layout.addWidget(self.modelmessage)

        self.actions = MessageActionBar()
        layout.addWidget(self.actions)

        self.actions.read_aloud.connect(self.read_aloud.emit)
        self.actions.copy_requested.connect(self.copy_requested.emit)
        self.actions.share_requested.connect(self.share_requested.emit)
        self.actions.liked.connect(self.liked.emit)
        self.actions.disliked.connect(self.disliked.emit)
        self.actions.regenerate.connect(self.regenerate.emit)
        self.actions.report.connect(self.report.emit)
        self.actions.select_text.connect(self.select_requested.emit)

    @property
    def raw_text(self):
        return self._raw_text

    @property
    def plain_text(self):
        return self.modelmessage.toPlainText().strip()

    def set_markdown(self, text):
        self._raw_text = text or ""
        direction = base_direction(self._raw_text)
        if direction == "rtl":
            self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        elif direction == "ltr":
            self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.modelmessage.setHtml(render_markdown(self._raw_text))
        self._refit()

    def begin_stream(self):
        self._streaming = True
        self.modelmessage.clear()
        self.stream_label.show()
        self.actions.set_busy(True)

    def append_stream_chunk(self, chunk):
        if not self._streaming:
            self.begin_stream()
        cursor = self.modelmessage.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(chunk)
        self.modelmessage.setTextCursor(cursor)
        self._follow_timer.start(60)

    def end_stream(self, text=None):
        self._streaming = False
        self.stream_label.hide()
        self.actions.set_busy(False)
        self.set_markdown(self.plain_text if text is None else text)

    def _refit(self):
        if self.width() > 0:
            self.fit(self.width())

    def fit(self, width):
        self.setFixedWidth(width)
        document = self.modelmessage.document()
        document.setTextWidth(max(120, width - 90))
        content_height = int(document.size().height()) + 118
        height = max(110, min(content_height, self.max_height))
        if height != self.height():
            self.setFixedHeight(height)
            self.resized.emit()

    def fade_in(self):
        for previous in self._animations:
            if hasattr(previous, "stop"):
                previous.stop()
        effect = QGraphicsOpacityEffect(self)
        effect.setOpacity(0.0)
        self.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity")
        animation.setDuration(240)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(
            lambda current=effect: self.setGraphicsEffect(None)
            if self.graphicsEffect() is current
            else None
        )
        animation.start()
        self._animations = (animation, effect)

    def animate_in(self, *_):
        self.show()
        self.fade_in()


class MainWindow(QWidget):
    BUBBLE_GAP = 14
    TASKBAR_GAP = 16
    SCREEN_MARGIN = 16
    MAX_BUBBLE_HEIGHT = 520
    BASE_WIDTH = 600
    changeMode = Signal()
    send_btn_clicked = Signal()
    record_btn_clicked = Signal()
    regenerate = Signal()

    STYLE_SHEET = """
        QWidget#Card {
            background: rgba(28, 29, 34, 0.96);
            border: 1px solid rgba(255, 255, 255, 0.07);
            border-radius: 30px;
        }
        QWidget#MessageCard {
            background: rgba(18, 19, 23, 0.94);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 24px;
        }
        QLabel#UserMessage {
            background: #2c3e55;
            color: #eaf1fb;
            border-radius: 10px;
            padding: 8px 12px;
            font-size: 14px;
        }
        QLabel#AssistantName {
            color: #e8eaf0;
            font-size: 13px;
            font-weight: 600;
        }
        QLabel#AssistantBadge {
            color: #a8c7fa;
            font-size: 10px;
            border: 1px solid rgba(168, 199, 250, 0.35);
            border-radius: 8px;
            padding: 1px 6px;
        }
        QLabel#StreamingLabel {
            color: #9aa0a6;
            font-size: 15px;
        }
        QTextEdit#ModelMessage {
            background: transparent;
            color: #dfe3ea;
            border: none;
            font-size: 14px;
            selection-background-color: #3c6fb5;
        }
        QLineEdit#Input {
            background: rgba(36, 37, 42, 0.95);
            color: #f2f2f6;
            border: 1px solid rgba(255, 255, 255, 0.10);
            border-radius: 16px;
            padding: 8px 14px;
            font-size: 14px;
            selection-background-color: #3c6fb5;
        }
        QLineEdit#Input:focus {
            border: 1px solid rgba(168, 199, 250, 0.65);
        }
        QPushButton {
            background: rgba(255, 255, 255, 0.07);
            color: #f5f5f7;
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 12px;
            padding: 6px 12px;
            font-size: 13px;
        }
        QPushButton:hover {
            background: rgba(255, 255, 255, 0.12);
        }
        QPushButton:pressed {
            background: rgba(255, 255, 255, 0.05);
        }
        QPushButton#RecordButton {
            background: #b3261e;
            border-color: #cf453d;
            font-weight: bold;
        }
        QPushButton#RecordButton:hover {
            background: #c83229;
        }
        QPushButton#SendButton {
            background: #3d6fd1;
            border-color: #5a8ae8;
            font-weight: bold;
        }
        QPushButton#SendButton:hover {
            background: #477ee0;
        }
        QPushButton#ExitButton {
            background: transparent;
            border: none;
            color: #b9b9c4;
            font-size: 16px;
            padding: 0px;
        }
        QPushButton#ExitButton:hover {
            color: #ff6b6b;
        }
        QPushButton#SoundCheck {
            background: transparent;
            border: none;
            padding: 0px;
        }
        QPushButton#SoundCheck:hover {
            background: rgba(255, 255, 255, 0.10);
        }
        QToolButton#ActionButton {
            background: transparent;
            border: none;
            border-radius: 17px;
            padding: 0px;
        }
        QToolButton#ActionButton:hover {
            background: rgba(255, 255, 255, 0.09);
        }
        QToolButton#ActionButton:pressed {
            background: rgba(255, 255, 255, 0.14);
        }
        QToolButton#ActionButton:checked {
            background: rgba(168, 199, 250, 0.18);
        }
        QToolTip {
            background: #2a2b31;
            color: #e8eaf0;
            border: 1px solid rgba(255, 255, 255, 0.10);
            border-radius: 8px;
            padding: 5px 9px;
        }
        QMenu {
            background: #23242a;
            border: 1px solid rgba(255, 255, 255, 0.10);
            border-radius: 12px;
            padding: 6px;
        }
        QMenu::item {
            padding: 8px 26px 8px 14px;
            border-radius: 8px;
            color: #e3e3e8;
            font-size: 13px;
        }
        QMenu::item:selected {
            background: rgba(168, 199, 250, 0.16);
        }
        QMenu::separator {
            height: 1px;
            background: rgba(255, 255, 255, 0.08);
            margin: 4px 10px;
        }
    """

    @staticmethod
    def make_icon(kind, color):
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(color))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if kind == "mic":
            painter.drawRoundedRect(QRect(12, 5, 8, 14), 4, 4)
            painter.drawArc(QRect(9, 11, 14, 12), 0, 180 * 16)
            painter.drawLine(16, 23, 16, 28)
            painter.drawLine(12, 28, 20, 28)
        elif kind == "stop":
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(QRect(10, 10, 12, 12), 2, 2)
        elif kind == "send":
            painter.drawPolygon(
                QPolygon(
                    [
                        QPoint(5, 16),
                        QPoint(27, 6),
                        QPoint(20, 26),
                        QPoint(16, 18),
                        QPoint(5, 16),
                    ]
                )
            )
            painter.drawLine(16, 18, 27, 6)
        elif kind in ("sound_on", "sound_off"):
            painter.setBrush(QColor(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPolygon(
                QPolygon(
                    [
                        QPoint(5, 13),
                        QPoint(10, 13),
                        QPoint(16, 8),
                        QPoint(16, 24),
                        QPoint(10, 19),
                        QPoint(5, 19),
                    ]
                )
            )
            if kind == "sound_on":
                painter.setBrush(Qt.BrushStyle.NoBrush)
                pen.setWidth(2)
                painter.setPen(pen)
                painter.drawArc(QRect(18, 11, 8, 10), -60 * 16, 120 * 16)
                painter.drawArc(QRect(21, 7, 13, 18), -60 * 16, 120 * 16)
            else:
                pen.setWidth(2)
                painter.setPen(pen)
                painter.drawLine(21, 12, 28, 20)
                painter.drawLine(28, 12, 21, 20)
        elif kind == "close":
            painter.drawLine(10, 10, 22, 22)
            painter.drawLine(22, 10, 10, 22)

        painter.end()
        return QIcon(pixmap)

    @staticmethod
    def platform_name():
        return QGuiApplication.platformName()

    @classmethod
    def absolute_positioning_supported(cls):
        return cls.platform_name() in ("windows", "xcb", "cocoa", "minimal", "offscreen")

    def workarea_bottom(self):
        return self.work_geometry().bottom()

    def work_geometry(self):
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return QRect(0, 0, 800, 600)
        return screen.availableGeometry()

    def _warn_positioning_limit(self):
        if getattr(self, "_position_warning_shown", False):
            return
        self._position_warning_shown = True
        print(
            f"[layout] platform={self.platform_name()} cannot guarantee "
            "application-driven window positioning; move() is best-effort"
        )

    def reposition_window(self, *_):
        area = self.work_geometry()
        x = area.center().x() - self.width() // 2
        y = area.bottom() - self.TASKBAR_GAP - self.height()
        self.home_pos = QPoint(x, y)
        if not self.absolute_positioning_supported():
            self._warn_positioning_limit()
        if self.pos() != self.home_pos:
            self.move(self.home_pos)

    def update_geometry(self, *_):
        if getattr(self, "_updating_geometry", False):
            return
        self._updating_geometry = True
        try:
            area = self.work_geometry()
            width = min(self.BASE_WIDTH, max(280, area.width() - 2 * self.SCREEN_MARGIN))
            self.setFixedWidth(width)
            input_height = self.card.sizeHint().height()
            gap = self.BUBBLE_GAP if not self.message_host.isHidden() else 0
            chrome = 10 + 14
            usable = area.height() - 2 * self.SCREEN_MARGIN - self.TASKBAR_GAP
            max_bubble = usable - input_height - gap - chrome
            self.bubble.max_height = max(80, min(self.MAX_BUBBLE_HEIGHT, max_bubble))
            self.bubble.fit(width - 20)
            self.message_host.layout().activate()
            self.layout().invalidate()
            self.layout().activate()
            self.adjustSize()
        finally:
            self._updating_geometry = False
        self.reposition_window()

    def show_message(self):
        self.message_host.show()
        self.bubble.show()
        self.update_geometry()
        self.bubble.fade_in()

    def hide_message(self):
        self.bubble.hide()
        self.message_host.hide()
        self.update_geometry()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.home_pos = QPoint()
        self._updating_geometry = False
        self._position_warning_shown = False

        self.sound = False
        self.sound_on_icon = self.make_icon("sound_on", "#d8d8e0")
        self.sound_off_icon = self.make_icon("sound_off", "#d8d8e0")

        self.check_sound = QPushButton()
        self.check_sound.setObjectName("SoundCheck")
        self.check_sound.setCheckable(True)
        self.check_sound.setIcon(self.sound_off_icon)
        self.check_sound.setIconSize(QSize(18, 18))
        self.check_sound.setToolTip("الصوت")
        self.check_sound.setFixedSize(32, 32)
        self.check_sound.toggled.connect(self.on_sound_toggled)
        self.show_show_message_worker = None
        self.stream = None
        self.audio = []
        self.recording = False
        self.speak_worker = None

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(self.STYLE_SHEET)

        self.bubble = MessageBubble()
        self.bubble.setStyleSheet(self.STYLE_SHEET)
        self.modelmessage = self.bubble.modelmessage
        self._connect_bubble_actions()
        self.bubble.resized.connect(self.update_geometry)
        QApplication.instance().installEventFilter(self)
        QApplication.instance().applicationStateChanged.connect(self.on_app_state)
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            screen.geometryChanged.connect(lambda *_: self.update_geometry())
            screen.availableGeometryChanged.connect(lambda *_: self.update_geometry())

        self.recorder = Voice.Recorder()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 14)
        outer.setSpacing(0)

        self.message_host = QWidget(self)
        message_layout = QVBoxLayout(self.message_host)
        message_layout.setContentsMargins(0, 0, 0, self.BUBBLE_GAP)
        message_layout.setSpacing(0)
        message_layout.addWidget(self.bubble)
        self.message_host.hide()
        outer.addWidget(self.message_host)

        self.card = QFrame(self)
        self.card.setObjectName("Card")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setColor(QColor(0, 0, 0, 170))
        shadow.setOffset(0, 4)
        self.card.setGraphicsEffect(shadow)
        outer.addWidget(self.card)

        Rlayout = QVBoxLayout(self.card)
        Rlayout.setContentsMargins(14, 12, 14, 12)
        Rlayout.setSpacing(8)

        self.taskBar = QWidget()
        Wlayout = QHBoxLayout(self.taskBar)
        Wlayout.setContentsMargins(0, 0, 0, 0)
        Wlayout.setSpacing(8)
        Rlayout.addWidget(self.taskBar)

        self.record_icon = self.make_icon("mic", "#ffffff")
        self.stop_icon = self.make_icon("stop", "#ffffff")

        self.button = QPushButton()
        self.button.setObjectName("RecordButton")
        self.button.setIcon(self.record_icon)
        self.button.setIconSize(QSize(18, 18))
        self.button.setToolTip("ابدأ التسجيل")
        self.button.setFixedSize(40, 32)
        self.button.clicked.connect(self.record_btn_clicked.emit)

        self.exit_btn = QPushButton()
        self.exit_btn.setObjectName("ExitButton")
        self.exit_btn.setIcon(self.make_icon("close", "#b9b9c4"))
        self.exit_btn.setIconSize(QSize(14, 14))
        self.exit_btn.setToolTip("إغلاق")
        self.exit_btn.setFixedSize(26, 26)

        self.send_btn = QPushButton()
        self.send_btn.setObjectName("SendButton")
        self.send_btn.setIcon(self.make_icon("send", "#ffffff"))
        self.send_btn.setIconSize(QSize(20, 20))
        self.send_btn.setToolTip("إرسال")
        self.send_btn.setFixedSize(40, 32)

        self.input = QLineEdit()
        self.input.setObjectName("Input")
        self.input.setPlaceholderText("اسأل حمداي...")

        Wlayout.addWidget(self.exit_btn)
        Wlayout.addWidget(self.send_btn)
        Wlayout.addWidget(self.input)
        Wlayout.addWidget(self.check_sound)
        Wlayout.addWidget(self.button)

        self.send_btn.clicked.connect(lambda x: self.send_btn_clicked.emit())
        self.exit_btn.clicked.connect(lambda r: sys.exit(1))

    def _connect_bubble_actions(self):
        self.bubble.read_aloud.connect(self.on_read_aloud)
        self.bubble.copy_requested.connect(self.on_copy_message)
        self.bubble.share_requested.connect(self.on_share_message)
        self.bubble.select_requested.connect(self.on_select_text)
        self.bubble.report.connect(self.on_report_message)
        self.bubble.regenerate.connect(self.regenerate.emit)
        self.bubble.liked.connect(self.on_liked)
        self.bubble.disliked.connect(self.on_disliked)

    def on_read_aloud(self):
        text = self.bubble.plain_text
        if not text or (self.speak_worker and self.speak_worker.isRunning()):
            return
        self.bubble.actions.set_busy(True)
        self.speak_worker = WorkerService(Agent.speek, text=text)
        self.speak_worker.finished.connect(self._on_speak_finished)
        self.speak_worker.start()

    def _on_speak_finished(self, _=None):
        self.bubble.actions.set_busy(False)

    def on_copy_message(self):
        text = self.bubble.raw_text
        if not text:
            return
        QApplication.clipboard().setText(text)
        self.bubble.actions.flash(self.bubble.actions.copy_btn, "تم النسخ")

    def on_share_message(self):
        text = self.bubble.raw_text
        if not text:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "مشاركة الرد", "response.md", "Markdown (*.md);;Text (*.txt)"
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as output:
                    output.write(text)
                self.bubble.actions.flash(self.bubble.actions.share_btn, "تم الحفظ")
            except OSError as error:
                print(f"Share failed: {error}")

    def on_select_text(self):
        cursor = self.modelmessage.textCursor()
        cursor.select(QTextCursor.SelectionType.Document)
        self.modelmessage.setTextCursor(cursor)
        self.modelmessage.setFocus()

    def on_report_message(self):
        from pathlib import Path

        report_dir = Path.home() / ".local" / "share" / "hamedi" / "reports"
        try:
            report_dir.mkdir(parents=True, exist_ok=True)
            report_path = report_dir / f"report_{int(timelib.time())}.txt"
            report_path.write_text(
                self.bubble.raw_text or "", encoding="utf-8"
            )
            self.bubble.actions.flash(self.bubble.actions.more_btn, "تم إرسال البلاغ")
        except OSError as error:
            print(f"Report failed: {error}")

    def on_liked(self, checked):
        if checked:
            self.bubble.actions.flash(self.bubble.actions.like_btn, "شكراً لتقييمك")

    def on_disliked(self, checked):
        if checked:
            self.bubble.actions.flash(self.bubble.actions.dislike_btn, "شكراً لملاحظتك")

    def send_message(self):
        if self.recording:
            self.toggle_recording()

        text = self.input.text().strip()

        if not text:
            return
        self.hide_message()
        print("sending...")
        self.input.clear()
        worker = WorkerService(Agent.send, text=text)
        worker.finished.connect(self.show_model_message)
        self.show_show_message_worker = worker
        self.show_show_message_worker.start()

    def set_markdown(self, text):
        self.bubble.set_markdown(text)

    def on_sound_toggled(self, checked):
        self.check_sound.setIcon(self.sound_on_icon if checked else self.sound_off_icon)
        self.check_sound.setToolTip("الصوت" if checked else "بدون صوت")

    def show_model_message(self, t):
        print("show model message")
        self.set_markdown(Agent.res)
        self.show_message()
        self.raise_()
        if self.check_sound.isChecked():
            self.sound_worker = WorkerService(Agent.speek, text=Agent.res)
            self.sound_worker.start()

    def eventFilter(self, watched, event):
        if (
            event.type() == QEvent.Type.MouseButtonPress
            and not self.message_host.isHidden()
        ):
            pos = event.globalPosition().toPoint()
            if not self.geometry().contains(pos):
                self.hide_message()
        return super().eventFilter(watched, event)

    def on_app_state(self, state):
        if state != Qt.ApplicationState.ApplicationActive:
            self.hide_message()
            self.changeMode.emit()
            print(f"------------------Window emited changeMode----------")

    def apply_bubble_pos(self):
        self.reposition_window()

    def apply_home_pos(self):
        self.reposition_window()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.update_geometry)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reposition_window()

    def hideEvent(self, event):
        self.hide_message()
        super().hideEvent(event)

    def listen_mode(self):
        self.listening = True
        self.hide()
        print("Linten mode....")
        try:
            timelib.sleep(5)
            self.show()

        except Exception as e:
            print(f"[LISTEN_MODE] Error: {e}")

    def toggle_recording(self):
        if not self.recorder.recording:
            self.recorder.start()
            self.button.setIcon(self.stop_icon)
            self.button.setToolTip("إيقاف التسجيل")
        else:
            self.recorder.stop()
            self.button.setIcon(self.record_icon)
            self.button.setToolTip("ابدأ التسجيل")
