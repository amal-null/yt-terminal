from blessed import Terminal

term = Terminal()

if term.width < 80 or term.height < 30:
    print(term.move_y(2) + term.center(term.bold("The terminal size should be atleast 30x80"))) # type: ignore
    exit()


bg = term.on_color_hex("#2e3440")
fg = term.color_hex("#d8dee9")
header =  term.reverse + fg + bg + term.bold + term.center("yt-terminal") + term.normal
footer = term.reverse + fg + bg + term.bold + term.center("(q) to quit | (v) to download video | (p) to download playlist | (h) for help") + term.normal

with term.fullscreen(), term.cbreak(), term.hidden_cursor():
    print(term.home + bg + term.clear,  end="", flush=True)
    print(term.move_y(0) + header, end="", flush=True) # type: ignore
    print(term.move_y(term.height - 2) + footer, end="", flush=True) # type: ignore
    while True:
        key = term.inkey()
        if key == 'q':
            break


