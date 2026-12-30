"""Expanded conversation panel for the overlay."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from desktop.theme import BORDER, CYAN, MUTED, NAVY, PANEL, SOFT_WHITE


class ExpandedPanel(QWidget):
    interrupt_requested = Signal()
    microphone_toggled = Signal(bool)
    history_requested = Signal()
    memories_requested = Signal()
    memory_delete_requested = Signal(int)
    settings_requested = Signal()
    diagnostics_requested = Signal()
    closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._mic_enabled = True
        self.setWindowTitle("PIXEL")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(400, 460)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        card = QWidget(self)
        card.setObjectName("card")
        card.setStyleSheet(
            f"""
            QWidget#card {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 18px;
            }}
            QLabel {{ color: {SOFT_WHITE}; background: transparent; }}
            QTextEdit, QListWidget {{
                background: {NAVY};
                color: {SOFT_WHITE};
                border: 1px solid {BORDER};
                border-radius: 10px;
                padding: 8px;
            }}
            QPushButton {{
                background: rgba(47, 123, 255, 40);
                color: {SOFT_WHITE};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 6px 10px;
            }}
            QPushButton:hover {{ background: rgba(62, 224, 255, 50); }}
            """
        )
        layout = QVBoxLayout(card)
        header = QHBoxLayout()
        title = QLabel("PIXEL")
        title.setStyleSheet(f"color: {CYAN}; font-size: 16px; font-weight: 600;")
        self.state_label = QLabel("Disponível")
        self.state_label.setStyleSheet(f"color: {MUTED};")
        close_btn = QPushButton("Fechar")
        close_btn.clicked.connect(self._close)
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.state_label)
        header.addWidget(close_btn)
        layout.addLayout(header)

        self.user_label = QLabel("Você: —")
        self.user_label.setWordWrap(True)
        layout.addWidget(self.user_label)
        self.reply_view = QTextEdit()
        self.reply_view.setReadOnly(True)
        self.reply_view.setPlaceholderText("A conversa atual aparece aqui.")
        layout.addWidget(self.reply_view, 1)
        self.memory_list = QListWidget()
        self.memory_list.hide()
        layout.addWidget(self.memory_list, 1)

        self.level_label = QLabel("Áudio: silêncio")
        self.level_label.setStyleSheet(f"color: {MUTED};")
        layout.addWidget(self.level_label)

        row_one = QHBoxLayout()
        self.interrupt_btn = QPushButton("Interromper")
        self.mic_btn = QPushButton("Microfone ligado")
        history_btn = QPushButton("Histórico")
        self.interrupt_btn.clicked.connect(self.interrupt_requested.emit)
        self.mic_btn.clicked.connect(self._toggle_mic)
        history_btn.clicked.connect(self.history_requested.emit)
        row_one.addWidget(self.interrupt_btn)
        row_one.addWidget(self.mic_btn)
        row_one.addWidget(history_btn)
        layout.addLayout(row_one)

        row_two = QHBoxLayout()
        memories_btn = QPushButton("Memórias")
        settings_btn = QPushButton("Configurações")
        diagnostics_btn = QPushButton("Diagnóstico")
        self.delete_memory_btn = QPushButton("Excluir")
        memories_btn.clicked.connect(self.memories_requested.emit)
        settings_btn.clicked.connect(self.settings_requested.emit)
        diagnostics_btn.clicked.connect(self.diagnostics_requested.emit)
        self.delete_memory_btn.clicked.connect(self._delete_selected_memory)
        self.delete_memory_btn.hide()
        row_two.addWidget(memories_btn)
        row_two.addWidget(settings_btn)
        row_two.addWidget(diagnostics_btn)
        row_two.addWidget(self.delete_memory_btn)
        layout.addLayout(row_two)
        root.addWidget(card)

    def set_state(self, text: str) -> None:
        self.state_label.setText(text)

    def set_user_text(self, text: str) -> None:
        self.user_label.setText(f"Você: {text}")

    def set_assistant_text(self, text: str) -> None:
        self._show_conversation()
        self.reply_view.setPlainText(text)

    def append_history(self, lines: list[str]) -> None:
        self._show_conversation()
        self.reply_view.setPlainText("\n\n".join(lines) if lines else "Ainda não há conversa gravada.")

    def show_memories(self, items: list[tuple[int, str]]) -> None:
        self.reply_view.hide()
        self.memory_list.show()
        self.delete_memory_btn.show()
        self.memory_list.clear()
        if not items:
            empty = QListWidgetItem("Ainda não há memórias persistentes.")
            empty.setData(Qt.ItemDataRole.UserRole, None)
            self.memory_list.addItem(empty)
            return
        for memory_id, content in items:
            item = QListWidgetItem(content)
            item.setData(Qt.ItemDataRole.UserRole, memory_id)
            self.memory_list.addItem(item)

    def set_level(self, rms: float) -> None:
        if rms < 0.01:
            self.level_label.setText("Áudio: silêncio")
        elif rms < 0.05:
            self.level_label.setText("Áudio: baixo")
        else:
            self.level_label.setText("Áudio: ativo")

    def set_microphone_enabled(self, enabled: bool) -> None:
        self._mic_enabled = enabled
        self.mic_btn.setText("Microfone ligado" if enabled else "Microfone mudo")

    def _show_conversation(self) -> None:
        self.memory_list.hide()
        self.delete_memory_btn.hide()
        self.reply_view.show()

    def _toggle_mic(self) -> None:
        self.set_microphone_enabled(not self._mic_enabled)
        self.microphone_toggled.emit(self._mic_enabled)

    def _delete_selected_memory(self) -> None:
        item = self.memory_list.currentItem()
        if item is None:
            return
        memory_id = item.data(Qt.ItemDataRole.UserRole)
        if memory_id is None:
            return
        self.memory_delete_requested.emit(int(memory_id))

    def _close(self) -> None:
        self.hide()
        self.closed.emit()
