import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading, os

try: from groq import Groq
except: Groq = None
try: import PyPDF2
except: PyPDF2 = None

C = {"bg":"#0F1117","side":"#1A1D27","card":"#21253A","acc":"#F55036",
     "acc2":"#FF6584","txt":"#E8E8F0","dim":"#8A8FA8","ok":"#4CAF82"}

SYSTEM = """Tu es expert RH. Analyse le CV fourni et propose 5-8 offres d'emploi adaptées avec :
💼 Titre | 🏢 Secteur | 💰 Salaire estimé | 🎯 Pourquoi ce poste | 🔑 Compétences requises.
Donne aussi des conseils pour améliorer le CV. Réponds en français."""

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CV Job Finder — Groq AI"); self.geometry("1000x700"); self.configure(bg=C["bg"])
        self.cv, self.history = "", []
        self._ui(); self._msg("🤖", "👋 Chargez votre CV puis cliquez Analyser !\n\n"
            "1️⃣ Entrez la clé API Groq\n2️⃣ Chargez le CV (PDF/TXT)\n3️⃣ Cliquez Analyser 🚀")
        if not Groq: self._msg("🤖","⚠️ Installez les dépendances:\npip install groq PyPDF2")

    def _ui(self):
        self.grid_columnconfigure(1, weight=1); self.grid_rowconfigure(0, weight=1)
        s = tk.Frame(self, bg=C["side"], width=260); s.grid(row=0,column=0,sticky="nsew"); s.grid_propagate(False)
        tk.Label(s,text="⚡ CV Job Finder",font=("Segoe UI",13,"bold"),bg=C["side"],fg=C["txt"]).pack(pady=(20,4))
        tk.Label(s,text="Powered by Groq AI",font=("Segoe UI",8),bg=C["side"],fg=C["dim"]).pack()
        tk.Frame(s,bg=C["card"],height=1).pack(fill="x",padx=16,pady=12)

        tk.Label(s,text="🔑 CLÉ API GROQ",font=("Segoe UI",8,"bold"),bg=C["side"],fg=C["dim"]).pack(anchor="w",padx=16)
        self.key = tk.Entry(s,show="•",font=("Consolas",10),bg=C["card"],fg=C["txt"],
                            insertbackground=C["txt"],relief="flat",bd=8)
        self.key.pack(fill="x",padx=16,pady=(2,12)); self.key.insert(0,os.environ.get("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",""))

        tk.Label(s,text="📄 CV",font=("Segoe UI",8,"bold"),bg=C["side"],fg=C["dim"]).pack(anchor="w",padx=16)
        tk.Button(s,text="📂 Charger CV (PDF/TXT)",bg=C["acc"],fg="white",font=("Segoe UI",10),
                  relief="flat",cursor="hand2",pady=8,command=self._load).pack(fill="x",padx=16,pady=(2,4))
        self.cv_lbl = tk.Label(s,text="Aucun CV",font=("Segoe UI",8),bg=C["side"],fg=C["dim"],wraplength=220)
        self.cv_lbl.pack(padx=16,pady=(0,12))

        self.abtn = tk.Button(s,text="🔍 Analyser & Trouver Emplois",bg=C["acc2"],fg="white",
                              font=("Segoe UI",10,"bold"),relief="flat",cursor="hand2",pady=8,
                              state="disabled",command=self._analyze)
        self.abtn.pack(fill="x",padx=16,pady=(0,8))
        tk.Frame(s,bg=C["card"],height=1).pack(fill="x",padx=16,pady=8)
        tk.Button(s,text="🗑️ Nouveau Chat",bg=C["card"],fg=C["dim"],font=("Segoe UI",9),
                  relief="flat",cursor="hand2",pady=6,command=self._clear).pack(fill="x",padx=16)
        self.st = tk.Label(s,text="⚪ En attente…",font=("Segoe UI",8),bg=C["side"],fg=C["dim"])
        self.st.pack(side="bottom",pady=12)

        m = tk.Frame(self, bg=C["bg"]); m.grid(row=0,column=1,sticky="nsew")
        m.grid_columnconfigure(0,weight=1); m.grid_rowconfigure(1,weight=1)
        hdr = tk.Frame(m,bg=C["card"],height=50); hdr.grid(row=0,column=0,sticky="ew"); hdr.grid_propagate(False)
        tk.Label(hdr,text="💬 Assistant Emploi IA",font=("Segoe UI",12,"bold"),bg=C["card"],fg=C["txt"]).pack(side="left",padx=16,pady=12)
        self.dot = tk.Label(hdr,text="● Prêt",font=("Segoe UI",9),bg=C["card"],fg=C["ok"]); self.dot.pack(side="right",padx=16)

        self.chat = scrolledtext.ScrolledText(m,bg=C["bg"],fg=C["txt"],font=("Segoe UI",10),
                                              relief="flat",state="disabled",wrap="word",padx=12,pady=8)
        self.chat.grid(row=1,column=0,sticky="nsew")
        self.chat.tag_config("user",foreground=C["acc"],font=("Segoe UI",10,"bold"))
        self.chat.tag_config("bot", foreground=C["acc2"],font=("Segoe UI",10,"bold"))
        self.chat.tag_config("msg", foreground=C["txt"])

        inp = tk.Frame(m,bg=C["side"],pady=10); inp.grid(row=2,column=0,sticky="ew"); inp.grid_columnconfigure(0,weight=1)
        self.box = tk.Text(inp,height=3,font=("Segoe UI",11),bg=C["card"],fg=C["dim"],
                           insertbackground=C["txt"],relief="flat",bd=10,wrap="word")
        self.box.grid(row=0,column=0,sticky="ew",padx=(16,4))
        self.box.insert("1.0","Posez une question…")
        self.box.bind("<FocusIn>",  lambda e: self.box.get("1.0","end").strip()=="Posez une question…" and (self.box.delete("1.0","end") or self.box.config(fg=C["txt"])))
        self.box.bind("<FocusOut>", lambda e: (not self.box.get("1.0","end").strip()) and (self.box.insert("1.0","Posez une question…") or self.box.config(fg=C["dim"])))
        self.box.bind("<Return>",   lambda e: "break" if not (e.state&1) and not self._send() else None)
        self.sbtn = tk.Button(inp,text="➤",font=("Segoe UI",14),bg=C["acc"],fg="white",
                              relief="flat",cursor="hand2",width=3,command=self._send)
        self.sbtn.grid(row=0,column=1,padx=(0,16))

    def _msg(self, who, text):
        self.chat.config(state="normal")
        tag = "user" if who=="👤" else "bot"
        self.chat.insert("end", f"\n{who}  {'Vous' if who=='👤' else 'Assistant'}\n", tag)
        self.chat.insert("end", text+"\n", "msg")
        self.chat.config(state="disabled"); self.chat.see("end")

    def _load(self):
        p = filedialog.askopenfilename(filetypes=[("CV","*.pdf *.txt"),("Tous","*.*")])
        if not p: return
        try:
            if p.endswith(".pdf"):
                if not PyPDF2: return messagebox.showerror("Erreur","pip install PyPDF2")
                r = PyPDF2.PdfReader(open(p,"rb"))
                self.cv = "\n".join(pg.extract_text() or "" for pg in r.pages)
            else:
                self.cv = open(p,encoding="utf-8",errors="ignore").read()
            name = os.path.basename(p)
            self.cv_lbl.config(text=f"✅ {name}",fg=C["ok"])
            self.abtn.config(state="normal"); self.st.config(text=f"✅ {name}",fg=C["ok"])
        except Exception as e: messagebox.showerror("Erreur", str(e))

    def _analyze(self):
        if not self.key.get().strip(): return messagebox.showwarning("Clé","Entrez votre clé API Groq.")
        self._dispatch(f"Voici mon CV:\n{'─'*50}\n{self.cv[:8000]}\n{'─'*50}\nAnalyse et propose des emplois adaptés.",
                       "📄 Analyser mon CV et trouver des emplois")

    def _send(self):
        t = self.box.get("1.0","end").strip()
        if t in ("","Posez une question…"): return
        if not self.key.get().strip(): return messagebox.showwarning("Clé","Entrez votre clé API Groq.")
        self.box.delete("1.0","end"); self._dispatch(t)

    def _dispatch(self, text, display=None):
        self._msg("👤", display or text)
        self.history.append({"role":"user","content":text})
        self.sbtn.config(state="disabled"); self.abtn.config(state="disabled")
        self.dot.config(text="● Traitement…",fg=C["acc"]); self.st.config(text="🔄 IA réfléchit…",fg=C["acc"])
        threading.Thread(target=self._call, daemon=True).start()

    def _call(self):
        try:
            if not Groq: raise Exception("pip install groq")
            client = Groq(api_key=self.key.get().strip())
            r = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                max_tokens=2048,
                messages=[{"role":"system","content":SYSTEM}] + self.history
            )
            reply = r.choices[0].message.content
            self.history.append({"role":"assistant","content":reply})
            self.after(0, self._ok, reply)
        except Exception as e: self.after(0, self._err, str(e))

    def _ok(self, reply):
        self._msg("🤖", reply)
        self.sbtn.config(state="normal"); self.dot.config(text="● Prêt",fg=C["ok"])
        self.st.config(text="✅ Réponse reçue",fg=C["ok"])
        if self.cv: self.abtn.config(state="normal")

    def _err(self, e):
        self._msg("🤖",f"❌ Erreur: {e}")
        self.sbtn.config(state="normal"); self.dot.config(text="● Erreur",fg=C["acc2"])
        if self.cv: self.abtn.config(state="normal")

    def _clear(self):
        self.chat.config(state="normal"); self.chat.delete("1.0","end"); self.chat.config(state="disabled")
        self.history = []
        self._msg("🤖","🗑️ Chat réinitialisé. Chargez un CV pour commencer !")

if __name__ == "__main__":
    App().mainloop()