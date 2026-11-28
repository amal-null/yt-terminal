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

    def get_bitrates(self):
        standard = [48, 64, 96, 128, 160, 192, 256, 320]
        rates = sorted({
            min(standard, key=lambda s: abs(s - f["abr"]))
            for f in self.info["formats"]
            if f.get("abr") and f.get("vcodec") in (None, "none")
        })
        print(rates)
    
    def download_as_video(self, resolution, extension, directory):
        options = {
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

        try:
            with YoutubeDL(options) as ydl:
                ydl.download([self.url])
            print("Download done")
        except DownloadError as e:
            print("Download failed:", e)

    def download_as_audio(self, bitrate, extension, directory):
        postprocessors = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": extension,
                "preferredquality": str(bitrate),
            },
            {"key": "FFmpegMetadata"},
        ]

        options = {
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

        try:
            with YoutubeDL(options) as ydl:
                ydl.download([self.url])
                print("Download done")
        except DownloadError as e:
            print("Download failed:", e)

downloader = VideoDownload(URL)
print("\n\nINFORMATION")
downloader.get_info()
print("\n\nRESOLUTIONS")
downloader.get_resolutions()
print("\n\nBITRATES")
downloader.get_bitrates()

# downloader.download_as_audio(128, "mp3", "/Users/ak/Downloads")
# downloader.download_as_video(2160, "mp4", "/Users/ak/Downloads")