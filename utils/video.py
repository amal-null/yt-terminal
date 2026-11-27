from yt_dlp import YoutubeDL

from yt_dlp import YoutubeDL

# Test URL
URL = "https://www.youtube.com/watch?v=6uB65PdasQI"

# Class for handling meta tags, video downloading and audio downloading
class VideoDownload():
    def __init__(self, url):
        self.url = url
        with YoutubeDL({"quiet": True}) as ydl:

            self.info = ydl.extract_info(self.url, download=False)

    def get_info(self):
        artist = self.info["artist"] or self.info["creator"] or self.info["uploader"]
        return {
            "title": self.info["title"], 
            "uploader": self.info["uploader"], 
            "artist": artist, 
            "duration": self.info["duration"], 
            "views": self.info["view_count"]
        }
        
    def get_resolutions(self):
        return sorted({f.get("height") for f in self.info["formats"] if f.get("ext") in ("mp4", "webm") and f.get("height")})

    def download_as_video(self, resolution, extension):
        original_extension = extension

        if resolution > 1080:
            options = {
                "format": f"bestvideo[height={resolution}]+bestaudio/best[height={resolution}]",
                "merge_output_format": "mkv",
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

        with YoutubeDL(options) as ydl:
            ydl.download([self.url])
