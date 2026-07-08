import sys
import json
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QScrollArea, QPushButton, QLabel, QTextEdit, QLineEdit,
    QFrame, QSplitter, QFileDialog, QMessageBox, QSizePolicy,
    QComboBox, QColorDialog, QToolButton
)
from PyQt6.QtCore import Qt, QPoint, QRect, QRectF
from PyQt6.QtGui import (
    QPixmap, QFont, QPalette, QColor, QPainter, QPen, QWheelEvent,
    QTextCharFormat, QTextCursor
)

# ── カラーパレット（黒寄り藍色テーマ） ──────────────────────────────
C_BG         = "#0d1b2a"   # アプリ背景（深紺）
C_SURFACE    = "#112240"   # カード・パネル背景
C_SURFACE2   = "#1a2f4a"   # 少し明るいサーフェス
C_BORDER     = "#1e3a5f"   # ボーダー
C_ACCENT     = "#4a90d9"   # アクセントブルー
C_ACCENT_HOV = "#357abd"   # アクセントホバー
C_DANGER     = "#c0392b"   # 削除ボタン
C_DANGER_HOV = "#a93226"
C_SUCCESS    = "#1e8449"   # PDF生成ボタン
C_SUCCESS_HOV= "#196f3d"
C_TEXT       = "#d0e4f7"   # 本文テキスト
C_TEXT_DIM   = "#7fa8c9"   # 薄テキスト
C_INPUT_BG   = "#0a1628"   # 入力欄背景
C_WARN_BG    = "#1a1a00"   # 注意事項背景
C_WARN_BORDER= "#665500"   # 注意事項ボーダー

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")
DEFAULT_CONFIG = {
    "header_fields": ["作業名", "作成日", "Rev", "作成者", "承認者", "部署"]
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_CONFIG


class ZoomableImageWidget(QWidget):
    """マウスホイールでズーム、ドラッグでパンできる画像ウィジェット"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = None
        self._scale = 1.0
        self._offset = QPoint(0, 0)
        self._drag_start = None
        self._drag_offset = None
        self.setMinimumSize(200, 200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(
            f"background: {C_INPUT_BG}; border: 2px dashed {C_BORDER}; border-radius: 6px;"
        )
        self._placeholder = True

    def set_pixmap(self, pixmap):
        self._pixmap = pixmap
        self._placeholder = False
        self._fit_to_widget()
        self.setStyleSheet(
            f"background: {C_INPUT_BG}; border: 2px solid {C_ACCENT}; border-radius: 6px;"
        )
        self.update()

    def _fit_to_widget(self):
        if not self._pixmap:
            return
        w, h = self.width(), self.height()
        sx = w / self._pixmap.width()
        sy = h / self._pixmap.height()
        self._scale = min(sx, sy) * 0.95
        self._center_image()

    def _center_image(self):
        if not self._pixmap:
            return
        iw = self._pixmap.width() * self._scale
        ih = self._pixmap.height() * self._scale
        self._offset = QPoint(
            int((self.width() - iw) / 2),
            int((self.height() - ih) / 2)
        )

    def _output_rect(self):
        """PDF出力範囲を示す矩形（ウィジェット内に余白8pxでフィット）"""
        margin = 8
        return QRect(margin, margin, self.width() - margin * 2, self.height() - margin * 2)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        if self._pixmap and not self._placeholder:
            iw = int(self._pixmap.width() * self._scale)
            ih = int(self._pixmap.height() * self._scale)
            painter.drawPixmap(self._offset.x(), self._offset.y(), iw, ih, self._pixmap)

            # ── PDF出力範囲 枠 ──
            out_rect = self._output_rect()
            # 枠外を暗くするオーバーレイ
            overlay_color = QColor(0, 0, 0, 100)
            painter.fillRect(0, 0, self.width(), out_rect.top(), overlay_color)
            painter.fillRect(0, out_rect.bottom(), self.width(), self.height() - out_rect.bottom(), overlay_color)
            painter.fillRect(0, out_rect.top(), out_rect.left(), out_rect.height(), overlay_color)
            painter.fillRect(out_rect.right(), out_rect.top(), self.width() - out_rect.right(), out_rect.height(), overlay_color)

            # 白破線枠
            pen = QPen(QColor(255, 255, 255, 200))
            pen.setWidth(2)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawRect(out_rect)

            # ラベル
            painter.setPen(QColor(255, 255, 255, 210))
            painter.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            painter.drawText(out_rect.left() + 6, out_rect.top() + 16, "PDF出力範囲")

            # ズーム率
            painter.setPen(QColor(200, 220, 255, 180))
            painter.setFont(QFont("Arial", 9))
            painter.drawText(6, self.height() - 6,
                             f"×{self._scale:.2f}  ホイール:ズーム  ドラッグ:移動  ダブルクリック:リセット")
        else:
            painter.setPen(QColor(C_TEXT_DIM))
            painter.setFont(QFont("Arial", 13))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "写真をドロップ\nまたはクリックして選択")

    def wheelEvent(self, event: QWheelEvent):
        if not self._pixmap:
            return
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        # マウス位置を基準にズーム
        mouse = event.position().toPoint()
        rel_x = (mouse.x() - self._offset.x()) / self._scale
        rel_y = (mouse.y() - self._offset.y()) / self._scale
        self._scale = max(0.1, min(self._scale * factor, 10.0))
        self._offset = QPoint(
            int(mouse.x() - rel_x * self._scale),
            int(mouse.y() - rel_y * self._scale)
        )
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position().toPoint()
            self._drag_offset = QPoint(self._offset)

    def mouseMoveEvent(self, event):
        if self._drag_start and self._pixmap:
            delta = event.position().toPoint() - self._drag_start
            self._offset = self._drag_offset + delta
            self.update()

    def mouseReleaseEvent(self, event):
        self._drag_start = None
        self._drag_offset = None

    def mouseDoubleClickEvent(self, event):
        # ダブルクリックでフィットにリセット
        if self._pixmap:
            self._fit_to_widget()
            self.update()

    def resizeEvent(self, event):
        if self._pixmap and self._placeholder is False:
            self._fit_to_widget()
        super().resizeEvent(event)


class StepWidget(QFrame):
    def __init__(self, step_number, parent=None):
        super().__init__(parent)
        self.step_number = step_number
        self.image_path = None
        self.on_delete = None
        self.on_insert = None
        self._setup_ui()

    def _setup_ui(self):
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(
            f"QFrame {{ background: {C_SURFACE}; border: 1px solid {C_BORDER}; border-radius: 8px; }}"
        )
        self.setMinimumHeight(580)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(6)

        # ── ヘッダー行 ──
        header = QHBoxLayout()
        self.step_label = QLabel(f"STEP {self.step_number}")
        self.step_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        self.step_label.setStyleSheet(f"color: {C_ACCENT}; border: none;")
        header.addWidget(self.step_label)
        header.addStretch()

        # 画像選択ボタン
        open_btn = QPushButton("🖼 画像を選択")
        open_btn.setFixedHeight(22)
        open_btn.setStyleSheet(
            f"QPushButton {{ background: {C_SURFACE2}; color: {C_TEXT}; border-radius: 3px; "
            f"padding: 0 8px; font-size: 11px; border: 1px solid {C_BORDER}; }}"
            f"QPushButton:hover {{ background: {C_BORDER}; }}"
        )
        open_btn.clicked.connect(self._select_image_btn)
        header.addWidget(open_btn)

        insert_btn = QPushButton("＋ 下に挿入")
        insert_btn.setFixedHeight(22)
        insert_btn.setStyleSheet(
            f"QPushButton {{ background: {C_ACCENT}; color: white; border-radius: 3px; "
            f"padding: 0 8px; font-size: 11px; border: none; }}"
            f"QPushButton:hover {{ background: {C_ACCENT_HOV}; }}"
        )
        insert_btn.clicked.connect(lambda: self.on_insert(self) if self.on_insert else None)
        header.addWidget(insert_btn)

        delete_btn = QPushButton("✕ 削除")
        delete_btn.setFixedHeight(22)
        delete_btn.setStyleSheet(
            f"QPushButton {{ background: {C_DANGER}; color: white; border-radius: 3px; "
            f"padding: 0 8px; font-size: 11px; border: none; }}"
            f"QPushButton:hover {{ background: {C_DANGER_HOV}; }}"
        )
        delete_btn.clicked.connect(lambda: self.on_delete(self) if self.on_delete else None)
        header.addWidget(delete_btn)
        root.addLayout(header)

        # ── 本体：左＝画像 / 右＝コメント ──
        body = QHBoxLayout()
        body.setSpacing(10)

        # 左：ズーム・パン対応画像ウィジェット
        self.photo_widget = ZoomableImageWidget()
        self.photo_widget.setCursor(Qt.CursorShape.OpenHandCursor)
        self.photo_widget.setAcceptDrops(True)
        self.photo_widget.dragEnterEvent = self._drag_enter
        self.photo_widget.dropEvent = self._drop_image
        # クリックで画像選択（プレースホルダー時）
        _orig_press = self.photo_widget.mousePressEvent
        def _photo_press(e, _orig=_orig_press):
            if self.photo_widget._placeholder:
                self._select_image_btn()
            else:
                _orig(e)
        self.photo_widget.mousePressEvent = _photo_press
        body.addWidget(self.photo_widget, 6)

        # 右：コメント＋注意事項
        right = QVBoxLayout()
        right.setSpacing(4)

        comment_lbl = QLabel("作業内容")
        comment_lbl.setStyleSheet(f"color: {C_TEXT_DIM}; font-size: 11px; border: none;")
        right.addWidget(comment_lbl)

        # ── 書式ツールバー ──
        toolbar = QHBoxLayout()
        toolbar.setSpacing(3)

        # フォントサイズ
        self.font_size_box = QComboBox()
        for sz in [10, 12, 14, 16, 18, 20, 24, 28, 32]:
            self.font_size_box.addItem(f"{sz}pt", sz)
        self.font_size_box.setCurrentIndex(2)   # デフォルト14pt
        self.font_size_box.setFixedWidth(70)
        self.font_size_box.setFixedHeight(22)
        self.font_size_box.setStyleSheet(
            f"QComboBox {{ background: {C_SURFACE2}; color: {C_TEXT}; border: 1px solid {C_BORDER}; "
            f"border-radius: 3px; padding: 0 4px; font-size: 11px; }}"
            f"QComboBox QAbstractItemView {{ background: {C_SURFACE}; color: {C_TEXT}; "
            f"selection-background-color: {C_ACCENT}; }}"
        )
        self.font_size_box.currentIndexChanged.connect(self._apply_font_size)
        toolbar.addWidget(self.font_size_box)

        def fmt_btn(label, tip, callback):
            btn = QToolButton()
            btn.setText(label)
            btn.setToolTip(tip)
            btn.setFixedSize(26, 22)
            btn.setStyleSheet(
                f"QToolButton {{ background: {C_SURFACE2}; color: {C_TEXT}; border: 1px solid {C_BORDER}; "
                f"border-radius: 3px; font-size: 12px; }}"
                f"QToolButton:hover {{ background: {C_ACCENT}; }}"
                f"QToolButton:checked {{ background: {C_ACCENT}; }}"
            )
            btn.clicked.connect(callback)
            return btn

        toolbar.addWidget(fmt_btn("B", "太字 (Ctrl+B)", self._toggle_bold))
        toolbar.addWidget(fmt_btn("I", "斜体 (Ctrl+I)", self._toggle_italic))
        toolbar.addWidget(fmt_btn("U", "下線 (Ctrl+U)", self._toggle_underline))

        # 文字色ボタン
        self.color_btn = QPushButton("🎨 文字色")
        self.color_btn.setFixedHeight(22)
        self.color_btn.setStyleSheet(
            f"QPushButton {{ background: {C_SURFACE2}; color: {C_TEXT}; border: 1px solid {C_BORDER}; "
            f"border-radius: 3px; padding: 0 6px; font-size: 11px; }}"
            f"QPushButton:hover {{ background: {C_ACCENT}; }}"
        )
        self.color_btn.clicked.connect(self._pick_color)
        toolbar.addWidget(self.color_btn)

        # リセット
        reset_btn = QPushButton("✕ 書式解除")
        reset_btn.setFixedHeight(22)
        reset_btn.setStyleSheet(
            f"QPushButton {{ background: {C_SURFACE2}; color: {C_TEXT_DIM}; border: 1px solid {C_BORDER}; "
            f"border-radius: 3px; padding: 0 6px; font-size: 11px; }}"
            f"QPushButton:hover {{ background: {C_DANGER}; color: white; }}"
        )
        reset_btn.clicked.connect(self._reset_format)
        toolbar.addWidget(reset_btn)
        toolbar.addStretch()
        right.addLayout(toolbar)

        # テキスト本体
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("作業内容を入力してください...")
        self.text_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.text_edit.setStyleSheet(
            f"QTextEdit {{ border: 1px solid {C_BORDER}; border-radius: 4px; "
            f"background: {C_INPUT_BG}; color: {C_TEXT}; padding: 4px; }}"
        )
        # デフォルトフォントサイズ 14pt
        default_font = QFont("Arial", 14)
        self.text_edit.setFont(default_font)
        right.addWidget(self.text_edit, 1)

        note_lbl = QLabel("⚠️  注意事項")
        note_lbl.setStyleSheet(f"color: {C_TEXT_DIM}; font-size: 11px; border: none;")
        right.addWidget(note_lbl)

        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("注意事項（任意）")
        self.note_edit.setFixedHeight(28)
        self.note_edit.setStyleSheet(
            f"QLineEdit {{ border: 1px solid {C_WARN_BORDER}; border-radius: 4px; "
            f"background: {C_WARN_BG}; color: {C_TEXT}; padding: 2px 6px; }}"
        )
        right.addWidget(self.note_edit)

        body.addLayout(right, 4)
        root.addLayout(body)

    def _select_image_btn(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "写真を選択", "", "画像ファイル (*.png *.jpg *.jpeg *.bmp)"
        )
        if path:
            self._load_image(path)

    def _drag_enter(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def _drop_image(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if path.lower().endswith((".png", ".jpg", ".jpeg", ".bmp")):
                self._load_image(path)

    def _load_image(self, path):
        self.image_path = path
        pixmap = QPixmap(path)
        self.photo_widget.set_pixmap(pixmap)
        self.photo_widget.setCursor(Qt.CursorShape.OpenHandCursor)

    def _apply_font_size(self):
        sz = self.font_size_box.currentData()
        fmt = QTextCharFormat()
        fmt.setFontPointSize(sz)
        self._merge_format(fmt)

    def _toggle_bold(self):
        fmt = QTextCharFormat()
        cur = self.text_edit.textCursor()
        is_bold = cur.charFormat().fontWeight() == QFont.Weight.Bold
        fmt.setFontWeight(QFont.Weight.Normal if is_bold else QFont.Weight.Bold)
        self._merge_format(fmt)

    def _toggle_italic(self):
        fmt = QTextCharFormat()
        cur = self.text_edit.textCursor()
        fmt.setFontItalic(not cur.charFormat().fontItalic())
        self._merge_format(fmt)

    def _toggle_underline(self):
        fmt = QTextCharFormat()
        cur = self.text_edit.textCursor()
        fmt.setFontUnderline(not cur.charFormat().fontUnderline())
        self._merge_format(fmt)

    def _pick_color(self):
        color = QColorDialog.getColor(QColor(C_TEXT), self, "文字色を選択")
        if color.isValid():
            fmt = QTextCharFormat()
            fmt.setForeground(color)
            self._merge_format(fmt)
            self.color_btn.setStyleSheet(
                f"QPushButton {{ background: {color.name()}; color: white; border: 1px solid {C_BORDER}; "
                f"border-radius: 3px; padding: 0 6px; font-size: 11px; }}"
                f"QPushButton:hover {{ background: {C_ACCENT}; }}"
            )

    def _reset_format(self):
        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Weight.Normal)
        fmt.setFontItalic(False)
        fmt.setFontUnderline(False)
        fmt.setForeground(QColor(C_TEXT))
        sz = self.font_size_box.currentData()
        fmt.setFontPointSize(sz)
        self._merge_format(fmt)

    def _merge_format(self, fmt):
        cursor = self.text_edit.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        cursor.mergeCharFormat(fmt)
        self.text_edit.mergeCurrentCharFormat(fmt)
        self.text_edit.setFocus()

    def get_data(self):
        return {
            "step":       self.step_number,
            "image_path": self.image_path,
            "text":       self.text_edit.toHtml(),
            "note":       self.note_edit.text(),
        }


class ChatWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        self.setStyleSheet(f"background: {C_SURFACE}; border: none;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        title = QLabel("🤖  AI アシスタント")
        title.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {C_ACCENT}; border: none;")
        layout.addWidget(title)

        self.chat_area = QTextEdit()
        self.chat_area.setReadOnly(True)
        self.chat_area.setStyleSheet(
            f"QTextEdit {{ background: {C_INPUT_BG}; border: 1px solid {C_BORDER}; "
            f"border-radius: 4px; font-size: 16px; color: {C_TEXT}; }}"
        )
        self.chat_area.setHtml(
            f"<p style='color:{C_TEXT_DIM};'>AIアシスタントが手順書作成をサポートします。<br>"
            "写真と文章を入力すると、AIが提案を行います。</p>"
        )
        layout.addWidget(self.chat_area)

        self.input_line = QTextEdit()
        self.input_line.setPlaceholderText("AIへ指示を入力…（Ctrl+Enter で送信）")
        self.input_line.setFont(QFont("Arial", 18))
        self.input_line.setFixedHeight(100)  # 18pt × 約4行
        self.input_line.setStyleSheet(
            f"QTextEdit {{ border: 1px solid {C_BORDER}; border-radius: 4px; "
            f"background: {C_INPUT_BG}; color: {C_TEXT}; padding: 4px 8px; }}"
        )
        self.input_line.installEventFilter(self)
        layout.addWidget(self.input_line)

        send_btn = QPushButton("送信  (Ctrl+Enter)")
        send_btn.setFixedHeight(28)
        send_btn.setStyleSheet(
            f"QPushButton {{ background: {C_ACCENT}; color: white; border-radius: 4px; "
            f"padding: 4px 14px; border: none; }}"
            f"QPushButton:hover {{ background: {C_ACCENT_HOV}; }}"
        )
        send_btn.clicked.connect(self._send_message)
        layout.addWidget(send_btn)

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        from PyQt6.QtGui import QKeyEvent
        if obj is self.input_line and event.type() == QEvent.Type.KeyPress:
            key_event = event
            if (key_event.key() == Qt.Key.Key_Return and
                    key_event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                self._send_message()
                return True
        return super().eventFilter(obj, event)

    def _send_message(self):
        text = self.input_line.toPlainText().strip()
        if not text:
            return
        self.add_message("👤 あなた", text, "#1a2f4a")
        self.input_line.clear()
        self.add_message("🤖 AI", "（Gemini連携はPhase 2で実装予定です）", "#0d2137")

    def add_message(self, sender, message, bg_color):
        current = self.chat_area.toHtml()
        new_msg = (
            f"<div style='background:{bg_color}; border-radius:6px; "
            f"padding:6px 10px; margin:4px 0; color:{C_TEXT};'>"
            f"<b style='color:{C_ACCENT};'>{sender}</b><br>{message}</div>"
        )
        self.chat_area.setHtml(current + new_msg)
        self.chat_area.verticalScrollBar().setValue(
            self.chat_area.verticalScrollBar().maximum()
        )


class HeaderWidget(QWidget):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.fields = config.get("header_fields", [])
        self.inputs = {}
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        for field in self.fields:
            lbl = QLabel(f"{field}：")
            lbl.setStyleSheet(f"font-size: 11px; font-weight: bold; border: none; color: {C_TEXT};")
            lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            inp = QLineEdit()
            inp.setPlaceholderText(field)
            inp.setFixedWidth(90)
            inp.setFixedHeight(22)
            inp.setStyleSheet(
                f"QLineEdit {{ border: 1px solid {C_BORDER}; border-radius: 3px; "
                f"background: {C_INPUT_BG}; color: {C_TEXT}; padding: 1px 4px; font-size: 11px; }}"
            )
            layout.addWidget(lbl)
            layout.addWidget(inp)
            self.inputs[field] = inp
        layout.addStretch()

    def get_data(self):
        return {k: v.text() for k, v in self.inputs.items()}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = load_config()
        self.steps = []
        self.orientation = "portrait"
        self.setWindowTitle("LJ作業手順書作成ツール")
        self.setMinimumSize(1100, 700)
        self._apply_palette()
        self._setup_ui()

    def _apply_palette(self):
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(C_BG))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(C_TEXT))
        palette.setColor(QPalette.ColorRole.Base, QColor(C_INPUT_BG))
        palette.setColor(QPalette.ColorRole.Text, QColor(C_TEXT))
        self.setPalette(palette)
        self.setStyleSheet(f"QMainWindow {{ background: {C_BG}; }} QWidget {{ background: {C_BG}; }}")

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        # ── ツールバー ──
        toolbar = QHBoxLayout()
        title_lbl = QLabel("LJ作業手順書作成ツール")
        title_lbl.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        title_lbl.setStyleSheet(f"color: {C_ACCENT};")
        toolbar.addWidget(title_lbl)
        toolbar.addStretch()

        orient_lbl = QLabel("用紙方向：")
        orient_lbl.setStyleSheet(f"font-size: 12px; color: {C_TEXT_DIM};")
        toolbar.addWidget(orient_lbl)

        self.portrait_btn = QPushButton("縦 A4")
        self.landscape_btn = QPushButton("横 A4")
        self._style_orient_btn(self.portrait_btn, active=True)
        self._style_orient_btn(self.landscape_btn, active=False)
        self.portrait_btn.clicked.connect(lambda: self._set_orientation("portrait"))
        self.landscape_btn.clicked.connect(lambda: self._set_orientation("landscape"))
        toolbar.addWidget(self.portrait_btn)
        toolbar.addWidget(self.landscape_btn)

        pdf_btn = QPushButton("📄 PDF を生成")
        pdf_btn.setStyleSheet(
            f"QPushButton {{ background: {C_SUCCESS}; color: white; border-radius: 4px; "
            f"padding: 6px 16px; font-weight: bold; border: none; }}"
            f"QPushButton:hover {{ background: {C_SUCCESS_HOV}; }}"
        )
        pdf_btn.clicked.connect(self._generate_pdf)
        toolbar.addWidget(pdf_btn)
        root.addLayout(toolbar)

        # ── ヘッダー情報 ──
        header_frame = QFrame()
        header_frame.setStyleSheet(
            f"QFrame {{ background: {C_SURFACE}; border: 1px solid {C_BORDER}; border-radius: 6px; }}"
        )
        header_frame.setFixedHeight(34)
        header_row = QHBoxLayout(header_frame)
        header_row.setContentsMargins(10, 4, 10, 4)
        header_row.setSpacing(6)
        header_icon = QLabel("📋")
        header_icon.setStyleSheet("border: none; font-size: 14px;")
        header_row.addWidget(header_icon)
        self.header_widget = HeaderWidget(self.config)
        header_row.addWidget(self.header_widget)
        root.addWidget(header_frame)

        # ── メインスプリッター ──
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet(
            f"QSplitter::handle {{ background: {C_BORDER}; width: 2px; }}"
        )

        # 左：手順入力
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 4, 0)
        left_layout.setSpacing(6)

        step_toolbar = QHBoxLayout()
        step_lbl = QLabel("手順入力")
        step_lbl.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        step_lbl.setStyleSheet(f"color: {C_TEXT};")
        step_toolbar.addWidget(step_lbl)
        step_toolbar.addStretch()

        add_btn = QPushButton("＋ 末尾にSTEP追加")
        add_btn.setStyleSheet(
            f"QPushButton {{ background: {C_ACCENT}; color: white; border-radius: 4px; "
            f"padding: 4px 12px; border: none; }}"
            f"QPushButton:hover {{ background: {C_ACCENT_HOV}; }}"
        )
        add_btn.clicked.connect(self._add_step)
        step_toolbar.addWidget(add_btn)
        left_layout.addLayout(step_toolbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f"QScrollArea {{ border: none; background: {C_BG}; }}"
            f"QScrollBar:vertical {{ background: {C_SURFACE}; width: 8px; border-radius: 4px; }}"
            f"QScrollBar::handle:vertical {{ background: {C_BORDER}; border-radius: 4px; }}"
        )
        self.steps_container = QWidget()
        self.steps_container.setStyleSheet(f"background: {C_BG};")
        self.steps_layout = QVBoxLayout(self.steps_container)
        self.steps_layout.setContentsMargins(4, 4, 4, 4)
        self.steps_layout.setSpacing(8)
        self.steps_layout.addStretch()
        scroll.setWidget(self.steps_container)
        left_layout.addWidget(scroll)
        splitter.addWidget(left_widget)

        # 右：チャット
        self.chat_widget = ChatWidget()
        self.chat_widget.setMinimumWidth(280)
        splitter.addWidget(self.chat_widget)

        splitter.setSizes([720, 320])
        root.addWidget(splitter)

        for _ in range(3):
            self._add_step()

    def _style_orient_btn(self, btn, active):
        if active:
            btn.setStyleSheet(
                f"QPushButton {{ background: {C_ACCENT}; color: white; border-radius: 4px; "
                f"padding: 4px 14px; font-weight: bold; border: none; }}"
            )
        else:
            btn.setStyleSheet(
                f"QPushButton {{ background: {C_SURFACE2}; color: {C_TEXT_DIM}; border-radius: 4px; "
                f"padding: 4px 14px; border: 1px solid {C_BORDER}; }}"
                f"QPushButton:hover {{ background: {C_SURFACE}; color: {C_TEXT}; }}"
            )

    def _set_orientation(self, mode):
        self.orientation = mode
        self._style_orient_btn(self.portrait_btn, mode == "portrait")
        self._style_orient_btn(self.landscape_btn, mode == "landscape")
        self.chat_widget.add_message(
            "🔄 システム",
            f"用紙方向を {'縦 A4' if mode == 'portrait' else '横 A4'} に切り替えました。",
            C_SURFACE2
        )

    def _make_step(self):
        step = StepWidget(0)
        step.on_delete = self._delete_step
        step.on_insert = self._insert_step_after
        return step

    def _add_step(self):
        if len(self.steps) >= 20:
            QMessageBox.information(self, "上限", "最大20ステップまでです。")
            return
        step = self._make_step()
        self.steps.append(step)
        self.steps_layout.insertWidget(self.steps_layout.count() - 1, step)
        self._renumber()

    def _delete_step(self, step):
        if len(self.steps) <= 1:
            QMessageBox.information(self, "削除不可", "最低1ステップは必要です。")
            return
        self.steps.remove(step)
        self.steps_layout.removeWidget(step)
        step.deleteLater()
        self._renumber()

    def _insert_step_after(self, step):
        if len(self.steps) >= 20:
            QMessageBox.information(self, "上限", "最大20ステップまでです。")
            return
        idx = self.steps.index(step)
        new_step = self._make_step()
        self.steps.insert(idx + 1, new_step)
        self.steps_layout.insertWidget(idx + 1, new_step)
        self._renumber()

    def _renumber(self):
        for i, step in enumerate(self.steps):
            step.step_number = i + 1
            step.step_label.setText(f"STEP {i + 1}")

    def _generate_pdf(self):
        QMessageBox.information(
            self, "PDF生成",
            "PDF生成機能はPhase 4で実装予定です。\n"
            f"現在の設定：{'縦 A4' if self.orientation == 'portrait' else '横 A4'}、"
            f"{len(self.steps)}ステップ"
        )


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
