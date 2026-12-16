import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

DB_FILE = "katalog_arsiv.db"

# 90'lar Retro / Netscape Renk Paleti
BG_GRAY = "#C0C0C0"
DARK_GRAY = "#808080"
LIGHT_GRAY = "#DFDFDF"
WHITE = "#FFFFFF"
BLACK = "#000000"
NAVY = "#000080"
LINK_BLUE = "#0000EE"


class KayitDefteriApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Kayıt Defteri v1.1")
        self.root.geometry("1150x680")
        self.root.minsize(900, 560)
        self.root.configure(bg=BG_GRAY)

        self.selected_id = None
        self.init_db()
        self.setup_styles()
        self.build_ui()
        self.load_records()

    # -------------------- VERİTABANI --------------------
    def init_db(self):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT,
                year TEXT,
                isbn TEXT,
                item_type TEXT,
                category TEXT,
                format_type TEXT,
                location TEXT,
                file_path TEXT,
                tags TEXT,
                status TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Eski veritabanı dosyaları varsa file_path sütununu güvenle ekle
        cur.execute("PRAGMA table_info(items)")
        existing_cols = [col[1] for col in cur.fetchall()]
        if "file_path" not in existing_cols:
            cur.execute("ALTER TABLE items ADD COLUMN file_path TEXT")

        conn.commit()
        conn.close()

    # -------------------- RETRO STİLLER --------------------
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("classic")

        style.configure(
            "Retro.Treeview",
            background=WHITE,
            foreground=BLACK,
            fieldbackground=WHITE,
            rowheight=24,
            font=("Courier New", 9),
            borderwidth=2,
            relief="sunken",
        )
        style.configure(
            "Retro.Treeview.Heading",
            background=BG_GRAY,
            foreground=BLACK,
            font=("Times New Roman", 10, "bold"),
            relief="raised",
            borderwidth=2,
        )
        style.map(
            "Retro.Treeview",
            background=[("selected", NAVY)],
            foreground=[("selected", WHITE)],
        )

    def retro_button(self, parent, text, command, width=None):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=BG_GRAY,
            fg=BLACK,
            activebackground=LIGHT_GRAY,
            activeforeground=BLACK,
            font=("Times New Roman", 10, "bold"),
            relief="raised",
            bd=2,
            padx=10,
            pady=4,
            cursor="hand2",
        )
        if width:
            btn.config(width=width)
        return btn

    # -------------------- ARAYÜZ --------------------
    def build_ui(self):
        # Üst Klasik Menü Çubuğu
        menubar = tk.Menu(self.root, bg=BG_GRAY, fg=BLACK, relief="raised", bd=1)
        file_menu = tk.Menu(menubar, tearoff=0, bg=BG_GRAY, fg=BLACK)
        file_menu.add_command(label="Yeni Kayıt Ekle", command=self.open_add_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Çıkış", command=self.root.quit)
        menubar.add_cascade(label="Dosya", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0, bg=BG_GRAY, fg=BLACK)
        help_menu.add_command(label="Hakkında", command=self.show_about)
        menubar.add_cascade(label="Yardım", menu=help_menu)
        self.root.config(menu=menubar)

        # Üst Araç Çubuğu (Netscape Buton Şeridi)
        toolbar = tk.Frame(self.root, bg=BG_GRAY, bd=2, relief="ridge", padx=6, pady=6)
        toolbar.pack(fill="x", padx=4, pady=(4, 2))

        self.retro_button(toolbar, "+ Yeni Kayıt", self.open_add_dialog).pack(side="left", padx=2)
        self.retro_button(toolbar, "Düzenle", self.open_edit_dialog).pack(side="left", padx=2)
        self.retro_button(toolbar, "Sil", self.delete_record).pack(side="left", padx=2)
        self.retro_button(toolbar, "Yenile", self.reset_filters).pack(side="left", padx=2)

        # Sağ üstte klasik amblem kutusu
        badge = tk.Label(
            toolbar,
            text="KAYIT\nDEFTERİ",
            bg=NAVY,
            fg=WHITE,
            font=("Times New Roman", 8, "bold"),
            width=8,
            height=2,
            relief="sunken",
            bd=2,
        )
        badge.pack(side="right", padx=2)

        # Location / Arama ve Sıralama Çubuğu
        loc_bar = tk.Frame(self.root, bg=BG_GRAY, bd=2, relief="ridge", padx=6, pady=5)
        loc_bar.pack(fill="x", padx=4, pady=2)

        tk.Label(
            loc_bar, text="Arama / Filtre:", bg=BG_GRAY, fg=BLACK, font=("Times New Roman", 10, "bold")
        ).pack(side="left", padx=(2, 6))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.load_records())
        search_entry = tk.Entry(
            loc_bar,
            textvariable=self.search_var,
            bg=WHITE,
            fg=BLACK,
            font=("Courier New", 10),
            relief="sunken",
            bd=2,
        )
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        tk.Label(
            loc_bar, text="Format:", bg=BG_GRAY, fg=BLACK, font=("Times New Roman", 10)
        ).pack(side="left", padx=(4, 2))

        self.format_filter_var = tk.StringVar(value="Tümü")
        format_combo = ttk.Combobox(
            loc_bar,
            textvariable=self.format_filter_var,
            values=["Tümü", "Fiziksel", "Dijital", "Belirtilmemiş"],
            state="readonly",
            width=12,
        )
        format_combo.pack(side="left", padx=(0, 8))
        format_combo.bind("<<ComboboxSelected>>", lambda e: self.load_records())

        tk.Label(
            loc_bar, text="Sırala:", bg=BG_GRAY, fg=BLACK, font=("Times New Roman", 10)
        ).pack(side="left", padx=(4, 2))

        self.sort_var = tk.StringVar(value="Son Eklenen")
        sort_combo = ttk.Combobox(
            loc_bar,
            textvariable=self.sort_var,
            values=["Son Eklenen", "Eser Adı (A-Z)", "Yazar (A-Z)", "Yıl (Yeni-Eski)", "Yıl (Eski-Yeni)"],
            state="readonly",
            width=15,
        )
        sort_combo.pack(side="left")
        sort_combo.bind("<<ComboboxSelected>>", lambda e: self.load_records())

        # Ana İçerik Bölgesi (Sol: Katalog Tablosu | Sağ: Künye & Detay Kartı)
        main_pane = tk.PanedWindow(
            self.root, orient="horizontal", bg=BG_GRAY, sashwidth=6, sashrelief="raised"
        )
        main_pane.pack(fill="both", expand=True, padx=4, pady=2)

        # Sol Çerçeve: Tablo
        left_frame = tk.Frame(main_pane, bg=BG_GRAY, bd=2, relief="sunken")
        main_pane.add(left_frame, width=730)

        columns = ("id", "title", "author", "year", "format", "location", "tags")
        self.tree = ttk.Treeview(
            left_frame, columns=columns, show="headings", style="Retro.Treeview"
        )
        self.tree.heading("id", text="No")
        self.tree.heading("title", text="Eser Adı")
        self.tree.heading("author", text="Yazar")
        self.tree.heading("year", text="Yıl")
        self.tree.heading("format", text="Format")
        self.tree.heading("location", text="Konum")
        self.tree.heading("tags", text="Etiketler")

        self.tree.column("id", width=40, anchor="center")
        self.tree.column("title", width=210, anchor="w")
        self.tree.column("author", width=140, anchor="w")
        self.tree.column("year", width=55, anchor="center")
        self.tree.column("format", width=75, anchor="center")
        self.tree.column("location", width=130, anchor="w")
        self.tree.column("tags", width=140, anchor="w")

        y_scroll = tk.Scrollbar(left_frame, orient="vertical", command=self.tree.yview, bg=BG_GRAY)
        x_scroll = tk.Scrollbar(left_frame, orient="horizontal", command=self.tree.xview, bg=BG_GRAY)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        y_scroll.pack(side="right", fill="y")
        x_scroll.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<<TreeviewSelect>>", self.on_select_record)
        self.tree.bind("<Double-1>", lambda e: self.open_edit_dialog())

        # Sağ Çerçeve: Künye Kartı
        right_frame = tk.Frame(main_pane, bg=BG_GRAY, bd=2, relief="ridge", padx=10, pady=10)
        main_pane.add(right_frame, width=390)

        tk.Label(
            right_frame,
            text="ESER KÜNYE KARTI",
            bg=NAVY,
            fg=WHITE,
            font=("Times New Roman", 11, "bold"),
            pady=4,
        ).pack(fill="x", pady=(0, 8))

        self.detail_text = tk.Text(
            right_frame,
            bg=WHITE,
            fg=BLACK,
            font=("Times New Roman", 11),
            relief="sunken",
            bd=2,
            wrap="word",
            padx=8,
            pady=8,
            state="disabled",
        )
        self.detail_text.pack(fill="both", expand=True)

        self.open_file_btn = self.retro_button(
            right_frame, "Dijital Dosyayı Aç", self.open_digital_file
        )
        self.open_file_btn.pack(fill="x", pady=(8, 0))
        self.open_file_btn.config(state="disabled")

        # Alt Durum Çubuğu
        self.status_var = tk.StringVar(value="Hazır.")
        status_bar = tk.Label(
            self.root,
            textvariable=self.status_var,
            bg=BG_GRAY,
            fg=BLACK,
            font=("Courier New", 9),
            relief="sunken",
            bd=2,
            anchor="w",
            padx=6,
            pady=2,
        )
        status_bar.pack(fill="x", padx=4, pady=(2, 4))

    # -------------------- VERİ YÜKLEME & ARAMA --------------------
    def load_records(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        query = self.search_var.get().strip().lower()
        fmt_filter = self.format_filter_var.get()
        sort_choice = self.sort_var.get()

        order_map = {
            "Son Eklenen": "id DESC",
            "Eser Adı (A-Z)": "title COLLATE NOCASE ASC",
            "Yazar (A-Z)": "author COLLATE NOCASE ASC",
            "Yıl (Yeni-Eski)": "year DESC",
            "Yıl (Eski-Yeni)": "year ASC",
        }
        order_sql = order_map.get(sort_choice, "id DESC")

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM items ORDER BY {order_sql}")
        rows = cur.fetchall()
        conn.close()

        count = 0
        for r in rows:
            # id, title, author, year, isbn, item_type, category, format_type, location, file_path, tags, status, notes, created_at
            r_id, title, author, year, isbn, item_type, category, fmt, loc, fpath, tags, status, notes, _ = r

            if fmt_filter != "Tümü":
                current_fmt = fmt if fmt else "Belirtilmemiş"
                if current_fmt != fmt_filter:
                    continue

            if query:
                searchable = " ".join(
                    str(x or "") for x in [title, author, year, isbn, item_type, category, fmt, loc, fpath, tags, notes]
                ).lower()
                clean_query = query.replace("-", "")
                clean_isbn = (isbn or "").replace("-", "").lower()
                if query not in searchable and clean_query not in clean_isbn:
                    continue

            self.tree.insert(
                "",
                "end",
                iid=str(r_id),
                values=(r_id, title, author or "-", year or "-", fmt or "-", loc or "-", tags or "-"),
            )
            count += 1

        self.status_var.set(f"Toplam {count} kayıt listeleniyor. | Veritabanı: {DB_FILE}")

    def reset_filters(self):
        self.search_var.set("")
        self.format_filter_var.set("Tümü")
        self.sort_var.set("Son Eklenen")
        self.load_records()

    # -------------------- DETAY GÖSTERİMİ --------------------
    def on_select_record(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        self.selected_id = int(sel[0])

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT * FROM items WHERE id = ?", (self.selected_id,))
        r = cur.fetchone()
        conn.close()

        if not r:
            return

        _, title, author, year, isbn, item_type, category, fmt, loc, fpath, tags, status, notes, created_at = r

        content = (
            f"ESER ADI:\n{title}\n"
            f"{'-'*38}\n"
            f"Yazar: {author or '-'}\n"
            f"Basım Yılı: {year or '-'}\n"
            f"ISBN: {isbn or '-'}\n"
            f"Tür: {item_type or '-'}\n"
            f"Kategori: {category or '-'}\n"
            f"Format: {fmt or '-'}\n"
            f"Fiziksel Konum: {loc or '-'}\n"
            f"Dosya Yolu:\n{fpath or '-'}\n"
            f"Durum: {status or '-'}\n"
            f"Etiketler: {tags or '-'}\n"
            f"{'-'*38}\n"
            f"NOTLAR:\n{notes or 'Not eklenmemiş.'}"
        )

        self.detail_text.config(state="normal")
        self.detail_text.delete("1.0", "end")
        self.detail_text.insert("1.0", content)
        self.detail_text.config(state="disabled")

        if fpath and os.path.exists(fpath):
            self.open_file_btn.config(state="normal")
        else:
            self.open_file_btn.config(state="disabled")

    def open_digital_file(self):
        if not self.selected_id:
            return
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT file_path FROM items WHERE id = ?", (self.selected_id,))
        row = cur.fetchone()
        conn.close()

        if row and row[0] and os.path.exists(row[0]):
            os.startfile(row[0])
        else:
            messagebox.showwarning("Dosya Bulunamadı", "Belirtilen dosya yoluna ulaşılamadı.")

    # -------------------- EKLE / DÜZENLE PENCERESİ --------------------
    def open_add_dialog(self):
        self.open_record_form(mode="add")

    def open_edit_dialog(self):
        if not self.selected_id:
            messagebox.showinfo("Seçim Yok", "Lütfen düzenlemek için listeden bir kayıt seçin.")
            return
        self.open_record_form(mode="edit", record_id=self.selected_id)

    def open_record_form(self, mode="add", record_id=None):
        win = tk.Toplevel(self.root)
        win.title("Yeni Kayıt Ekle" if mode == "add" else "Kaydı Düzenle")
        win.geometry("560x610")
        win.configure(bg=BG_GRAY)
        win.transient(self.root)
        win.grab_set()

        existing = None
        if mode == "edit" and record_id:
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute("SELECT * FROM items WHERE id = ?", (record_id,))
            existing = cur.fetchone()
            conn.close()

        form_frame = tk.Frame(win, bg=BG_GRAY, bd=2, relief="ridge", padx=12, pady=12)
        form_frame.pack(fill="both", expand=True, padx=8, pady=8)

        fields = {}

        def add_row(row_idx, label_text, default_val=""):
            tk.Label(
                form_frame,
                text=label_text,
                bg=BG_GRAY,
                fg=BLACK,
                font=("Times New Roman", 10, "bold" if "*" in label_text else "normal"),
                anchor="w",
            ).grid(row=row_idx, column=0, sticky="w", pady=4, padx=(0, 8))
            entry = tk.Entry(
                form_frame, bg=WHITE, fg=BLACK, font=("Courier New", 10), relief="sunken", bd=2
            )
            entry.grid(row=row_idx, column=1, columnspan=3, sticky="ew", pady=4)
            if default_val:
                entry.insert(0, default_val)
            return entry

        fields["title"] = add_row(0, "Eser Adı * (Zorunlu):", existing[1] if existing else "")
        fields["author"] = add_row(1, "Yazar / Editör:", existing[2] if existing else "")
        fields["year"] = add_row(2, "Basım Yılı:", existing[3] if existing else "")
        fields["isbn"] = add_row(3, "ISBN:", existing[4] if existing else "")
        fields["item_type"] = add_row(4, "Tür (Kitap, Makale vb.):", existing[5] if existing else "")
        fields["category"] = add_row(5, "Kategori / Konu:", existing[6] if existing else "")

        # Satır 6: Format (sol) + Fiziksel Konum (hemen yanında)
        tk.Label(
            form_frame, text="Format:", bg=BG_GRAY, fg=BLACK, font=("Times New Roman", 10), anchor="w"
        ).grid(row=6, column=0, sticky="w", pady=4, padx=(0, 8))

        fmt_var = tk.StringVar(value=existing[7] if existing and existing[7] else "")
        fmt_combo = ttk.Combobox(
            form_frame, textvariable=fmt_var, values=["", "Fiziksel", "Dijital"], state="readonly", width=13
        )
        fmt_combo.grid(row=6, column=1, sticky="w", pady=4, padx=(0, 8))

        tk.Label(
            form_frame, text="Konum:", bg=BG_GRAY, fg=BLACK, font=("Times New Roman", 10, "bold"), anchor="w"
        ).grid(row=6, column=2, sticky="w", pady=4, padx=(4, 6))

        loc_entry = tk.Entry(
            form_frame, bg=WHITE, fg=BLACK, font=("Courier New", 10), relief="sunken", bd=2
        )
        loc_entry.grid(row=6, column=3, sticky="ew", pady=4)
        if existing and existing[8]:
            loc_entry.insert(0, existing[8])

        # Satır 7: Dijital Dosya Yolu
        tk.Label(
            form_frame,
            text="Dijital Dosya:",
            bg=BG_GRAY,
            fg=BLACK,
            font=("Times New Roman", 10),
            anchor="w",
        ).grid(row=7, column=0, sticky="w", pady=4, padx=(0, 8))

        fpath_sub = tk.Frame(form_frame, bg=BG_GRAY)
        fpath_sub.grid(row=7, column=1, columnspan=3, sticky="ew", pady=4)

        fpath_entry = tk.Entry(
            fpath_sub, bg=WHITE, fg=BLACK, font=("Courier New", 10), relief="sunken", bd=2
        )
        fpath_entry.pack(side="left", fill="x", expand=True)
        if existing and existing[9]:
            fpath_entry.insert(0, existing[9])

        def browse_file():
            path = filedialog.askopenfilename(title="Dijital Dosya Seç")
            if path:
                fpath_entry.delete(0, "end")
                fpath_entry.insert(0, path)
                if not fmt_var.get():
                    fmt_var.set("Dijital")

        self.retro_button(fpath_sub, "Dosya...", browse_file).pack(side="right", padx=(4, 0))

        fields["tags"] = add_row(8, "Etiketler (virgülle):", existing[10] if existing else "")

        # Okunma Durumu
        tk.Label(
            form_frame, text="Durum:", bg=BG_GRAY, fg=BLACK, font=("Times New Roman", 10), anchor="w"
        ).grid(row=9, column=0, sticky="w", pady=4, padx=(0, 8))
        status_var = tk.StringVar(value=existing[11] if existing and existing[11] else "")
        status_combo = ttk.Combobox(
            form_frame,
            textvariable=status_var,
            values=["", "Okunacak", "Okunuyor", "Okundu", "Başvuru Kaynağı"],
            width=34,
        )
        status_combo.grid(row=9, column=1, columnspan=3, sticky="ew", pady=4)

        # Notlar
        tk.Label(
            form_frame, text="Kişisel Notlar:", bg=BG_GRAY, fg=BLACK, font=("Times New Roman", 10), anchor="nw"
        ).grid(row=10, column=0, sticky="nw", pady=4, padx=(0, 8))
        notes_box = tk.Text(
            form_frame, bg=WHITE, fg=BLACK, font=("Times New Roman", 10), relief="sunken", bd=2, height=5, width=36
        )
        notes_box.grid(row=10, column=1, columnspan=3, sticky="ew", pady=4)
        if existing and existing[12]:
            notes_box.insert("1.0", existing[12])

        form_frame.columnconfigure(3, weight=1)

        def save():
            title_val = fields["title"].get().strip()
            if not title_val:
                messagebox.showerror("Eksik Bilgi", "Lütfen en azından Eser Adı alanını doldurun.", parent=win)
                return

            isbn_clean = fields["isbn"].get().strip().replace("-", "").replace(" ", "")
            data = (
                title_val,
                fields["author"].get().strip(),
                fields["year"].get().strip(),
                isbn_clean,
                fields["item_type"].get().strip(),
                fields["category"].get().strip(),
                fmt_var.get().strip(),
                loc_entry.get().strip(),
                fpath_entry.get().strip(),
                fields["tags"].get().strip(),
                status_var.get().strip(),
                notes_box.get("1.0", "end").strip(),
            )

            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            if mode == "add":
                cur.execute(
                    """
                    INSERT INTO items (title, author, year, isbn, item_type, category, format_type, location, file_path, tags, status, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    data,
                )
            else:
                cur.execute(
                    """
                    UPDATE items
                    SET title=?, author=?, year=?, isbn=?, item_type=?, category=?, format_type=?, location=?, file_path=?, tags=?, status=?, notes=?
                    WHERE id=?
                    """,
                    data + (record_id,),
                )
            conn.commit()
            conn.close()
            win.destroy()
            self.load_records()
            if mode == "edit":
                self.on_select_record()

        btn_bar = tk.Frame(win, bg=BG_GRAY)
        btn_bar.pack(fill="x", padx=8, pady=(0, 8))
        self.retro_button(btn_bar, "Kaydet", save, width=12).pack(side="right", padx=4)
        self.retro_button(btn_bar, "İptal", win.destroy, width=10).pack(side="right")

    def delete_record(self):
        if not self.selected_id:
            messagebox.showinfo("Seçim Yok", "Lütfen silmek için listeden bir kayıt seçin.")
            return
        if messagebox.askyesno("Kaydı Sil", "Seçili kaydı katalogdan silmek istediğinize emin misiniz?"):
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute("DELETE FROM items WHERE id = ?", (self.selected_id,))
            conn.commit()
            conn.close()
            self.selected_id = None
            self.detail_text.config(state="normal")
            self.detail_text.delete("1.0", "end")
            self.detail_text.config(state="disabled")
            self.load_records()

    def show_about(self):
        messagebox.showinfo(
            "Hakkında",
            "Kayıt Defteri v1.1\n\n"
            "Fiziksel ve dijital eserlerinizi tek bir retro katalogda toplamak için tasarlandı.",
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = KayitDefteriApp(root)
    root.mainloop()