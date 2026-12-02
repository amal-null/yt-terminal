import os
from typing import Callable
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError, sanitize_filename
from utils.video import VideoDownload, VideoDownloadError, VIDEO_FORMATS, AUDIO_FORMATS, _SilentLogger


class PlaylistDownload:
    def __init__(self, url: str) -> None:
        self.url: str = url
        try:
            with YoutubeDL({"quiet": True, "extract_flat": "in_playlist", "logger": _SilentLogger()}) as ydl:
                self.info = ydl.extract_info(self.url, download=False) or {}
        except DownloadError as e:
            raise VideoDownloadError(f"Could not fetch playlist info: {e}") from e

        self.entries: list = [e for e in self.info.get("entries") or [] if e]
        if not self.entries:
            raise VideoDownloadError("No videos found. Is this a playlist link?")

    def get_info(self) -> dict:
        return {
            "title": self.info.get("title") or "Unknown playlist",
            "uploader": self.info.get("uploader") or self.info.get("channel") or "Unknown",
            "count": len(self.entries),
        }

    def download(
        self,
        quality: int,
        extension: str,
        directory: str,
        on_video: Callable | None = None,
        on_progress: Callable | None = None,
    ) -> dict:
        if extension not in VIDEO_FORMATS + AUDIO_FORMATS:
            raise ValueError(f"Unsupported format: {extension}")

        folder: str = os.path.join(directory, sanitize_filename(self.get_info()["title"]))
        os.makedirs(folder, exist_ok=True)

        total: int = len(self.entries)
        done: list = []
        failed: list = []

        for index, entry in enumerate(self.entries, start=1):
            video_url: str = entry.get("url") or f"https://www.youtube.com/watch?v={entry.get('id')}"
            title: str = entry.get("title") or video_url
            try:
                if on_video:
                    on_video(index, total, {"title": title})

                video = VideoDownload(video_url)
                if on_video:
                    on_video(index, total, video.get_info())

                hook = (lambda d, i=index: on_progress(i, total, d)) if on_progress else None

                if extension in VIDEO_FORMATS:
                    video.download_as_video(quality, extension, folder, hook)
                else:
                    video.download_as_audio(quality, extension, folder, hook)
                done.append(title)
            except (VideoDownloadError, ValueError) as e:
                failed.append((title, str(e)))

        return {"done": done, "failed": failed}