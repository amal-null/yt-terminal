import curses
import locale
from curses import wrapper
from curses.textpad import Textbox, rectangle
from platformdirs import user_downloads_path
from utils.video import VideoDownload, VideoDownloadError, VIDEO_FORMATS
from utils.playlists import PlaylistDownload

locale.setlocale(locale.LC_ALL, "")

FORMATS = {
    "1": "mp3",
    "2": "wav",
    "3": "m4a",
    "4": "mp4",
    "5": "mkv",
    "6": "mov",
}

PLAYLIST_RESOLUTIONS = [2160, 1440, 1080, 720, 480, 360]
PLAYLIST_BITRATES = [320, 256, 192, 128, 96, 64]

downloads_path = user_downloads_path()


def validate(ch):
    if ch in (10, 13):
        return 7
    return ch


def fmt_time(seconds):
    seconds = int(seconds or 0)
    hours, rem = divmod(seconds, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hours}:{mins:02d}:{secs:02d}" if hours else f"{mins}:{secs:02d}"


def fmt_size(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def make_bar(percent, width):
    percent = max(0, min(100, percent))
    filled = int(width * percent / 100)
    return "█" * filled + "░" * (width - filled)


class Progress:
    def __init__(self, win):
        self.win = win
        self.inner = win.getmaxyx()[1] - 2
        self.index = 0
        self.total = 0

    def line(self, row, text, attr=0):
        self.win.addstr(row, 1, text[:self.inner].ljust(self.inner), attr)

    def start(self):
        self.index = 0
        self.total = 0
        self.win.erase()
        self.win.box()
        self.win.refresh()

    def set_video(self, info, index=0, total=0):
        self.index = index
        self.total = total
        views = info.get("views") or 0
        self.line(1, str(info.get("title") or "Unknown"), curses.color_pair(1) | curses.A_BOLD)
        self.line(2, f"Uploader: {info.get('uploader') or 'Unknown'}  |  Duration: {fmt_time(info.get('duration'))}  |  Views: {views:,}")
        if total:
            self.line(3, f"Video {index}/{total}")
        self.update(0, "Starting...")

    def update(self, percent, text):
        bar_w = self.inner - 8
        self.line(5, text)
        self.line(6, f"{make_bar(percent, bar_w)} {percent:5.1f}%", curses.color_pair(2))
        if self.total:
            overall = ((self.index - 1) + percent / 100) / self.total * 100
            self.line(8, f"Playlist: {self.index - 1}/{self.total} done")
            self.line(9, f"{make_bar(overall, bar_w)} {overall:5.1f}%", curses.color_pair(2))
        self.win.refresh()

    def hook(self, d):
        if "postprocessor" in d:
            self.update(100, f"Processing: {d['postprocessor']}")
            return
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            percent = done / total * 100 if total else 0
            text = f"Downloading  {fmt_size(done)} / {fmt_size(total)}"
            if d.get("speed"):
                text += f"  |  {fmt_size(d['speed'])}/s"
            if d.get("eta") is not None:
                text += f"  |  ETA {fmt_time(d['eta'])}"
            self.update(percent, text)
        elif status == "finished":
            self.update(100, "Download finished, processing...")


def directory_section(h, w):
    win = curses.newwin(5, 30, h-7, w-30)
    win.box()
    win.refresh()
    inner = win.derwin(1, 28, 1, 1)
    inner.addstr(0, 0, str(downloads_path)[:27])
    inner.refresh()
    return win, Textbox(inner)


def format_selection(win, selected_key=None):
    win.box()
    win.addstr(1, 1, "Format Selection", curses.A_BOLD)
    for idx, (key, label) in enumerate(FORMATS.items(), start=2):
        if key == selected_key:
            color = curses.color_pair(2) | curses.A_BOLD
        else:
            color = curses.color_pair(1)
        win.addstr(idx, 1, f"({key}) {label}".ljust(18), color)
    win.refresh()


def build_quality(downloader, fmt):
    if downloader is None or not fmt:
        return "Quality", []
    video = fmt in VIDEO_FORMATS
    if isinstance(downloader, PlaylistDownload):
        return ("Resolution", PLAYLIST_RESOLUTIONS) if video else ("Bitrate", PLAYLIST_BITRATES)
    if video:
        return "Resolution", downloader.get_resolutions() or [1080, 720, 480]
    return "Bitrate", downloader.get_bitrates() or [128, 192, 256, 320]


def quality_selection(win, label, values, chosen, cursor=None):
    win.erase()
    win.box()
    win.addstr(1, 1, label, curses.A_BOLD)
    suffix = "p" if label == "Resolution" else "k"
    visible = 9
    pos = chosen if cursor is None else cursor
    start = max(0, pos - visible + 1)
    for row, i in enumerate(range(start, min(len(values), start + visible)), start=2):
        mark = "(*)" if i == chosen else "( )"
        attr = curses.color_pair(2) | curses.A_BOLD if i == chosen else curses.color_pair(1)
        if cursor is not None and i == cursor:
            attr |= curses.A_REVERSE
        win.addstr(row, 1, f"{mark} {values[i]}{suffix}".ljust(26), attr)
    if not values:
        win.addstr(2, 1, "Enter URL + pick format", curses.color_pair(1))
    win.refresh()


def refresh_quality(win, downloader, fmt):
    label, values = build_quality(downloader, fmt)
    quality_selection(win, label, values, 0)
    return label, values


def set_status(stdscr, h, w, text, pair=1):
    stdscr.move(h-3, 0)
    stdscr.clrtoeol()
    stdscr.addstr(h-3, 2, text[:w-4], curses.color_pair(pair))
    stdscr.refresh()


def draw_mode(stdscr, w, playlist_mode):
    text = "Mode: Playlist" if playlist_mode else "Mode: Video   "
    stdscr.addstr(2, (w - len(text)) // 2, text, curses.color_pair(2))
    stdscr.refresh()


def load_url(stdscr, h, w, url, playlist_mode):
    set_status(stdscr, h, w, "Fetching info...")
    try:
        obj = PlaylistDownload(url) if playlist_mode else VideoDownload(url)
    except VideoDownloadError as e:
        set_status(stdscr, h, w, str(e), 3)
        return None
    info = obj.get_info()
    text = f"{info['title']} - {info['count']} videos" if playlist_mode else info["title"]
    set_status(stdscr, h, w, text, 2)
    return obj


def main(stdscr):
    h, w = stdscr.getmaxyx()
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_RED, curses.COLOR_BLACK)

    if w < 120 or h < 40:
        stdscr.addstr((h-1)//2, (w - len("Terminal window should be atleast 120x40")) // 2, "Terminal window should be atleast 120x40", curses.color_pair(1) | curses.A_BOLD)
        stdscr.getch()
        return

    stdscr.clear()
    footer_text = "(i) url | (p) video/playlist | (1-6) format | (r) quality | (s) start | (d) directory | (q) quit"
    stdscr.addstr(1, (w - len("yt-terminal")) // 2, "yt-terminal", curses.color_pair(1) | curses.A_BOLD | curses.A_ITALIC)
    stdscr.addstr(h-1, (w - len(footer_text)) // 2, footer_text, curses.color_pair(1) | curses.A_BOLD | curses.A_ITALIC)
    playlist_mode = False
    draw_mode(stdscr, w, playlist_mode)

    box_w = 68
    left = (w - (box_w + 2)) // 2

    rectangle(stdscr, 4, left, 7, left + box_w + 1)
    stdscr.refresh()

    dir_win, dir_textbox = directory_section(h, w)
    usr_input_win = curses.newwin(2, box_w, 5, left + 1)
    usr_textbox = Textbox(usr_input_win)
    download_dir = str(downloads_path)

    format_win = curses.newwin(9, 20, 2, w - 20)
    format_selection(format_win)

    quality_win = curses.newwin(12, 30, 9, left)
    q_label, q_values = refresh_quality(quality_win, None, "")
    q_sel = 0

    progress_win = curses.newwin(11, box_w + 2, 22, left)
    progress_win.box()
    progress_win.refresh()
    progress = Progress(progress_win)

    downloader = None
    url = ""
    download_format = ""
    selected_key = None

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
            if url:
                downloader = load_url(stdscr, h, w, url, playlist_mode)
                q_label, q_values = refresh_quality(quality_win, downloader, download_format)
                q_sel = 0

        elif key == 'p':
            playlist_mode = not playlist_mode
            draw_mode(stdscr, w, playlist_mode)
            downloader = load_url(stdscr, h, w, url, playlist_mode) if url else None
            q_label, q_values = refresh_quality(quality_win, downloader, download_format)
            q_sel = 0

        elif key == 'd':
            dir_textbox.edit(validate)
            download_dir = dir_textbox.gather().strip()

        elif key in FORMATS:
            selected_key = key
            download_format = FORMATS[key]
            format_selection(format_win, selected_key)
            q_label, q_values = refresh_quality(quality_win, downloader, download_format)
            q_sel = 0

        elif key == 'r':
            if not q_values:
                set_status(stdscr, h, w, "Enter a URL and pick a format first", 3)
            else:
                stdscr.nodelay(False)
                cursor = q_sel
                while True:
                    quality_selection(quality_win, q_label, q_values, q_sel, cursor)
                    k = stdscr.getch()
                    if k == curses.KEY_UP:
                        cursor = (cursor - 1) % len(q_values)
                    elif k == curses.KEY_DOWN:
                        cursor = (cursor + 1) % len(q_values)
                    elif k in (10, 13):
                        q_sel = cursor
                        break
                quality_selection(quality_win, q_label, q_values, q_sel)
                stdscr.nodelay(True)

        elif key == 's':
            if downloader is None or not download_format or not q_values:
                set_status(stdscr, h, w, "Enter a URL and pick a format first", 3)
            else:
                value = q_values[q_sel]
                progress.start()
                set_status(stdscr, h, w, "Downloading... (Ctrl+C to cancel)")
                try:
                    if isinstance(downloader, PlaylistDownload):
                        result = downloader.download(
                            value, download_format, download_dir,
                            on_video=lambda i, t, info: progress.set_video(info, i, t),
                            on_progress=lambda i, t, d: progress.hook(d),
                        )
                        text = f"Done: {len(result['done'])} downloaded, {len(result['failed'])} failed"
                        pair = 3 if result["failed"] else 2
                    else:
                        progress.set_video(downloader.get_info())
                        if download_format in VIDEO_FORMATS:
                            downloader.download_as_video(value, download_format, download_dir, progress.hook)
                        else:
                            downloader.download_as_audio(value, download_format, download_dir, progress.hook)
                        text, pair = "Download Completed", 2
                    progress.update(100, text)
                except (VideoDownloadError, ValueError) as e:
                    text, pair = str(e), 3
                except KeyboardInterrupt:
                    text, pair = "Cancelled", 3
                curses.flushinp()
                set_status(stdscr, h, w, text, pair)

        curses.napms(20)


wrapper(main)