"""Catatan Pengeluaran - tema gelap minimalis (Python + Kivy), jalan di Android & desktop."""

import os
import sqlite3
from datetime import datetime, timedelta

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.graphics import Color, RoundedRectangle
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup

FMT_TGL, FMT_JAM = "%Y-%m-%d", "%H:%M:%S"
BG = (0.04, 0.04, 0.04, 1)
CARD = (0.09, 0.09, 0.09, 1)
TEXT = (0.93, 0.93, 0.93, 1)
MUTED = (0.5, 0.5, 0.5, 1)

Window.clearcolor = BG
Window.softinput_mode = "below_target"  # keyboard tidak menutupi input


def rupiah(n):
    return "Rp " + f"{n:,}".replace(",", ".")


def parse_jumlah(teks):
    digit = "".join(c for c in str(teks) if c.isdigit())
    return int(digit) if digit else None


class Database:
    def __init__(self, path):
        self.con = sqlite3.connect(path)
        self.con.execute(
            """CREATE TABLE IF NOT EXISTS pengeluaran (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tanggal TEXT NOT NULL, jam TEXT NOT NULL,
                keterangan TEXT NOT NULL, jumlah INTEGER NOT NULL)"""
        )
        self.con.commit()

    def tambah(self, keterangan, jumlah):
        now = datetime.now()
        self.con.execute(
            "INSERT INTO pengeluaran (tanggal, jam, keterangan, jumlah) VALUES (?,?,?,?)",
            (now.strftime(FMT_TGL), now.strftime(FMT_JAM), keterangan, jumlah),
        )
        self.con.commit()

    def ubah(self, id_, tanggal, jam, keterangan, jumlah):
        self.con.execute(
            "UPDATE pengeluaran SET tanggal=?, jam=?, keterangan=?, jumlah=? WHERE id=?",
            (tanggal, jam, keterangan, jumlah, id_),
        )
        self.con.commit()

    def hapus(self, id_):
        self.con.execute("DELETE FROM pengeluaran WHERE id=?", (id_,))
        self.con.commit()

    def daftar(self, tanggal=None):
        sql = "SELECT id, tanggal, jam, keterangan, jumlah FROM pengeluaran"
        args = ()
        if tanggal:
            sql += " WHERE tanggal=?"
            args = (tanggal,)
        sql += " ORDER BY tanggal DESC, jam DESC"
        return self.con.execute(sql, args).fetchall()


KV = """
<Btn@Button>:
    background_normal: ''
    background_down: ''
    background_color: (0.8, 0.8, 0.8, 1) if self.state == 'down' else (0.16, 0.16, 0.16, 1)
    color: 0.93, 0.93, 0.93, 1
    font_size: '15sp'
    size_hint_y: None
    height: dp(46)

<PrimaryBtn@Button>:
    background_normal: ''
    background_down: ''
    background_color: (0.7, 0.7, 0.7, 1) if self.state == 'down' else (0.93, 0.93, 0.93, 1)
    color: 0, 0, 0, 1
    font_size: '15sp'
    bold: True
    size_hint_y: None
    height: dp(46)

<TBtn@ToggleButton>:
    background_normal: ''
    background_down: ''
    background_color: (0.93, 0.93, 0.93, 1) if self.state == 'down' else (0.16, 0.16, 0.16, 1)
    color: (0, 0, 0, 1) if self.state == 'down' else (0.93, 0.93, 0.93, 1)
    font_size: '15sp'
    size_hint_y: None
    height: dp(46)

<Field@TextInput>:
    background_normal: ''
    background_active: ''
    background_color: 0.11, 0.11, 0.11, 1
    foreground_color: 0.95, 0.95, 0.95, 1
    hint_text_color: 0.45, 0.45, 0.45, 1
    cursor_color: 1, 1, 1, 1
    selection_color: 1, 1, 1, 0.25
    padding: dp(12), dp(13), dp(12), dp(10)
    multiline: False
    font_size: '15sp'
    size_hint_y: None
    height: dp(46)

<Root>:
    orientation: 'vertical'
    padding: dp(16)
    spacing: dp(10)
    Label:
        text: 'Pengeluaran'
        font_size: '24sp'
        bold: True
        color: 0.95, 0.95, 0.95, 1
        size_hint_y: None
        height: dp(44)
        text_size: self.size
        halign: 'left'
        valign: 'middle'
    BoxLayout:
        size_hint_y: None
        height: dp(46)
        spacing: dp(8)
        Field:
            id: ket
            hint_text: 'Keterangan'
            on_text_validate: jml.focus = True
        Field:
            id: jml
            hint_text: 'Jumlah'
            input_filter: 'int'
            size_hint_x: None
            width: dp(110)
            on_text_validate: root.tambah()
    PrimaryBtn:
        text: 'Tambah'
        on_release: root.tambah()
    BoxLayout:
        size_hint_y: None
        height: dp(46)
        spacing: dp(6)
        Btn:
            text: '<'
            size_hint_x: None
            width: dp(46)
            on_release: root.geser(-1)
        Field:
            id: tgl
            halign: 'center'
            on_text_validate: root.muat()
        Btn:
            text: '>'
            size_hint_x: None
            width: dp(46)
            on_release: root.geser(1)
    BoxLayout:
        size_hint_y: None
        height: dp(46)
        spacing: dp(6)
        Btn:
            text: 'Hari ini'
            on_release: root.hari_ini()
        TBtn:
            id: semua
            text: 'Semua tanggal'
            on_state: root.muat()
    ScrollView:
        bar_width: dp(2)
        bar_color: 1, 1, 1, 0.3
        GridLayout:
            id: daftar
            cols: 1
            spacing: dp(6)
            size_hint_y: None
            height: self.minimum_height
    Label:
        id: total
        font_size: '17sp'
        bold: True
        color: 0.95, 0.95, 0.95, 1
        size_hint_y: None
        height: dp(34)
        text_size: self.size
        halign: 'left'
        valign: 'middle'
"""
Builder.load_string(KV)


