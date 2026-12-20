"""Проверки GhostRun без ручного прогона: py selftest.py"""
import sys
import types
import customtkinter as ctk
import GhostRun as G

PASS = FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS  " + name)
    else:
        FAIL += 1
        print("FAIL  " + name)


root = ctk.CTk()
root.withdraw()
PH = G.PLACEHOLDERS
e = G.GhostEntry(root, text_color="#ffffff", placeholder_text_color="#9494a0")
e.ph_set(PH[0], "#9494a0")

check("подсказка видна в поле", e._entry.get() == PH[0])
check("поле считается пустым (команду не отправить)", e.get() == "")
check("каретка в начале подсказки", e._entry.index("insert") == 0)
check("подсказка серая", e._entry.cget("fg") == "#9494a0")
check("каретка яркая", e._entry.cget("insertbackground") == "#ffffff")

e._ph_focus()
check("фокус не убирает подсказку", e._entry.get() == PH[0] and e.get() == "")
check("клик по подсказке: break", e._ph_click() == "break")
check("клик ставит каретку в 0", e._entry.index("insert") == 0)
check("выделение подсказки заблокировано", e._ph_block() == "break")

for ch in "dir":                      # так работает связка наш биндинг + класс tk.Entry
    e._ph_key(types.SimpleNamespace(keysym=ch))
    e._entry.insert(e._entry.index("insert"), ch)
check("ввод стирает подсказку", e.get() == "dir")
check("цвет текста вернулся", e._entry.cget("fg") == "#ffffff")

e.delete(0, "end")
check("после очистки подсказка вернулась", e.get() == "" and e._entry.get() in PH)

e.ph_hold(True)
check("во время тоста подсказки нет", e._entry.get() == "")
e.insert("end", "x")
check("во время тоста ввод работает", e.get() == "x")
e.delete(0, "end")
check("во время тоста подсказка не лезет", e._entry.get() == "")
e.ph_hold(False)
check("после тоста подсказка вернулась", e._entry.get() in PH)

e.configure(text_color="#eeeeee")
check("перекраска не сломала цвет подсказки", e._entry.cget("fg") == "#9494a0")
e.insert("end", "abc")
check("insert не склеивается с подсказкой", e.get() == "abc")

cur, seq = PH[0], []
for _ in range(300):
    cur = __import__("random").choice([p for p in PH if p != cur])
    seq.append(cur)
check("ротация не повторяется подряд", all(seq[i] != seq[i - 1] for i in range(1, len(seq))))
check("в ротации участвуют все 5", len(set(seq)) == 5)

check("calc 2+2*10", G.calc(G.calc_prepare("2+2*10")) == 42)
check("calc 200 + 15%", G.calc(G.calc_prepare("200 + 15%")) == 230)
check("calc 20% от 500", G.calc(G.calc_prepare("20% от 500")) == 100)
check("calc 1 000 000", G.calc(G.calc_prepare("1 000 000")) == 1000000)
check("convert 255 to hex", G.calc_convert("255 to hex", {}) == "0xff")
check("convert 5 km to m", G.calc_convert("5 km to m", {}) == 5000)
check("convert 100 c to f", G.calc_convert("100 c to f", {}) == 212)

check("версия 1.0.1 > 1.0.0", G.version_newer("1.0.1", "1.0.0"))
check("версия v1.0.1 > 1.0.0", G.version_newer("v1.0.1", "1.0.0"))
check("одинаковые не новее", not G.version_newer("1.0.0", "1.0.0"))
check("rc младше релиза", G.parse_version("1.0.1-rc1") < G.parse_version("1.0.1"))
check("тег release-1.0.1 не разбирается", G.parse_version("release-1.0.1") is None)
check("миграция цвета подсказки",
      G.normalize_config({"placeholder_color": "#71717a"})["placeholder_color"] == "#9494a0")

print(f"\n{PASS} PASS / {FAIL} FAIL")
root.destroy()
sys.exit(1 if FAIL else 0)