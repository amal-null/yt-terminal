import curses
from curses import wrapper
from curses.textpad import Textbox, rectangle
from platformdirs import user_downloads_path

def validate(ch):
    if ch in (10, 13):
        return 7
    return ch

url = ""
downloads_path = user_downloads_path()

def directory_section(h, w):
    win = curses.newwin(5, 30, h-7, w-30)
    win.box()
    win.refresh()
    inner = win.derwin(1, 28, 1, 1)
    inner.addstr(0, 0, str(downloads_path)[:27])
    inner.refresh()
    return Textbox(inner)

def main(stdscr):
    h, w = stdscr.getmaxyx()
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_RED, curses.COLOR_BLACK)
    if w < 120 or h < 40:
        stdscr.addstr((h-1)//2, (w - len("Terminal window should be atleast 120x40")) // 2, "Terminal window should be atleast 120x40", curses.color_pair(1) | curses.A_BOLD)
        stdscr.getch()
        exit()

    stdscr.clear()
    footer_text = "(i) to enter text box | (ctr+g or enter) to exit textbox | (d) to change directory | (h) for help | (q) to exit"
    stdscr.addstr(1, (w - len("yt-terminal")) // 2, "yt-terminal", curses.color_pair(1) | curses.A_BOLD | curses.A_ITALIC)
    stdscr.addstr(h-1, (w - len(footer_text)) // 2, footer_text, curses.color_pair(1) | curses.A_BOLD | curses.A_ITALIC)
    box_w = 68
    left = (w - (box_w + 2)) // 2

    rectangle(stdscr, 4, left, 7, left + box_w + 1)
    stdscr.refresh()
    dir_textbox = directory_section(h, w)
    usr_input_win = curses.newwin(2, box_w, 5, left + 1)
    usr_textbox = Textbox(usr_input_win)
    download_dir = str(downloads_path)
    url = ""
    stdscr.nodelay(True)
    while True:
        try:
            key = stdscr.getkey()
        except curses.error:
            key = None
        if key == 'q':
            break
        elif key == 'i':
            usr_textbox.edit(validate)
            url = usr_textbox.gather().strip().replace("\n", "")
            stdscr.refresh()
        elif key == 'd':
            dir_textbox.edit(validate)
            download_dir = dir_textbox.gather().strip()
        curses.napms(20)

wrapper(main)