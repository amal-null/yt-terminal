import curses
from curses import wrapper
from curses.textpad import Textbox, rectangle

def validate(ch):
    if ch in (10, 13):
        return 7
    return ch


def main(stdscr):
    h, w = stdscr.getmaxyx()
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
    stdscr.clear()
    footer_text = "(i) to enter text box | (ctr+g or enter) to exit textbox | (d) to change directory | (h) for help | (q) to exit"
    stdscr.addstr(1, (w - len("yt-terminal")) // 2, "yt-terminal", curses.color_pair(1) | curses.A_BOLD | curses.A_ITALIC)
    stdscr.addstr(h-1, (w - len(footer_text)) // 2, footer_text, curses.color_pair(1) | curses.A_BOLD | curses.A_ITALIC) 
    box_w = 68
    left = (w - (box_w + 2)) // 2

    rectangle(stdscr, 4, left, 7, left + box_w + 1)
    stdscr.refresh()
    usr_input_win = curses.newwin(2, box_w, 5, left + 1)
    usr_textbox = Textbox(usr_input_win)
    url = ""
    stdscr.nodelay(True)
    while True:
        try:
            key = stdscr.getkey()
        except:
            key = None
        if key == 'q':
            break
        elif key == 'i':
            usr_textbox.edit(validate)
            url = usr_textbox.gather().strip().replace("\n", "")
            stdscr.refresh()
        elif key == 'd':
            pass
        curses.napms(20)


wrapper(main)