def lbl(text, sp=14, color=TEXT, halign="left", bold=False, **kw):
    w = Label(text=text, font_size=f"{sp}sp", color=color, halign=halign,
              valign="middle", bold=bold, **kw)
    w.bind(size=lambda inst, s: setattr(inst, "text_size", s))
    return w


def popup(title, content, height=dp(200)):
    return Popup(title=title, content=content, size_hint=(0.92, None), height=height,
                 background="", background_color=(0.07, 0.07, 0.07, 1),
                 title_color=TEXT, separator_height=0, auto_dismiss=True,
                 overlay_color=(0, 0, 0, 0.7))


def info(title, pesan):
    box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
    box.add_widget(lbl(pesan, 14, halign="left"))
    p = popup(title, box, dp(180))
    b = Factory.Btn(text="OK")
    b.bind(on_release=p.dismiss)
    box.add_widget(b)
    p.open()


class Row(ButtonBehavior, BoxLayout):
    def __init__(self, data, on_tap, **kw):
        super().__init__(size_hint_y=None, height=dp(66), padding=(dp(14), dp(8)), **kw)
        self.data, self.on_tap = data, on_tap
        with self.canvas.before:
            self._c = Color(*CARD)
            self._r = RoundedRectangle(radius=[dp(8)])
        self.bind(pos=self._upd, size=self._upd, state=self._state)
        _, tgl, jam, ket, jml = data
        kiri = BoxLayout(orientation="vertical")
        kiri.add_widget(lbl(ket, 15, TEXT))
        kiri.add_widget(lbl(f"{tgl}  {jam}", 11, MUTED))
        self.add_widget(kiri)
        self.add_widget(lbl(rupiah(jml), 15, TEXT, "right", True, size_hint_x=None, width=dp(112)))

    def _upd(self, *_):
        self._r.pos, self._r.size = self.pos, self.size

    def _state(self, *_):
        self._c.rgba = (0.16, 0.16, 0.16, 1) if self.state == "down" else CARD

    def on_release(self):
        self.on_tap(self.data)


