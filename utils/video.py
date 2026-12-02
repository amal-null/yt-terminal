from typing import Callable
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

# Formats that we support
VIDEO_FORMATS: tuple = ("mp4", "mkv", "mov")
AUDIO_FORMATS: tuple = ("mp3", "m4a", "wav")


# Class for error handling
class VideoDownloadError(Exception):
    pass
class _SilentLogger:
    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass


# Adds the progress hook to the yt-dlp options and turns off its console output
def attach_hook(options: dict, hook: Callable | None) -> None:
    if hook:
        options["logger"] = _SilentLogger()
        options["noprogress"] = True
        options["progress_hooks"] = [hook]
        options["postprocessor_hooks"] = [hook]


# Class for getting video information, video downloading and audio downloading
class VideoDownload:
    # constructor
    def __init__(self, url: str) -> None:
        self.url: str = url
        try:
            with YoutubeDL({"quiet": True, "logger": _SilentLogger()}) as ydl: # type: ignore
                # self.info is needed to get information regarding the video
                self.info = ydl.extract_info(self.url, download=False) or {}
        except DownloadError as e:
            raise VideoDownloadError(f"Could not fetch video info: {e}") from e

    # Gets all the information from the video
    def get_info(self) -> dict:
        artist: str = self.info.get("artist") or self.info.get("creator") or self.info.get("uploader") or "Unknown"
        return {
            "title": self.info.get("title", "Unknown"),
            "uploader": self.info.get("uploader", "Unknown"),
            "artist": artist,
            "duration": self.info.get("duration", 0),
            "views": self.info.get("view_count", 0),
        }

    # Gets the resolutions of the video that are available
    def get_resolutions(self) -> list:
        return sorted(
            {f["height"] for f in self.info.get("formats") or []
            if f.get("height") and f.get("vcodec") not in (None, "none")},
            reverse=True,
        )

    # Gets the bitrates of the audio streams that are available
    def get_bitrates(self) -> list:
        standard: list = [48, 64, 96, 128, 160, 192, 256, 320]
        return sorted({
            min(standard, key=lambda s: abs(s - (f.get("abr") or 0)))
            for f in self.info.get("formats") or []
            if f.get("abr") and f.get("vcodec") in (None, "none")
        })

    # Function to download video in desired resolution and extension and save it in a specified path
    def download_as_video(self, resolution: int, extension: str, directory: str, progress_hook: Callable | None = None) -> str:
        if extension not in VIDEO_FORMATS:
            raise ValueError(f"Unsupported video format: {extension}")

        options: dict = {
            "format": (
                f"bestvideo[height<={resolution}][ext=mp4]+bestaudio[ext=m4a]"
                f"/bestvideo[height<={resolution}]+bestaudio"
                f"/best[height<={resolution}]"
            ),
            "merge_output_format": "mp4/mkv" if extension == "mp4" else "mkv",
            "paths": {"home": directory},
            "outtmpl": "%(title)s.%(ext)s",
            "noplaylist": True,
            "writethumbnail": True,
            "postprocessors": [
                {"key": "FFmpegMetadata", "add_chapters": True},
                {"key": "FFmpegThumbnailsConvertor", "format": "jpg"},
                {"key": "EmbedThumbnail"},
            ],
        }

        if extension == "mov" and resolution <= 1080:
            options["postprocessors"].insert(0, {
                "key": "FFmpegVideoRemuxer",
                "preferedformat": "mov",
            })

        attach_hook(options, progress_hook)

        try:
            with YoutubeDL(options) as ydl: # type: ignore
                ydl.download([self.url])
            return "Download Completed"
        except DownloadError as e:
            raise VideoDownloadError(f"Download failed: {e}") from e

    # Function to download audio in desired bitrate and extension and save it in a specified path
    def download_as_audio(self, bitrate: int, extension: str, directory: str, progress_hook: Callable | None = None) -> str:
        if extension not in AUDIO_FORMATS:
            raise ValueError(f"Unsupported audio format: {extension}")

        postprocessors: list = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": extension,
                "preferredquality": str(bitrate),
            },
            {"key": "FFmpegMetadata"},
        ]

        options: dict = {
            "format": f"bestaudio[abr<={bitrate + 10}]/bestaudio",
            "paths": {"home": directory},
            "outtmpl": "%(title)s.%(ext)s",
            "noplaylist": True,
            "postprocessors": postprocessors,
        }

        if extension != "wav":
            options["writethumbnail"] = True
            postprocessors.append({"key": "FFmpegThumbnailsConvertor", "format": "jpg"})
            postprocessors.append({"key": "EmbedThumbnail"})

        attach_hook(options, progress_hook)

        try:
            with YoutubeDL(options) as ydl: # type: ignore
                ydl.download([self.url])
            return "Download Completed"
        except DownloadError as e:
           raise VideoDownloadError(f"Download failed: {e}") from e

# For testing and debugging
if __name__ == "__main__":
    # Test URL
    URL: str = "https://www.youtube.com/watch?v=6uB65PdasQI"
    downloader: VideoDownload = VideoDownload(URL)
    downloader.download_as_video(1080, "mp4", "/Users/ak/Downloads")
    downloader.download_as_audio(128, "mp3", "/Users/ak/Downloads")