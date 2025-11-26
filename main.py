from collections import Counter
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import threading
import random
import time
import sys
import os


WHITE_SPACE = " \t\r\n"


def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except AttributeError:
        # _MEIPASS does not exist when running python code
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)
    
def count_and_remove(string, *str_list):
    counts = []
    for rmv in str_list:
        temp = string.split(rmv)
        counts.append(len(temp) - 1)
        string = ''.join(temp)
    return (string, *counts)


# --- thread handler ---
class ThreadHandler:

    def __init__(self):
        self.running = []
        self.thread_history = []

    def begin(self, func, delay=0):
        if func in self.running:
            return False
        self.running.append(func)

        def wrapper():
            while func in self.running:
                time.sleep(delay)
                func()

        newt = threading.Thread(target=wrapper, daemon=True)
        newt.start()
        self.thread_history.append(newt)
        return True

    def end(self, func):
        if func not in self.running:
            return False
        self.running.remove(func)
        return True

    def end_all(self):
        self.running = []

    def is_running(self, func):
        return func in self.running

    def any_running(self):
        return any(f.is_alive() for f in self.thread_history)


class QTextEdit2(QTextEdit):

    def insertFromMimeData(self, mimeData):
        if (mimeData.hasText()):
            text = mimeData.text()
            self.insertPlainText(text)
        else:
            super().insertFromMimeData(mimeData)
        