class Root(BoxLayout):
    def __init__(self, db, **kw):
        super().__init__(**kw)
        self.db = db
        self.ids.tgl.text = datetime.now().strftime(FMT_TGL)
        Clock.schedule_once(self.muat)

    # ----- tampilan data -----
    def muat(self, *_):
        semua = self.ids.semua.state == "down"
        tgl = None
        if not semua:
            try:
                tgl = datetime.strptime(self.ids.tgl.text.strip(), FMT_TGL).strftime(FMT_TGL)
            except ValueError:
                info("Format salah", "Gunakan format tanggal YYYY-MM-DD.")
                tgl = self.ids.tgl.text = datetime.now().strftime(FMT_TGL)
        self.ids.daftar.clear_widgets()
        total = 0
        for d in self.db.daftar(tgl):
            self.ids.daftar.add_widget(Row(d, self.buka_edit))
            total += d[4]
        self.ids.total.text = f"Total ({tgl or 'Semua'}):  {rupiah(total)}"

    def geser(self, hari):
        self.ids.semua.state = "normal"
        try:
            d = datetime.strptime(self.ids.tgl.text.strip(), FMT_TGL)
        except ValueError:
            d = datetime.now()
        self.ids.tgl.text = (d + timedelta(days=hari)).strftime(FMT_TGL)
        self.muat()

    def hari_ini(self):
        self.ids.semua.state = "normal"
        self.ids.tgl.text = datetime.now().strftime(FMT_TGL)
        self.muat()

    # ----- tambah -----
    def tambah(self):
        ket = self.ids.ket.text.strip()
        jumlah = parse_jumlah(self.ids.jml.text)
        if not ket or not jumlah:
            info("Data kurang", "Isi keterangan dan jumlah (angka).")
            return
        self.db.tambah(ket, jumlah)
        self.ids.ket.text = self.ids.jml.text = ""
        if self.ids.semua.state != "down":
            self.ids.tgl.text = datetime.now().strftime(FMT_TGL)
        self.muat()

    # ----- edit & hapus -----
    def buka_edit(self, data):
        id_, tgl, jam, ket, jml = data
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(6))
        f = {}
        for key, label, val in (("tgl", "Tanggal (YYYY-MM-DD)", tgl),
                                ("jam", "Jam (HH:MM:SS)", jam),
                                ("ket", "Keterangan", ket),
                                ("jml", "Jumlah", str(jml))):
            box.add_widget(lbl(label, 12, MUTED, size_hint_y=None, height=dp(18)))
            f[key] = Factory.Field(text=val)
            if key == "jml":
                f[key].input_filter = "int"
            box.add_widget(f[key])
        baris = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        box.add_widget(BoxLayout(size_hint_y=None, height=dp(6)))
        box.add_widget(baris)
        p = popup("Edit catatan", box, dp(440))

        b_hapus, b_batal = Factory.Btn(text="Hapus"), Factory.Btn(text="Batal")
        b_hapus.color = (1, 0.45, 0.45, 1)
        b_simpan = Factory.PrimaryBtn(text="Simpan")
        for b in (b_hapus, b_batal, b_simpan):
            baris.add_widget(b)
        b_batal.bind(on_release=p.dismiss)
        b_hapus.bind(on_release=lambda *_: (p.dismiss(), self.konfirmasi_hapus(id_)))

        def simpan(*_):
            t, j, k = f["tgl"].text.strip(), f["jam"].text.strip(), f["ket"].text.strip()
            n = parse_jumlah(f["jml"].text)
            try:
                datetime.strptime(t, FMT_TGL)
                datetime.strptime(j, FMT_JAM)
            except ValueError:
                info("Format salah", "Tanggal: YYYY-MM-DD, jam: HH:MM:SS")
                return
            if not k or n is None:
                info("Data kurang", "Keterangan dan jumlah wajib diisi.")
                return
            self.db.ubah(id_, t, j, k, n)
            p.dismiss()
            self.muat()

        b_simpan.bind(on_release=simpan)
        p.open()

    def konfirmasi_hapus(self, id_):
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        box.add_widget(lbl("Hapus catatan ini?", 15))
        baris = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        box.add_widget(baris)
        p = popup("Hapus", box, dp(170))
        b_batal, b_ya = Factory.Btn(text="Batal"), Factory.PrimaryBtn(text="Ya, hapus")
        baris.add_widget(b_batal)
        baris.add_widget(b_ya)
        b_batal.bind(on_release=p.dismiss)
        b_ya.bind(on_release=lambda *_: (self.db.hapus(id_), p.dismiss(), self.muat()))
        p.open()


class PengeluaranApp(App):
    title = "Catatan Pengeluaran"

    def build(self):
        db = Database(os.path.join(self.user_data_dir, "pengeluaran.db"))
        return Root(db)


if __name__ == "__main__":
    PengeluaranApp().run()
