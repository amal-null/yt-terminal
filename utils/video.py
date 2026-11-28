from yt_dlp import YoutubeDL

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

# Test URL
URL = "https://www.youtube.com/watch?v=6uB65PdasQI"

# Class for handling meta tags, video downloading and audio downloading
class VideoDownload():
    def __init__(self, url):
        self.url = url
        with YoutubeDL({"quiet": True}) as ydl:

            self.info = ydl.extract_info(self.url, download=False)

    def get_info(self):
        artist = self.info.get("artist") or self.info.get("creator") or self.info.get("uploader") or "Unknown"
        info = {
            "title": self.info["title"], 
            "uploader": self.info["uploader"], 
            "artist": artist, 
            "duration": self.info["duration"], 
            "views": self.info["view_count"],
            "extensions": self.info["ext"]
        }
        print(info)
        
    def get_resolutions(self):
        res= sorted(
            {f["height"] for f in self.info["formats"]
            if f.get("height") and f.get("vcodec") not in (None, "none")},
            reverse=True,
        )
        print(res)

    def download_as_video(self, resolution, extension, directory):
        original_extension = extension

        if resolution > 1080:
            if original_extension == "mp4":
                fmt = (
                    f"bestvideo[height={resolution}][ext=mp4]+bestaudio[ext=m4a]"
                    f"/bestvideo[height={resolution}]+bestaudio"
                )
                merge = "mp4/mkv"
            else:
                fmt = f"bestvideo[height={resolution}]+bestaudio/best[height={resolution}]"
                merge = "mkv"
            options = {
                "format": fmt,
                "merge_output_format": merge,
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
        else:
            options = {
                "format": (
                    f"bestvideo[height<={resolution}][ext=mp4]+bestaudio[ext=m4a]"
                    f"/bestvideo[height<={resolution}]+bestaudio"
                    f"/best[height<={resolution}]"
                ),
                "merge_output_format": "mp4/mkv",
                "outtmpl": "%(title)s.%(ext)s",
                "paths": {"home": directory},
                "noplaylist": True,
                "writethumbnail": True,
                "postprocessors": [
                    {"key": "FFmpegMetadata", "add_chapters": True},
                    {"key": "FFmpegThumbnailsConvertor", "format": "jpg"},
                    {"key": "EmbedThumbnail"},
                ],
            }
            if original_extension in ["mkv", "mov"]:
                options["postprocessors"].insert(0, {
                    "key": "FFmpegVideoRemuxer",
                    "preferedformat": original_extension,
                })

        try:
            with YoutubeDL(options) as ydl:
                ydl.download([self.url])
                print("Download done")
        except DownloadError as e:
            print("Download failed:", e)

    def download_as_audio(self, bitrate, extension):
        options = {}
        with YoutubeDL(options) as ydl:
            ydl.download([self.url])

downloader = VideoDownload(URL)
print("\n\nINFORMATION")
downloader.get_info()
print("\n\nRESOLUTIONS")
downloader.get_resolutions()
downloader.download_as_video(2160, "mp4", "/Users/ak/Downloads")