# --- main window ---
class SnagWind(QMainWindow):

    def __init__(self, title):
        super().__init__()
        # init variables
        path = resource_path(r"data\wordlists\scrabble.txt")
        with open(path) as fs:
            self.scrabble_words = fs.read().split('\n')
        path = resource_path(r"data\wordlists\commonality.txt")
        with open(path) as fs:
            self.common_words = {w: i for i, w in enumerate(fs.read().split('\n'))}
        for word in self.scrabble_words:
             if word not in self.common_words:
                self.common_words[word] = len(self.common_words)
        self.common_lets = Counter()
        for word in self.common_words:
            self.common_lets.update(word)
        self.threader = ThreadHandler()
        # set window title
        self.setWindowTitle(title)
        self.setWindowIcon(QIcon(resource_path(r"data\armasnag.ico")))
        self.setGeometry(0, 0, 700, 500)
        self.setMinimumSize(300, 200)

        # set up frame
        self.frame = QFrame(self)
        self.setCentralWidget(self.frame)
        self.grid = QGridLayout(self.frame)
        self.grid.setColumnStretch(0, 1)
        self.grid.setRowStretch(0, 1)

        # set up text boxes
        self.text_frame = QFrame(self.frame)
        self.text_grid = QGridLayout(self.text_frame)
        self.text_grid.setContentsMargins(0, 0, 0, 0)
        self.grid.addWidget(self.text_frame, 0, 0, 2, 1)
        self.toppum_text = QTextEdit2()
        self.text_grid.addWidget(self.toppum_text, 0, 0)
        self.toppum_text.textChanged.connect(self.set_middle_text)
        self.middle_text = QTextEdit2()
        self.text_grid.addWidget(self.middle_text, 1, 0)
        self.middle_text.setReadOnly(True)
        self.bottom_text = QTextEdit2()
        self.text_grid.addWidget(self.bottom_text, 2, 0)
        self.bottom_text.textChanged.connect(self.set_middle_text)
        self.left_chrs = ""
        self.over_chrs = ""

        # set up options
        self.opts_frame = QFrame(self.frame)
        self.opts_grid = QGridLayout(self.opts_frame)
        self.grid.addWidget(self.opts_frame, 1, 1)
        self.btn_case = QCheckBox("Case sensitive")
        self.btn_case.stateChanged.connect(self.set_middle_text)
        self.opts_grid.addWidget(self.btn_case, 2, 0)
        self.btn_numb = QCheckBox("Show numbers")
        self.btn_numb.stateChanged.connect(self.set_middle_text)
        self.opts_grid.addWidget(self.btn_numb, 2, 1)
        self.btn_symb = QCheckBox("Show symbols")
        self.btn_symb.stateChanged.connect(self.set_middle_text)
        self.opts_grid.addWidget(self.btn_symb, 2, 2)
        self.btn_whte = QCheckBox("Show whitespace")
        self.btn_whte.stateChanged.connect(self.set_middle_text)
        self.opts_grid.addWidget(self.btn_whte, 2, 3)
        # set up sorting dropdown
        label = QLabel("Sort order")
        label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.opts_grid.addWidget(label, 0, 0)
        self.combobox = QComboBox()
        self.combobox.addItems(["Alphabetical",
                                "Commonality",
                                "Letter Commonality",
                                "Vowel Ratio",
                                "Length",
                                "Random"])
        self.opts_grid.addWidget(self.combobox, 0, 1, 1, 2)
        self.btn_revr = QCheckBox("Reverse")
        self.opts_grid.addWidget(self.btn_revr, 0, 3)
        # set up must contain
        label = QLabel("Must contain")
        label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.opts_grid.addWidget(label, 1, 0)
        self.must_text = QLineEdit()
        self.opts_grid.addWidget(self.must_text, 1, 1, 1, 3)
        self.must_text.setFont(QFont("Arial", 14))

        # set up word list
        self.word_list = QListWidget()
        self.grid.addWidget(self.word_list, 0, 1)
        self.word_list.itemDoubleClicked.connect(self.dc_word_list)
        self.word_list.installEventFilter(self)
        self.cur_sort = ""
        self.cur_lets = ""
        self.cur_must = ""
        self.cur_wrds = []
        self.cur_fltd = []

        # create menu bars
        # file menu
        file_menu = self.menuBar().addMenu('&File')
        action = QAction("&Exit", self)
        file_menu.addAction(action)
        action.triggered.connect(self.close)
        # style menu
        style_menu = self.menuBar().addMenu('&Style')
        self.styles = {"light": ("#f0f0f0", "#ffffff", "#d0d0d0", "#000000", "#0078d7"),
                       "dark": ("#404040", "#202020", "#606060", "#ffffff", "#497ba1"),
                       "amoled": ("#101010", "#000000", "#303030", "#f0f0f0", "#b02020")}
        action_group = QActionGroup(self)
        for style in self.styles:
            action = QAction(style, self)
            style_menu.addAction(action)
            action.setCheckable(True)
            action_group.addAction(action)
            action.triggered.connect(lambda x=0,y=style: self.set_style(y))
            if style == "dark":
                style_action = action

        # suffix
        style_action.trigger()
        self.showMaximized()  # maximize window
        self.show()

    def set_style(self, name):
        back, more_back, less_back, front, accent = self.styles[name]
        style = (f"* {{background-color:{more_back}; color:{front}; selection-color:{front};"
                       f"selection-background-color:{accent};}}"
                 f"QFrame {{background-color:{back}}}"
                 f"QMenuBar {{background-color:{back};}}"
                 f"QMenuBar::item {{background-color: {back}}}"
                 f"QMenuBar::item:selected {{background-color: {less_back}}}"
                 f"QMenuBar::item:pressed {{background-color: {accent}}}"
                 f"QMenu {{background-color: {back}; border:1px solid {more_back}}}"
                 f"QTextEdit {{font-size:18pt; border:4px ridge {less_back}; background-color:{more_back}}}"
                 f"QLineEdit {{font-size:14pt; border:3px ridge {less_back}; background-color:{more_back}}}"
                 f"QListWidget {{font-size:12pt; border:4px ridge {less_back}; background-color:{more_back}}}"
                 f"QLabel {{font-size:10pt; background-color:{back}}}"
                 f"QCheckBox {{font-size:10pt; background-color:{back}}}"
                 f"QComboBox {{font-size:10pt; height:20px; border:1px solid {front}; background-color:{back}}}")
        self.setStyleSheet(style)

    def eventFilter(self, source, event):
        if event.type() == QEvent.ContextMenu and source is self.word_list:
            try:
                item_txt = self.word_list.currentItem().text()
            except AttributeError:
                return True
            menu = QMenu()
            self.Cmenu_sel = ""
            for name in ["Copy", "Insert"]:#, f"Define \"{item_txt}\""]:
                def func(x, y=name): self.Cmenu_sel = y
                action = QAction(name, self)
                action.triggered.connect(func)
                menu.addAction(action)
            menu.setStyleSheet(self.styleSheet())
            if menu.exec_(event.globalPos()):
                if self.Cmenu_sel == "Copy":
                    QApplication.clipboard().setText(item_txt)
                if self.Cmenu_sel == "Insert":
                    self.dc_word_list()
            return True

        return super().eventFilter(source, event)

    def dc_word_list(self):
        insertion = self.word_list.currentItem().text()
        pos = self.bottom_text.textCursor().position()
        cur_txt = self.bottom_text.toPlainText()
        if (pos > 0) and (cur_txt[pos-1] not in WHITE_SPACE):
            insertion = ' ' + insertion
        if (pos < len(cur_txt)) and (cur_txt[pos] not in WHITE_SPACE):
            insertion = insertion + ' '
        self.bottom_text.insertPlainText(insertion)

    def char_filter(self, string:str, override=False):
        nums = "0123456789"
        alph = "abcdefghijklmnopqrstuvwxyz"
        alph = alph + alph.upper()
        if override or not self.btn_case.isChecked():
            string = string.lower()
        if override or not self.btn_numb.isChecked():
            string = "".join(c for c in string if c not in nums)
        if override or not self.btn_symb.isChecked():
            string = "".join(c for c in string if c in alph + nums + WHITE_SPACE)
        if override or not self.btn_whte.isChecked():
            string = "".join(c for c in string if c not in WHITE_SPACE)
        else:
            string = string.replace(' ', '\u25AF')
        return string

    def set_middle_text(self, event=None):
        t_txt = Counter(self.char_filter(self.toppum_text.toPlainText()))
        b_txt = Counter(self.char_filter(self.bottom_text.toPlainText()))
        l_txt = t_txt.copy()
        l_txt.subtract(b_txt)
        self.left_chrs = "".join(sorted(l_txt.elements()))
        o_txt = b_txt.copy()
        o_txt.subtract(t_txt)
        self.over_chrs = "".join(sorted(o_txt.elements()))
        
        color_format = self.middle_text.currentCharFormat()
        self.middle_text.clear()
        color_format.setForeground(QColor("#00bb00"))
        self.middle_text.setCurrentCharFormat(color_format)
        self.middle_text.insertPlainText(self.left_chrs)
        color_format.setForeground(QColor("#cc0000"))
        self.middle_text.setCurrentCharFormat(color_format)
        self.middle_text.insertPlainText(self.over_chrs)

    def get_sort_key(self):
        method = self.combobox.currentText()
        if method == "Alphabetical":
            return lambda x: x
        elif method == "Commonality":
            return lambda x: self.common_words[x]
        elif method == "Letter Commonality":
            return lambda x:sum(self.common_lets[c] for c in x) / len(x)
        elif method == "Vowel Ratio":
            return lambda x:-len([c for c in x if c in 'aeiou']) / len(x)
        elif method == "Length":
            return lambda x: -len(x)
        elif method == "Random":
            return lambda x: random.random()

    def set_word_list(self, event=None):
        words_updated = False
        # regenerate list if letters have changed
        if self.cur_lets != self.char_filter(self.left_chrs, override=True):
            self.cur_lets = self.char_filter(self.left_chrs, override=True)
            words_updated = True
            c_txt = Counter(self.cur_lets)
            c_txt[' '] = 9000
            self.cur_wrds = []
            for word in self.scrabble_words:
                w_txt = Counter(word)
                w_txt.subtract(c_txt)
                if not [*w_txt.elements()]:
                    self.cur_wrds.append(word)
        # filter out filter str
        filter_str = self.must_text.text()
        if filter_str != self.char_filter(filter_str, override=True):
            filter_str = self.char_filter(filter_str, override=True)
            self.must_text.setText(filter_str)
        # re-filter list if filter parameters have changed
        if self.cur_must != filter_str or words_updated:
            self.cur_must = filter_str
            words_updated = True
            m_str, v_num, c_num = count_and_remove(self.cur_must, r'\v', r'\c')
            m_txt = Counter(m_str)
            self.cur_fltd = []
            for word in self.cur_wrds:
                w_txt = Counter(word)
                w_txt.subtract(m_txt)
                if min(w_txt.values()) >= 0:
                    v_count = sum(w_txt[c] for c in 'aeiou')
                    c_count = sum(w_txt[c] for c in 'bcdfghjklmnpqrstvwxyz')
                    if v_count >= v_num and c_count >= c_num:
                        self.cur_fltd.append(word)
        # re-sort list if ranking parameters have changed
        if self.cur_sort != (self.combobox.currentText(), self.btn_revr.isChecked()) or words_updated:
            self.cur_sort = (self.combobox.currentText(), self.btn_revr.isChecked())
            words_updated = True
            self.cur_fltd.sort(reverse=self.btn_revr.isChecked(), key=self.get_sort_key())
        # update list display
        if words_updated:
           self.word_list.clear()
           self.word_list.addItems(self.cur_fltd)

    def close(self):
        self.threader.end_all()
        super().close()

    def show(self):
        self.threader.begin(self.set_word_list, delay=0.1)
        super().show()


def main():
    # get version
    file = open(resource_path(r"data\version.txt"))
    version = file.read()
    file.close()
    # open window
    app = QApplication(sys.argv)
    grammer = SnagWind('Armasnag v' + version)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
