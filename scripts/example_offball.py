from rotate.screens.models import help_measures

# player -> (x, y) at the screen and 1.5 s later, in feet
start = {"h": (0, 25), "s": (2, 22), "a": (20, 18), "d": (15, 15)}
later = {"h": (3, 24), "s": (2, 10), "a": (22, 4), "d": (9, 12)}
m = help_measures(start, later, {"d": "a"}, handler="h", screener="s", hoop=(0, 0))
print(round(m["HELP"], 1), round(m["RELOC"], 1))  # 6.6 7.2
